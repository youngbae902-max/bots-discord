#!/data/data/com.termux/files/usr/bin/bash
cd ~/discord-ai-bot
source .venv/bin/activate

if [ -f bot.pid ] && kill -0 "$(cat bot.pid)" 2>/dev/null; then
    echo "Bot já está rodando."
    exit
fi

termux-wake-lock
nohup python bot.py > bot.log 2>&1 &
echo $! > bot.pid
echo "Bot iniciado!"
