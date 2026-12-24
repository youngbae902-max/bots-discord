#!/data/data/com.termux/files/usr/bin/bash
cd ~/discord-ai-bot

if [ -f bot.pid ]; then
    kill "$(cat bot.pid)" 2>/dev/null || true
    rm -f bot.pid
fi

termux-wake-unlock
echo "Bot parado."
