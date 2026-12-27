"""The narrator's voice on a PC: Kokoro, a small open speech model (Apache 2.0).

Only on a PC, and only once someone picks it in Settings: then IsmaVibe
installs the kokoro-onnx package (pip) and downloads the model once
(about 120 MB) next to config.json, in the folder "kokoro". After that it
works without internet. Each intro becomes a short WAV that the deck plays,
wherever the deck is (a tablet next to the Sonos, the PC, a phone).

Phones and TVs never load this: there the deck uses the device's own voice.
Cost on the PC: ~0.5 s to load the model once (~300 MB of RAM while it's
loaded), then about a second of CPU per intro on a modern 6-core CPU; each
intro is made once and kept in memory (the last 12).
"""

from __future__ import annotations

import io
import logging
import subprocess
import sys
import threading
import wave
from collections import OrderedDict
from pathlib import Path

import requests

log = logging.getLogger("vibedeck.voice")
logging.getLogger("phonemizer").setLevel(logging.ERROR)

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.int8.onnx": 92_361_271, "voices-v1.0.bin": 28_214_398}
VOICES = {"es": ("em_alex", "em_santa", "ef_dora"),
          "en": ("am_michael", "am_onyx", "am_fenrir", "am_puck", "af_heart", "bm_george")}
DEFAULT = {"es": "em_alex", "en": "am_michael"}
LANG_CODE = {"es": "es", "en": "en-us"}


class Kokoro:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.state = "off"            # off | installing | downloading | ready | error
        self.progress = 0.0
        self.error = ""
        self._model = None
        self._lock = threading.Lock()
        self._busy = threading.Lock()
        self._cache: OrderedDict[tuple, bytes] = OrderedDict()
        if self._files_ok() and self._importable():
            self.state = "ready"

    # ------------------------------------------------------------ setup
    @staticmethod
    def _importable() -> bool:
        try:
            import kokoro_onnx  # noqa: F401
            return True
        except Exception:  # noqa: BLE001
            return False

    def _files_ok(self) -> bool:
        return all((self.folder / n).exists() and (self.folder / n).stat().st_size == size for n, size in FILES.items())

    def status(self) -> dict:
        return {"state": self.state, "progress": round(self.progress, 2), "error": self.error,
                "voices": {k: list(v) for k, v in VOICES.items()}}

    def prepare(self) -> dict:
        """Install and download in the background (once). Returns the status."""
        with self._lock:
            if self.state in ("installing", "downloading", "ready"):
                return self.status()
            self.state, self.progress, self.error = "installing", 0.0, ""
        threading.Thread(target=self._prepare, name="vibedeck-kokoro", daemon=True).start()
        return self.status()

    def _prepare(self):
        try:
            if not self._importable():
                log.info("installing kokoro-onnx…")
                r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kokoro-onnx>=0.4"],
                                   capture_output=True, text=True, timeout=900)
                if r.returncode != 0 or not self._importable():
                    raise RuntimeError("pip install kokoro-onnx failed: " + (r.stderr or r.stdout)[-300:])
            self.state = "downloading"
            self.folder.mkdir(parents=True, exist_ok=True)
            total = sum(FILES.values())
            done = 0
            for name, size in FILES.items():
                dest = self.folder / name
                if dest.exists() and dest.stat().st_size == size:
                    done += size
                    continue
                tmp = dest.with_suffix(dest.suffix + ".part")
                with requests.get(MODEL_URL + name, stream=True, timeout=30) as resp:
                    resp.raise_for_status()
                    with open(tmp, "wb") as f:
                        for chunk in resp.iter_content(1 << 16):
                            f.write(chunk)
                            done += len(chunk)
                            self.progress = min(done / total, 0.999)
                if tmp.stat().st_size != size:
                    tmp.unlink(missing_ok=True)
                    raise RuntimeError(f"{name} arrived incomplete")
                tmp.replace(dest)
            self.progress = 1.0
            self.state = "ready"
            log.info("Kokoro voice ready")
        except Exception as e:  # noqa: BLE001
            log.warning("Kokoro voice not available: %s", e)
            self.state, self.error = "error", str(e)[:300]

    # ------------------------------------------------------------ speech
    def _load(self):
        if self._model is None:
            from kokoro_onnx import Kokoro as K
            self._model = K(str(self.folder / "kokoro-v1.0.int8.onnx"), str(self.folder / "voices-v1.0.bin"))
        return self._model

    def speak(self, text: str, lang: str = "es", voice: str = "") -> bytes:
        """A WAV (16-bit mono) of the text. Raises if the voice isn't ready."""
        if self.state != "ready":
            raise RuntimeError("Kokoro isn't ready")
        lang = "en" if lang == "en" else "es"
        voice = voice if voice in VOICES[lang] else DEFAULT[lang]
        key = (text, lang, voice)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        with self._busy:                    # one intro at a time: the CPU stays free for the rest
            with self._lock:
                if key in self._cache:
                    return self._cache[key]
            samples, rate = self._load().create(text, voice=voice, speed=1.05, lang=LANG_CODE[lang])
        wav = to_wav(samples, rate)
        with self._lock:
            self._cache[key] = wav
            while len(self._cache) > 12:
                self._cache.popitem(last=False)
        return wav


def to_wav(samples, rate: int) -> bytes:
    import numpy as np
    pcm = (np.clip(np.asarray(samples, dtype="float32"), -1.0, 1.0) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(rate))
        w.writeframes(pcm)
    return buf.getvalue()
