import os
import json
import discord

TOKEN = os.getenv("DISCORD_TOKEN", "")
CANAL_MONITORADO = 1560320948316405863
CANAL_CONTADOR = 1560596964985544744
ARQUIVO = os.path.expanduser("~/contador_vendas.json")
PREFIXO = "│💰﹒Vendas : "

intents = discord.Intents.default()
intents.guilds = True
intents.messages = True

bot = discord.Client(intents=intents)
contador = 1
ultima_mensagem = 0
destinatario = None


def salvar():
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump({
            "contador": contador,
            "ultima_mensagem": ultima_mensagem
        }, f)


def carregar():
    global contador, ultima_mensagem
    if not os.path.exists(ARQUIVO):
        return
    try:
        with open(ARQUIVO, "r", encoding="utf-8") as f:
            dados = json.load(f)
        contador = int(dados.get("contador", 1))
        ultima_mensagem = int(dados.get("ultima_mensagem", 0))
    except (ValueError, OSError, json.JSONDecodeError):
        contador = 1
        ultima_mensagem = 0


async def atualizar_canal():
    canal = bot.get_channel(CANAL_CONTADOR)
    if canal is None:
        canal = await bot.fetch_channel(CANAL_CONTADOR)
    nome = f"{PREFIXO}{contador}"
    if canal.name != nome:
        await canal.edit(name=nome, reason="Contagem automática de vendas")
    print(f"Contador atualizado: {nome}")


@bot.event
async def on_ready():
    global destinatario
    print(f"Contador online: {bot.user}")
    try:
        app = await bot.application_info()
        destinatario = app.owner
        await atualizar_canal()
    except Exception as erro:
        print(f"Erro ao preparar bot: {erro}")


@bot.event
async def on_message(message):
    global contador, ultima_mensagem

    if message.channel.id != CANAL_MONITORADO:
        return
    if message.id <= ultima_mensagem:
        return

    contador += 1
    ultima_mensagem = message.id
    salvar()

    print(f"Venda/mensagem detectada | Autor: {message.author} | Total: {contador}")

    try:
        await atualizar_canal()
    except Exception as erro:
        print(f"Erro ao atualizar contador: {erro}")

    try:
        if destinatario is None:
            print("Não foi possível identificar o dono da aplicação para enviar DM.")
            return
        await destinatario.send(
            "Pix caiu fih 👀 ..\n\n"
            "Confere sua conta e verifica se o dinheiro caiu!"
        )
        print("Aviso enviado por mensagem privada.")
    except discord.Forbidden:
        print("Não consegui enviar DM. Verifique as configurações de privacidade.")
    except Exception as erro:
        print(f"Erro ao enviar DM: {erro}")


carregar()
bot.run(TOKEN)
