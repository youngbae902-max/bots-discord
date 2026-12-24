import asyncio
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
import discord

ROOT = Path(__file__).resolve().parent
DISCORD_TOKEN_FILE = Path.home() / "storage" / "downloads" / "bot" / "Token.txt"
CURSOR_FILE = ROOT / "discord_cursor.txt"
SCRIPT_URL = "https://raw.githubusercontent.com/youngbae902-max/bots-discord/master/github_listener.py"
COMMANDS_URL = "https://raw.githubusercontent.com/youngbae902-max/bots-discord/master/discord_commands.txt"

def read_secret(path):
    if not path.is_file():
        raise RuntimeError(f"Arquivo não encontrado: {path}")
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError(f"Arquivo vazio: {path}")
    return value

def fetch_url(url):
    request = urllib.request.Request(
        url + "?nocache=" + str(time.time_ns()),
        headers={"User-Agent": "discord-command-listener", "Cache-Control": "no-cache"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()

def fetch_commands():
    try:
        return fetch_url(COMMANDS_URL).decode("utf-8-sig").splitlines()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub HTTP {exc.code}: {detail[:300]}") from exc

def update_self():
    new_code = fetch_url(SCRIPT_URL)
    current = Path(__file__).read_bytes()
    if new_code == current:
        print("Atualização: o bot já está na versão mais recente.", flush=True)
        return
    temp = Path(__file__).with_suffix(".py.new")
    temp.write_bytes(new_code)
    os.replace(temp, Path(__file__))
    print("Atualização baixada. Reiniciando o bot...", flush=True)
    os.execv(sys.executable, [sys.executable, "-u", str(Path(__file__))])

intents = discord.Intents.default()
client = discord.Client(intents=intents)

async def process_commands():
    try:
        lines = await asyncio.to_thread(fetch_commands)
    except Exception as exc:
        print(f"Falha ao consultar GitHub: {exc}", flush=True)
        return

    try:
        cursor = int(CURSOR_FILE.read_text().strip()) if CURSOR_FILE.exists() else 0
    except ValueError:
        cursor = 0

    if cursor > len(lines):
        cursor = 0

    for index in range(cursor, len(lines)):
        message = lines[index].strip()

        if not message or message.startswith("#"):
            CURSOR_FILE.write_text(str(index + 1))
            continue

        if message == "1":
            CURSOR_FILE.write_text(str(index + 1))
            await asyncio.to_thread(update_self)
            return

        sent = False
        for guild in client.guilds:
            channel = discord.utils.get(guild.text_channels, name="geral")
            if channel is None:
                print(f"Canal #geral não encontrado em {guild.name}.", flush=True)
                continue
            if not channel.permissions_for(guild.me).send_messages:
                print(f"Sem permissão para enviar em {guild.name}/#geral.", flush=True)
                continue
            try:
                await channel.send(message)
                print(f"ENVIADO: {message[:100]}", flush=True)
                sent = True
                break
            except discord.HTTPException as exc:
                print(f"Falha ao enviar em #{channel.name}: {exc}", flush=True)

        if not sent:
            print("Nenhum canal #geral com permissão; vou tentar novamente.", flush=True)
            return
        CURSOR_FILE.write_text(str(index + 1))

async def command_loop():
    await client.wait_until_ready()
    print(f"Monitor GitHub ativo. Intervalo: 2s. Comando 1 = atualizar bot.", flush=True)
    while not client.is_closed():
        await process_commands()
        await asyncio.sleep(2)

@client.event
async def on_ready():
    print(f"Discord conectado: {client.user}", flush=True)
    if not getattr(client, "_command_loop_started", False):
        client._command_loop_started = True
        asyncio.create_task(command_loop())

if __name__ == "__main__":
    client.run(read_secret(DISCORD_TOKEN_FILE))
