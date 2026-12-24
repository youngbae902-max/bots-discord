#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

PROJECT="$HOME/discord-ai-bot"
TOKEN_FILE="$HOME/storage/downloads/bot/Token.txt"
LISTENER_URL="https://raw.githubusercontent.com/youngbae902-max/bots-discord/master/github_listener.py"

mkdir -p "$PROJECT"

if [ ! -s "$TOKEN_FILE" ]; then
  echo "ERRO: Token do Discord não encontrado em $TOKEN_FILE"
  exit 1
fi

pkg install python -y
cd "$PROJECT"

echo "Baixando o bot do GitHub público..."
python - <<'PY'
import urllib.request
from pathlib import Path
url = "https://raw.githubusercontent.com/youngbae902-max/bots-discord/master/github_listener.py"
req = urllib.request.Request(url, headers={"User-Agent": "Termux"})
with urllib.request.urlopen(req, timeout=30) as response:
    code = response.read()
Path("github_listener.py").write_bytes(code)
print("Arquivo do bot baixado.")
PY

python -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install discord.py

echo "Reiniciando bot..."
pkill -f '[g]ithub_listener.py' 2>/dev/null || true
nohup .venv/bin/python -u github_listener.py > bot.log 2>&1 < /dev/null &
sleep 4

if pgrep -f '[g]ithub_listener.py' >/dev/null; then
  echo "BOT RODANDO EM SEGUNDO PLANO."
  tail -n 20 bot.log || true
else
  echo "Bot não iniciou. Log:"
  cat bot.log 2>/dev/null || true
  exit 1
fi
