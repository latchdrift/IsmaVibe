"""The narrator's lines written by an AI, like a live radio host.

Two ways, both free:
  - "ollama": a small open model running on this PC with Ollama
    (https://ollama.com), Gemma 3 4B by default. Nothing leaves the PC.
  - "gemini": Google's Gemini API with the user's own free key from
    Google AI Studio. Only the song's name and its facts are sent.

The AI never looks anything up: it gets the facts IsmaVibe already has
(title, artist, year, who sings and plays, genre, BPM, the move from the last
song) and is asked only for the style. What it writes is checked before it's
used: short enough, with the song and the artist in it, and no names or
numbers that aren't in the facts. Anything else (no answer, too slow, a made-up
drummer) and the template narrator speaks instead. One request per song, saved
in vibedeck-dialog.json, so a song is never asked twice.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from pathlib import Path

import requests

log = logging.getLogger("vibedeck.narrator_ai")

OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "gemma3:4b"
GEMINI_MODEL = "gemini-flash-latest"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

MAX_WORDS = 60
NUM = re.compile(r"\d+")
WORD = re.compile(r"[^\W\d_][\w'’\-]*", re.U)
SENT_START = re.compile(r"(^|[.!?…:]\s+|[\"“«¡¿(]\s*)$")
OK_CAPS = {
    "ismavibe", "radio", "bpm", "i", "dj", "ok", "okay", "yeah", "hey", "wow", "oh",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo",
}


def _norm(s: str) -> str:
    return re.sub(r"[^\w]+", " ", (s or "").lower(), flags=re.U).strip()


class DialogAI:
    def __init__(self, cache_file: Path | None = None, session=None):
        self.cache_file = Path(cache_file) if cache_file else None
        self.http = session or requests.Session()
        self._lock = threading.Lock()
        self._cache: dict[str, str] = {}
        self.pull_state = {"state": "", "progress": 0.0, "error": ""}
        self.last_error = ""            # why the last line wasn't the AI's (shown by "Try an intro")
        self._gemini_model = ""         # the Flash model this key can use, found once
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    # ---------- the prompt ----------
    @staticmethod
    def prompt(song: dict, facts: dict, lang: str, upcoming: bool, template: str, hints: dict) -> str:
        lu = facts.get("lineup") or {}
        rows = [f"- Title: {song.get('title', '')}", f"- Artist: {song.get('artist', '')}"]
        if song.get("feat"):
            rows.append(f"- Featuring: {song['feat']}")
        if facts.get("year"):
            rows.append(f"- Year: {facts['year']}")
        for k, label in (("vocals", "Vocals"), ("drums", "Drums"), ("bass", "Bass")):
            if lu.get(k):
                rows.append(f"- {label}: {', '.join(lu[k][:3])}")
        if song.get("genre"):
            rows.append(f"- Genre: {song['genre']}")
        if song.get("bpm"):
            rows.append(f"- Tempo: about {round(float(song['bpm']))} BPM")
        for k, v in hints.items():
            if v:
                rows.append(f"- {k}: {v}")
        language = "Spanish (neutral Latin American, casual)" if lang == "es" else "English"
        task = ("announce the NEXT song, which plays right after the one on now" if upcoming
                else "present the song that just started playing")
        return (
            "You are the live host of IsmaVibe Radio, a warm, cool, upbeat radio DJ talking between songs.\n"
            f"Write what you say to {task}.\n"
            f"Language: {language}. 1 to 3 short spoken sentences, at most {MAX_WORDS - 15} words in total.\n"
            "Rules:\n"
            "- Say the song's title and the artist's name exactly as given.\n"
            "- Use ONLY the facts below. Never add other people, places, albums, awards, chart positions, "
            "years or numbers. If a fact isn't listed, don't mention it.\n"
            "- Sound like a real person on air: natural, varied, a little playful. You may call the singer "
            "by first name and name the station now and then. Call it a classic only if the facts say so.\n"
            "- Vary how you start (not always \"Okay\", \"Alright\" or \"Well\"). Don't say the time in numbers.\n"
            "- Plain text to be read aloud: no emojis, no hashtags, no stage directions, no quotes around "
            "the whole thing, no lists.\n"
            "Facts:\n" + "\n".join(rows) + "\n"
            f"A plain version of the same idea (say it your own way, better): {template}\n"
            "Your words:"
        )

    # ---------- checking what it wrote ----------
    @staticmethod
    def clean(text: str) -> str:
        t = (text or "").strip()
        t = re.sub(r"^(here'?s (what i'?d say|my line)|dj|host|line)\s*:\s*", "", t, flags=re.I)
        t = t.replace("*", "").replace("#", "").replace("\n", " ")
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) > 1 and t[0] in "\"“'" and t[-1] in "\"”'":
            t = t[1:-1].strip()
        return t

    @staticmethod
    def valid(text: str, song: dict, facts: dict) -> str:
        """'' if it's fine, else why it isn't (and the template speaks)."""
        words = text.split()
        if not 5 <= len(words) <= MAX_WORDS:
            return f"{len(words)} words"
        low = _norm(text)
        title = _norm(song.get("title", ""))
        artist = _norm(song.get("artist", ""))
        if title and title[:24] not in low:
            return "no title"
        if artist and artist not in low:
            return "no artist"
        # numbers: only the year, the BPM, and what the title or names already have
        year = int(facts.get("year") or 0)
        lu = facts.get("lineup") or {}
        names = " ".join(sum((lu.get(k) or [] for k in ("vocals", "drums", "bass")), []))
        known = f"{song.get('title', '')} {song.get('artist', '')} {song.get('feat', '')} {names} {song.get('genre', '')}"
        allowed = set(NUM.findall(known))
        if year:
            allowed |= {str(year), str(year)[2:], str(year // 10 * 10), str(year // 10 * 10)[2:]}
        if song.get("bpm"):
            allowed.add(str(round(float(song["bpm"]))))
        for n in NUM.findall(text):
            if n not in allowed:
                return f"number {n}"
        # capitalised words in mid-sentence must be names we gave it
        vocab = {w.lower() for w in WORD.findall(known)} | OK_CAPS
        for m in WORD.finditer(text):
            w = re.sub(r"['’]s$", "", m.group(0))          # Hetfield's
            if not w:
                continue
            if not w[0].isupper() or w.lower() in vocab:
                continue
            if SENT_START.search(text[: m.start()]):
                continue
            return f"unknown name {w}"
        return ""

    # ---------- the two engines ----------
    def _ollama(self, prompt: str, model: str, url: str) -> str:
        r = self.http.post(f"{url.rstrip('/')}/api/generate", timeout=45, json={
            "model": model or OLLAMA_MODEL, "prompt": prompt, "stream": False, "keep_alive": "15m",
            "options": {"temperature": 0.85, "num_predict": 140}})
        r.raise_for_status()
        return r.json().get("response", "")

    @staticmethod
    def _gemini_error(r) -> str:
        try:
            e = r.json().get("error") or {}
        except Exception:  # noqa: BLE001
            e = {}
        reasons = [d.get("reason", "") for d in e.get("details") or [] if isinstance(d, dict)]
        if "ACCESS_TOKEN_TYPE_UNSUPPORTED" in reasons:
            return "key_unsupported"
        if r.status_code == 429:
            return "quota"
        if r.status_code in (500, 503, 504):
            return "busy"
        if r.status_code in (400, 401, 403) and ("API key" in (e.get("message") or "") or r.status_code != 400):
            return "key_rejected"
        return f"HTTP {r.status_code}: {(e.get('message') or '')[:160]}"

    def _pick_gemini_model(self, key: str, avoid: str = "", lite: bool = False) -> str:
        """The newest Flash model this key can use (the alias can disappear).
        lite: a Flash-Lite one, for when the usual one is overloaded."""
        r = self.http.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", timeout=15,
                          headers={"x-goog-api-key": key})
        if r.status_code >= 400:
            raise RuntimeError(self._gemini_error(r))
        names = [m.get("name", "").split("/")[-1] for m in r.json().get("models", [])
                 if "generateContent" in (m.get("supportedGenerationMethods") or [])]
        flash = [n for n in names if "flash" in n and n != avoid and ("lite" in n) == lite
                 and not any(x in n for x in ("image", "tts", "live", "audio", "exp"))]
        flash.sort(key=lambda n: ("preview" in n, [-int(x) for x in re.findall(r"\d+", n)[:2]]))
        return (flash or names or [GEMINI_MODEL])[0]

    def _gemini(self, prompt: str, key: str, model: str) -> str:
        model = model or self._gemini_model or GEMINI_MODEL
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.9, "maxOutputTokens": 1024}}
        hdr = {"x-goog-api-key": key, "Content-Type": "application/json"}
        r = self.http.post(GEMINI_URL.format(model=model), timeout=25, headers=hdr, json=body)
        if r.status_code == 404:                 # that model name is gone: find the current Flash
            self._gemini_model = model = self._pick_gemini_model(key)
            r = self.http.post(GEMINI_URL.format(model=model), timeout=25, headers=hdr, json=body)
        if r.status_code in (500, 503, 504):     # overloaded ("high demand"): once more, then a lighter model
            time.sleep(2)
            r = self.http.post(GEMINI_URL.format(model=model), timeout=25, headers=hdr, json=body)
            if r.status_code in (500, 503, 504):
                try:
                    alt = self._pick_gemini_model(key, avoid=model, lite=True)
                    r = self.http.post(GEMINI_URL.format(model=alt), timeout=25, headers=hdr, json=body)
                except Exception:  # noqa: BLE001
                    pass
        if r.status_code >= 400:
            raise RuntimeError(self._gemini_error(r))
        parts = ((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        return " ".join(p.get("text", "") for p in parts if not p.get("thought"))

    def write(self, cfg: dict, song: dict, facts: dict, lang: str, upcoming: bool, template: str,
              hints: dict | None = None) -> str:
        """The AI's line for this song, or '' (then the template speaks)."""
        kind = cfg.get("narrator_dialog") or "templates"
        if kind not in ("ollama", "gemini"):
            return ""
        if kind == "gemini" and not cfg.get("gemini_api_key"):
            return ""
        hints = hints or {}
        ck = "|".join([kind, lang, "next" if upcoming else "now", song.get("artist", ""), song.get("title", ""),
                       hints.get("Move from the last song", ""), hints.get("Same artist as the song on now", "")])
        with self._lock:
            if ck in self._cache:
                return self._cache[ck]
        p = self.prompt(song, facts, lang, upcoming, template, hints)
        t0 = time.monotonic()
        try:
            raw = (self._ollama(p, cfg.get("ollama_model"), cfg.get("ollama_url") or OLLAMA_URL) if kind == "ollama"
                   else self._gemini(p, cfg["gemini_api_key"], cfg.get("gemini_model")))
        except Exception as e:  # noqa: BLE001
            msg = str(e).replace(cfg.get("gemini_api_key") or "\0", "…")
            self.last_error = msg if msg in ("key_unsupported", "quota", "key_rejected", "busy") else \
                ("timeout" if "timed out" in msg.lower() or "timeout" in msg.lower() else "error: " + msg[:200])
            log.info("narrator AI (%s) didn't answer: %s", kind, msg)
            return ""
        text = self.clean(raw)
        why = self.valid(text, song, facts)
        log.info("narrator AI (%s) %.1fs%s: %s", kind, time.monotonic() - t0, f" REJECTED ({why})" if why else "", text)
        if why:
            self.last_error = "rejected: " + why
            return ""
        self.last_error = ""
        with self._lock:
            self._cache[ck] = text
            if len(self._cache) > 3000:
                for k in list(self._cache)[:500]:
                    self._cache.pop(k, None)
            self._save()
        return text

    def _save(self):
        if not self.cache_file:
            return
        try:
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("dialog cache not saved: %s", e)

    # ---------- Ollama on this PC: is it there, does it have the model ----------
    def ollama_status(self, cfg: dict) -> dict:
        url, model = (cfg.get("ollama_url") or OLLAMA_URL).rstrip("/"), cfg.get("ollama_model") or OLLAMA_MODEL
        out = {"running": False, "model": model, "has_model": False, "models": [], **self.pull_state}
        try:
            r = self.http.get(f"{url}/api/tags", timeout=2)
            r.raise_for_status()
            names = [m.get("name", "") for m in r.json().get("models", [])]
            out.update(running=True, models=names,
                       has_model=any(n == model or n == model + ":latest" or n.split(":")[0] == model for n in names))
        except Exception:  # noqa: BLE001
            pass
        return out

    def ollama_pull(self, cfg: dict) -> dict:
        """Downloads the model with Ollama, in the background (progress in pull_state)."""
        if self.pull_state.get("state") == "pulling":
            return {"ok": True}
        url, model = (cfg.get("ollama_url") or OLLAMA_URL).rstrip("/"), cfg.get("ollama_model") or OLLAMA_MODEL
        self.pull_state = {"state": "pulling", "progress": 0.0, "error": ""}

        def run():
            try:
                with self.http.post(f"{url}/api/pull", json={"model": model, "stream": True}, stream=True,
                                    timeout=(5, 120)) as r:
                    r.raise_for_status()
                    for line in r.iter_lines():
                        if not line:
                            continue
                        ev = json.loads(line)
                        if ev.get("error"):
                            raise RuntimeError(ev["error"])
                        if ev.get("total"):
                            self.pull_state["progress"] = min(1.0, (ev.get("completed") or 0) / ev["total"])
                self.pull_state = {"state": "done", "progress": 1.0, "error": ""}
            except Exception as e:  # noqa: BLE001
                self.pull_state = {"state": "error", "progress": 0.0, "error": str(e)[:200]}
        threading.Thread(target=run, daemon=True).start()
        return {"ok": True}
