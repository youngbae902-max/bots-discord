#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

PROJECT="$HOME/discord-ai-bot"
CONFIG="$HOME/.config/discord-ai-bot"
REPO_API="https://api.github.com/repos/youngbae902-max/bots-discord/contents/github_listener.py?ref=master"

mkdir -p "$PROJECT" "$CONFIG"
chmod 700 "$CONFIG"

if [ -z "${GITHUB_PAT:-}" ]; then
  echo "Cole o NOVO token do GitHub (não o token que já foi exposto)."
  read -rsp "GitHub token: " GITHUB_PAT
  echo
fi
if [ -z "$GITHUB_PAT" ]; then
  echo "Token vazio. Cancelado."
  exit 1
fi

export GITHUB_PAT PROJECT
python - <<'PY'
import os, json, base64, urllib.request, urllib.error
from pathlib import Path

token = os.environ["GITHUB_PAT"]
url = "https://api.github.com/repos/youngbae902-max/bots-discord/contents/github_listener.py?ref=master"
req = urllib.request.Request(url, headers={
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "termux-discord-installer"
})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    print(f"GitHub retornou HTTP {e.code}: {e.read().decode(errors='replace')}")
    raise SystemExit(1)

project = Path(os.environ["PROJECT"])
(project / "github_listener.py").write_bytes(base64.b64decode(data["content"]))
config = Path.home() / ".config" / "discord-ai-bot"
secret = config / "github_token.txt"
secret.write_text(token + "\n")
secret.chmod(0o600)
print("Listener baixado e token salvo com permissão privada.")
PY
unset GITHUB_PAT

echo "Instalando dependências..."
pkg install python -y
cd "$PROJECT"
python -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install discord.py

if [ ! -s "$HOME/storage/downloads/bot/Token.txt" ]; then
  echo "Token do Discord não encontrado em Download/bot/Token.txt"
  exit 1
fi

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
