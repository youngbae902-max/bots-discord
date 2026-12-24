import asyncio
import os
import subprocess
from pathlib import Path
import discord

ROOT = Path(__file__).resolve().parent
TOKEN_FILE = Path.home() / "storage" / "downloads" / "bot" / "Token.txt"
COMMANDS_FILE = "discord_commands.txt"
BRANCH = "master"
CURSOR_FILE = ROOT / "discord_cursor.txt"

def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )

def get_token():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token and TOKEN_FILE.exists():
        token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    if not token:
        raise RuntimeError(f"Token não encontrado em {TOKEN_FILE}")
    return token

intents = discord.Intents.default()
client = discord.Client(intents=intents)

async def fetch_commands():
    fetched = await asyncio.to_thread(git, "fetch", "--quiet", "origin", BRANCH)
    if fetched.returncode:
        print("Falha no git fetch:", fetched.stderr.strip(), flush=True)
        return None
    result = await asyncio.to_thread(git, "show", f"origin/{BRANCH}:{COMMANDS_FILE}")
    if result.returncode:
        print("Falha ao ler discord_commands.txt:", result.stderr.strip(), flush=True)
        return None
    return result.stdout.splitlines()

async def send_pending():
    lines = await fetch_commands()
    if lines is None:
        return
    try:
        cursor = int(CURSOR_FILE.read_text().strip()) if CURSOR_FILE.exists() else 0
    except ValueError:
        cursor = 0
    cursor = min(max(cursor, 0), len(lines))

    for index in range(cursor, len(lines)):
        message = lines[index].strip()
        if not message or message.startswith("#"):
            CURSOR_FILE.write_text(str(index + 1))
            continue

        sent = False
        for guild in client.guilds:
            for channel in guild.text_channels:
                if not channel.permissions_for(guild.me).send_messages:
                    continue
                try:
                    await channel.send(message)
                    print(f"Mensagem enviada: {message[:80]}", flush=True)
                    sent = True
                    break
                except discord.HTTPException as exc:
                    print(f"Erro ao enviar em #{channel.name}: {exc}", flush=True)
            if sent:
                break

        if not sent:
            print("Nenhum canal acessível. Vou tentar novamente.", flush=True)
            return
        CURSOR_FILE.write_text(str(index + 1))

async def worker():
    await client.wait_until_ready()
    print(f"Monitor ativo. Servidores: {len(client.guilds)}", flush=True)
    while not client.is_closed():
        try:
            await send_pending()
        except Exception as exc:
            print("Erro no monitor:", repr(exc), flush=True)
        await asyncio.sleep(2)

@client.event
async def on_ready():
    print(f"Conectado como {client.user}", flush=True)
    if not getattr(client, "_worker_started", False):
        client._worker_started = True
        asyncio.create_task(worker())

if __name__ == "__main__":
    client.run(get_token())
