import asyncio
import base64
import json
import urllib.request
import urllib.error
from pathlib import Path
import discord

ROOT = Path(__file__).resolve().parent
DISCORD_TOKEN_FILE = Path.home() / "storage" / "downloads" / "bot" / "Token.txt"
CURSOR_FILE = ROOT / "discord_cursor.txt"
API_URL = "https://api.github.com/repos/youngbae902-max/bots-discord/contents/discord_commands.txt?ref=master"

def read_secret(path):
    if not path.is_file():
        raise RuntimeError(f"Arquivo não encontrado: {path}")
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError(f"Arquivo vazio: {path}")
    return value

def fetch_commands():
    request = urllib.request.Request(
        API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "discord-command-listener"
        }
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        raw = base64.b64decode(payload["content"])
        return raw.decode("utf-8-sig").splitlines()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub HTTP {exc.code}: {detail[:300]}") from exc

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
        sent = False
        for guild in client.guilds:
            me = guild.me
            channel = discord.utils.get(guild.text_channels, name="geral")
            if channel is None:
                print(f"Canal #geral não encontrado em {guild.name}.", flush=True)
                continue
            if me and not channel.permissions_for(me).send_messages:
                print(f"Sem permissão para enviar em {guild.name}/#geral.", flush=True)
                continue
            try:
                await channel.send(message)
                print(f"Enviado em {guild.name}/#geral: {message[:100]}", flush=True)
                sent = True
                break
            except discord.HTTPException as exc:
                print(f"Falha em #{channel.name}: {exc}", flush=True)
        if not sent:
            print("Nenhum canal com permissão de envio; vou tentar novamente.", flush=True)
            return
        CURSOR_FILE.write_text(str(index + 1))

async def command_loop():
    await client.wait_until_ready()
    print(f"Monitor GitHub ativo. Servidores: {len(client.guilds)}. Intervalo: 2s.", flush=True)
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
    discord_token = read_secret(DISCORD_TOKEN_FILE)
    client.run(discord_token)
