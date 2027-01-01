"""Android entry point: runs the IsmaVibe server inside the app.

Called from VibeDeckService (Kotlin) on a background thread:
    serve(files_dir, edition)  -> blocks until stop() is called
edition is the app's build flavor: "full" (GitHub) or "play" (Google Play).
"""

import json
import logging
import os
import threading
from pathlib import Path

PORT = 5000
_srv = None
_engine = None
_lock = threading.Lock()


def serve(files_dir: str, edition: str = "full") -> None:
    global _srv, _engine
    os.environ["VIBEDECK_EDITION"] = edition or "full"
    from vibedeck.server import build, load_config
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg_path = Path(files_dir) / "config.json"
    if not cfg_path.exists():
        cfg_path.write_text(json.dumps({"country": "CO"}, indent=2), encoding="utf-8")
    cfg = load_config(cfg_path)
    cfg["port"] = PORT
    # reachable from other devices on the Wi-Fi too (e.g. a phone as remote)
    cfg["host"] = "0.0.0.0"
    with _lock:
        if _srv is not None:
            return
        _engine, _srv = build(cfg, cfg_path=cfg_path)
        srv = _srv
    srv.serve_forever()


def stop() -> None:
    """Stop the server and everything it runs (Auto-DJ, the player's watcher),
    e.g. when the app switches to showing a PC's console."""
    global _srv, _engine
    with _lock:
        srv, _srv = _srv, None
        eng, _engine = _engine, None
    if srv is not None:
        srv.shutdown()
        srv.server_close()
    if eng is not None:
        for part in (getattr(eng, "autodj", None), getattr(eng, "bridge", None)):
            for name in ("stop", "close"):
                fn = getattr(part, name, None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:  # noqa: BLE001
                        pass
                    break
