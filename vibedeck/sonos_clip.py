"""Play a short audio clip on Sonos speakers over the music, the way a doorbell
or a voice assistant does: Sonos lowers the music, plays the clip and brings
the music back by itself. The queue and the song keep going.

This is Sonos's local "audioClip" control API: a websocket on each speaker
(wss://<speaker>:1443/websocket/api). Home Assistant uses it for its Sonos
announcements, through the MIT-licensed sonos-websocket library by jjlawren;
this file speaks the same three messages with only the standard library, so
nothing extra has to be installed on a PC or inside the Android app:

    getGroups       -> which players are in the group and which can play clips
    loadAudioClip   -> {streamUrl, volume} for each player in the group

The speaker fetches the clip itself from IsmaVibe (an http address on the home
network), so the WAV must be reachable from the speaker. Cost: one short
websocket per announcement; the speaker does the mixing.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import socket
import ssl
import struct

log = logging.getLogger("vibedeck.sonos_clip")

# the key Sonos's local API accepts from any app (it's the one in its public docs' examples)
API_KEY = "123e4567-e89b-12d3-a456-426655440000"


class ClipError(RuntimeError):
    pass


class _WS:
    """A tiny websocket client: one connection, text frames, enough for Sonos."""

    def __init__(self, host: str, port: int = 1443, timeout: float = 6.0):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE           # the speaker's certificate is self-signed
        raw = socket.create_connection((host, port), timeout=timeout)
        self.s = ctx.wrap_socket(raw, server_hostname=host)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET /websocket/api HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
               f"Sec-WebSocket-Protocol: v1.api.smartspeaker.audio\r\nX-Sonos-Api-Key: {API_KEY}\r\n\r\n")
        self.s.sendall(req.encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.s.recv(1024)
            if not chunk:
                raise ClipError("the speaker closed the connection")
            head += chunk
        status = head.split(b"\r\n", 1)[0]
        if b" 101 " not in status:
            raise ClipError("the speaker refused the clip API: " + status.decode(errors="replace"))
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def send(self, obj) -> None:
        data = json.dumps(obj).encode()
        mask = os.urandom(4)
        n = len(data)
        hdr = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                               bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else
                               bytes([0x80 | 127]) + struct.pack(">Q", n))
        self.s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise ClipError("the speaker closed the connection")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv(self):
        """The next text message, as JSON (control frames are skipped)."""
        parts = b""
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else b""
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            op = b1 & 0x0F
            if op == 0x8:
                raise ClipError("the speaker closed the connection")
            if op in (0x9, 0xA):          # ping / pong
                continue
            parts += payload
            if b1 & 0x80:
                return json.loads(parts.decode())

    def close(self):
        try:
            self.s.sendall(bytes([0x88, 0x80]) + os.urandom(4))     # a polite close frame
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass


def play(speaker_ip: str, url: str, volume: int | None = None, ws_factory=_WS) -> int:
    """Play the clip at `url` on the group that `speaker_ip` belongs to.
    Returns how many speakers took it. Raises ClipError if none could."""
    ws = ws_factory(speaker_ip)
    try:
        ws.send([{}, {}])                           # an empty command answers with the household id
        head, _ = ws.recv()
        household = head.get("householdId")
        if not household:
            raise ClipError("no household id from the speaker")
        ws.send([{"namespace": "groups:1", "command": "getGroups", "householdId": household}, {}])
        head, data = ws.recv()
        if not head.get("success", True):
            raise ClipError(f"getGroups failed: {data}")
        me = f"wss://{speaker_ip}:1443/websocket/api"
        players = {p["id"]: p for p in data.get("players", [])}
        mine = next((p for p in players.values() if p.get("websocketUrl") == me), None)
        if not mine:
            raise ClipError("this speaker isn't in its own group list")
        group = next((g for g in data.get("groups", []) if mine["id"] in g.get("playerIds", [])), None)
        targets = [players[i] for i in (group or {}).get("playerIds", [mine["id"]]) if i in players]
        sent = 0
        for p in targets:
            if "AUDIO_CLIP" not in (p.get("capabilities") or []):
                continue
            opts = {"name": "IsmaVibe", "appId": "io.github.latchdrift.ismavibe", "streamUrl": url,
                    "clipType": "CUSTOM", "priority": "LOW"}
            if volume:
                opts["volume"] = int(volume)
            ws.send([{"namespace": "audioClip:1", "command": "loadAudioClip", "playerId": p["id"]}, opts])
            head, body = ws.recv()
            if head.get("success", True) and head.get("type") != "globalError":
                sent += 1
            else:
                log.info("speaker %s refused the clip: %s", p.get("name"), body)
        if not sent:
            raise ClipError("no speaker in this group can play clips")
        return sent
    finally:
        ws.close()


def local_ip_towards(host: str) -> str:
    """This machine's address on the network the speaker is on (no packet is sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((host, 1400))
        return s.getsockname()[0]
    finally:
        s.close()
