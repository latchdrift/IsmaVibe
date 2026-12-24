#!/data/data/com.termux/files/usr/bin/bash
# IsmaVibe - start on Android (Termux). Open http://localhost:5000 in Chrome.
cd "$(dirname "$0")/.."
command -v termux-wake-lock >/dev/null && termux-wake-lock
python -m vibedeck "$@"
