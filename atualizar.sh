#!/data/data/com.termux/files/usr/bin/bash
cd ~/discord-ai-bot
git pull
source .venv/bin/activate
pip install -r requirements.txt
./stop.sh
./start.sh
