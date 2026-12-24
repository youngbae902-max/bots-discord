#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

PROJECT="$HOME/discord-ai-bot"
REPO="youngbae902-max/bots-discord"
BRANCH="master"

echo "[1/6] Preparando projeto..."
mkdir -p "$PROJECT"
cd "$PROJECT"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "ERRO: $PROJECT não é um repositório Git."
  exit 1
fi

REMOTE="$(git remote get-url origin 2>/dev/null || true)"
if [ -z "$REMOTE" ]; then
  echo "ERRO: não existe remote 'origin' configurado."
  exit 1
fi

echo "[2/6] Baixando os arquivos do GitHub..."
git fetch origin "$BRANCH"
git show "origin/$BRANCH:github_listener.py" > github_listener.py

echo "[3/6] Preparando Python..."
if [ ! -x .venv/bin/python ]; then
  python -m venv .venv
fi
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install discord.py

echo "[4/6] Verificando token..."
TOKEN="$HOME/storage/downloads/bot/Token.txt"
if [ ! -s "$TOKEN" ]; then
  echo "ERRO: token não encontrado em $TOKEN"
  echo "Execute termux-setup-storage e coloque o token em Download/bot/Token.txt."
  exit 1
fi

echo "[5/6] Iniciando em segundo plano..."
pkill -f '[g]ithub_listener.py' 2>/dev/null || true
nohup .venv/bin/python -u github_listener.py > bot.log 2>&1 < /dev/null &
sleep 3

if pgrep -f '[g]ithub_listener.py' >/dev/null; then
  echo "[6/6] BOT INICIADO."
  echo "Log:"
  tail -n 12 bot.log || true
else
  echo "ERRO: o bot não permaneceu ativo. Último log:"
  cat bot.log 2>/dev/null || true
  exit 1
fi
