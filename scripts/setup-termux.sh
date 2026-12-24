#!/data/data/com.termux/files/usr/bin/bash
# IsmaVibe - first-time setup on Android (Termux)
set -e
cd "$(dirname "$0")/.."
pkg update -y
pkg install -y python
pip install -r requirements.txt
[ -f config.json ] || cp config.example.json config.json
echo
echo "Listo. Edita config.json (nano config.json) y luego corre: bash scripts/start-termux.sh"
