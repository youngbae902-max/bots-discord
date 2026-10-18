import os
import io
import json
import asyncio
import threading
from pathlib import Path

import discord

import emoji_compat
from discord.ext import commands
from PIL import Image

# =============== CONFIGURAÇÕES ===============

PASTA = "/sdcard/Pictures/100PINT/Pins"
CANAL_ID = 1546877547755872366
TOKEN_FILE = os.path.expanduser("~/.discord_bot_token")
REGISTRO = os.path.expanduser("~/.imagens_enviadas.json")

EXTENSOES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"
}

QUANTIDADE_POR_LOTE = 10
INTERVALO = 3

# =============================================

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

ligado = False
encerrando = False
monitor_task = None
lock = asyncio.Lock()


def carregar_registro():
    try:
        with open(REGISTRO, "r", encoding="utf-8") as f:
            dados = json.load(f)

        if isinstance(dados, list):
            return set(str(x) for x in dados)

        if isinstance(dados, dict):
            return set(str(x) for x in dados.keys())

    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass

    return set()


def salvar_registro(registro):
    temporario = REGISTRO + ".tmp"

    with open(temporario, "w", encoding="utf-8") as f:
        json.dump(sorted(registro), f, ensure_ascii=False, indent=2)

    os.replace(temporario, REGISTRO)


def listar_novos():
    pasta = Path(PASTA)
    pasta.mkdir(parents=True, exist_ok=True)

    registro = carregar_registro()
    arquivos = []

    for arquivo in pasta.iterdir():
        if not arquivo.is_file():
            continue

        if arquivo.suffix.lower() not in EXTENSOES:
            continue

        # Compatibilidade com registros antigos.
        if str(arquivo) in registro or arquivo.name in registro:
            continue

        arquivos.append(arquivo)

    return sorted(arquivos, key=lambda p: (p.name.lower(), str(p)))


async def aguardar_arquivo_estavel(caminho):
    tamanho_anterior = -1
    estavel = 0

    for _ in range(20):
        if encerrando:
            return False

        try:
            tamanho = os.path.getsize(caminho)
        except OSError:
            return False

        if tamanho > 0 and tamanho == tamanho_anterior:
            estavel += 1
            if estavel >= 2:
                return True
        else:
            estavel = 0

        tamanho_anterior = tamanho
        await asyncio.sleep(1)

    return False


def preparar_imagem(caminho):
    with Image.open(caminho) as imagem:
        imagem.seek(0)
        imagem = imagem.convert("RGB")

        largura, altura = imagem.size
        lado = min(largura, altura)

        esquerda = (largura - lado) // 2
        topo = (altura - lado) // 2

        imagem = imagem.crop((
            esquerda,
            topo,
            esquerda + lado,
            topo + lado
        ))

        imagem.thumbnail((1024, 1024))

        memoria = io.BytesIO()
        imagem.save(memoria, format="JPEG", quality=92, optimize=True)
        memoria.seek(0)

        return memoria


async def processar_lote():
    global ligado

    async with lock:
        while ligado and not encerrando:
            arquivos = listar_novos()

            # Só envia quando houver 10 arquivos novos.
            if len(arquivos) < QUANTIDADE_POR_LOTE:
                await asyncio.sleep(INTERVALO)
                continue

            lote = arquivos[:QUANTIDADE_POR_LOTE]

            # Espera os 10 arquivos terminarem de ser gravados.
            estaveis = True

            for caminho in lote:
                if not await aguardar_arquivo_estavel(caminho):
                    estaveis = False
                    break

            if not estaveis or not ligado or encerrando:
                await asyncio.sleep(INTERVALO)
                continue

            canal = bot.get_channel(CANAL_ID)

            if canal is None:
                try:
                    canal = await bot.fetch_channel(CANAL_ID)
                except discord.HTTPException as erro:
                    print(f"Não consegui acessar o canal: {erro}")
                    await asyncio.sleep(10)
                    continue

            arquivos_discord = []
            memorias = []

            try:
                for indice, caminho in enumerate(lote, start=1):
                    memoria = await asyncio.to_thread(
                        preparar_imagem, caminho
                    )
                    memorias.append(memoria)

                    arquivos_discord.append(
                        discord.File(
                            memoria,
                            filename=f"icone_{indice:02d}.jpg"
                        )
                    )

                # Os 10 ícones são enviados em UMA mensagem.
                await canal.send(
                    content="**📦 Lote de ícones — 10 arquivos**",
                    files=arquivos_discord
                )

                # Só registra e apaga os originais após envio confirmado.
                registro = carregar_registro()

                for caminho in lote:
                    registro.add(str(caminho))
                    registro.add(caminho.name)

                salvar_registro(registro)

                apagados = 0

                for caminho in lote:
                    try:
                        caminho.unlink()
                        apagados += 1
                    except OSError as erro:
                        print(f"Não consegui apagar {caminho.name}: {erro}")

                print(
                    f"✅ Lote enviado: {len(lote)} ícones juntos. "
                    f"Originais apagados: {apagados}/10."
                )

            except Exception as erro:
                print(f"❌ Falha ao enviar o lote: {erro}")
                print("Os arquivos originais foram mantidos.")

            finally:
                for arquivo in arquivos_discord:
                    try:
                        arquivo.close()
                    except Exception:
                        pass

                for memoria in memorias:
                    try:
                        memoria.close()
                    except Exception:
                        pass

            await asyncio.sleep(INTERVALO)


async def iniciar_monitor():
    global monitor_task

    if monitor_task is None or monitor_task.done():
        monitor_task = asyncio.create_task(processar_lote())


@bot.event
async def on_ready():
    print(f"\nConectado como {bot.user}")

    try:
        await bot.tree.sync()
    except Exception as erro:
        print(f"Erro ao sincronizar comandos: {erro}")

    await iniciar_monitor()


@bot.tree.command(
    name="ligar_envio",
    description="Ativar o envio automático de lotes de 10 ícones"
)
async def ligar_envio(interaction: discord.Interaction):
    global ligado

    if interaction.user.id != 1366109646934380614:
        return await interaction.response.send_message(
            "Você não tem autorização.", ephemeral=True
        )

    ligado = True
    await iniciar_monitor()

    await interaction.response.send_message(
        "✅ Envio ativado. Vou esperar 10 ícones novos para enviar juntos.",
        ephemeral=True
    )


@bot.tree.command(
    name="desligar_envio",
    description="Pausar o envio automático"
)
async def desligar_envio(interaction: discord.Interaction):
    global ligado

    if interaction.user.id != 1366109646934380614:
        return await interaction.response.send_message(
            "Você não tem autorização.", ephemeral=True
        )

    ligado = False

    await interaction.response.send_message(
        "⏸️ Envio pausado. O bot continuará conectado.",
        ephemeral=True
    )


@bot.tree.command(
    name="status_envio",
    description="Ver o estado do envio automático"
)
async def status_envio(interaction: discord.Interaction):
    if interaction.user.id != 1366109646934380614:
        return await interaction.response.send_message(
            "Você não tem autorização.", ephemeral=True
        )

    quantidade = len(listar_novos())

    await interaction.response.send_message(
        f"**Envio:** {'Ativado' if ligado else 'Pausado'}\n"
        f"**Ícones aguardando:** {quantidade}\n"
        f"**Lote:** {QUANTIDADE_POR_LOTE} arquivos por mensagem",
        ephemeral=True
    )


@bot.tree.command(
    name="parar_bot",
    description="Desconectar o bot"
)
async def parar_bot(interaction: discord.Interaction):
    global encerrando, ligado

    if interaction.user.id != 1366109646934380614:
        return await interaction.response.send_message(
            "Você não tem autorização.", ephemeral=True
        )

    encerrando = True
    ligado = False

    await interaction.response.send_message(
        "Bot sendo desconectado.", ephemeral=True
    )

    await bot.close()


def menu_termux():
    global ligado, encerrando

    while not encerrando:
        print("\n====== BOT DE ÍCONES ======")
        print("[1] Ligar envio")
        print("[2] Desligar envio")
        print("[3] Mostrar pasta")
        print("[0] Sair")
        opcao = input("Escolha: ").strip()

        if opcao == "1":
            ligado = True
            print("Envio ativado. Aguardando lotes de 10.")

        elif opcao == "2":
            ligado = False
            print("Envio pausado.")

        elif opcao == "3":
            print(f"Pasta: {PASTA}")
            print(f"Arquivos novos: {len(listar_novos())}")

        elif opcao == "0":
            encerrando = True
            ligado = False

            if bot.loop.is_running():
                asyncio.run_coroutine_threadsafe(bot.close(), bot.loop)

            break

        else:
            print("Opção inválida.")


def main():
    try:
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            token = f.read().strip()
    except OSError:
        print(f"Token não encontrado em: {TOKEN_FILE}")
        return

    threading.Thread(target=menu_termux, daemon=True).start()
    bot.run(token)


if __name__ == "__main__":
    main()
