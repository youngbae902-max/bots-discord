import asyncio
import io
import logging
import os
from itertools import count

import discord
from discord.ext import commands


# O token será preservado automaticamente pelo instalador.
TOKEN = os.getenv("DISCORD_TOKEN", "")
ADM_ID = 1366109646934380614

EXTENSOES_AUDIO = {
    ".m4a", ".mp3", ".wav", ".ogg", ".flac",
    ".aac", ".aiff", ".aif", ".opus", ".wma"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
log = logging.getLogger("vendas_beats")

intents = discord.Intents.default()
intents.message_content = True

pendentes = {}
publicados = {}
contador_produtos = count(1)


class BotVendas(commands.Bot):
    async def setup_hook(self):
        try:
            comandos = await self.tree.sync()
            log.info(
                "Comandos sincronizados: %s",
                len(comandos)
            )
            log.info(
                "Comandos: %s",
                [comando.name for comando in comandos]
            )
        except Exception:
            log.exception("Falha ao sincronizar comandos")
            raise


bot = BotVendas(
    command_prefix="!",
    intents=intents
)


async def responder(interaction, texto, ephemeral=True):
    """Responde sem tentar usar duas vezes a mesma resposta."""
    try:
        if interaction.response.is_done():
            await interaction.followup.send(
                texto,
                ephemeral=ephemeral
            )
        else:
            await interaction.response.send_message(
                texto,
                ephemeral=ephemeral
            )
    except Exception:
        log.exception("Não foi possível responder à interação")


class ProdutoModal(discord.ui.Modal, title="Criar produto"):
    nome = discord.ui.TextInput(
        label="Nome do produto",
        max_length=100
    )
    descricao = discord.ui.TextInput(
        label="Descrição",
        style=discord.TextStyle.paragraph,
        max_length=1500
    )
    preco = discord.ui.TextInput(
        label="Preço",
        placeholder="Ex.: R$ 30,00",
        max_length=50
    )
    estilo = discord.ui.TextInput(
        label="Estilo",
        placeholder="Ex.: Funk",
        max_length=100
    )
    modelo = discord.ui.TextInput(
        label="Modelo",
        max_length=200
    )

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.channel is None:
            return await responder(
                interaction,
                "Não consegui identificar o canal."
            )

        pendentes[interaction.channel_id] = {
            "nome": str(self.nome).strip(),
            "descricao": str(self.descricao).strip(),
            "preco": str(self.preco).strip(),
            "estilo": str(self.estilo).strip(),
            "modelo": str(self.modelo).strip(),
            "arquivo": None,
            "nome_arquivo": None,
            "tipo_arquivo": None,
            "canal": interaction.channel,
            "painel": None
        }

        try:
            await interaction.response.send_message(
                "📦 **Produto criado!**\n\n"
                "📥 Envie o arquivo de áudio neste canal.\n"
                "**Formatos aceitos:** M4A, MP3, WAV, OGG, "
                "FLAC, AAC, AIFF, OPUS e WMA.\n\n"
                "Depois, confirme a publicação pelo botão.",
                ephemeral=True
            )

            pendentes[interaction.channel_id]["painel"] = (
                await interaction.original_response()
            )

        except Exception:
            log.exception("Erro ao responder ao formulário")
            raise

    async def on_error(self, interaction, error):
        log.error(
            "Erro no formulário",
            exc_info=(type(error), error, error.__traceback__)
        )
        await responder(
            interaction,
            "Erro ao criar o produto. Tente novamente."
        )


class ConfirmarProduto(discord.ui.View):
    def __init__(self, canal_id):
        super().__init__(timeout=1800)
        self.canal_id = canal_id

    @discord.ui.button(
        label="Confirmar e publicar",
        emoji="✅",
        style=discord.ButtonStyle.success
    )
    async def confirmar(self, interaction, button):
        if interaction.user.id != ADM_ID:
            return await responder(
                interaction,
                "Você não tem permissão para publicar produtos."
            )

        produto = pendentes.get(self.canal_id)

        if not produto or not produto.get("arquivo"):
            return await responder(
                interaction,
                "Envie um arquivo de áudio válido antes de publicar."
            )

        # Responder imediatamente para evitar expiração.
        await interaction.response.defer(
            ephemeral=True,
            thinking=True
        )

        try:
            produto_id = str(next(contador_produtos))
            publicados[produto_id] = produto.copy()

            embed = discord.Embed(
                description=(
                    "### — 𝖢𝗈𝗆𝗉𝗋𝖺𝗋 𝖡𝖾𝖺𝗍 𝖽𝖾 𝖥𝗎𝗇𝗄\n\n"
                    f"{produto['descricao']}\n\n"
                    f"⌗ 💰 **Preço:** {produto['preco']}\n"
                    f"⌗ 🎵 **Estilo:** {produto['estilo']}\n"
                    f"⌗ 📱 **Modelo:** {produto['modelo']}\n\n"
                    "-# 𖥻 𝖯𝗋𝖾́𝗏𝗂𝖺\n"
                    "Confira a prévia do beat abaixo."
                ),
                color=discord.Color.from_rgb(17, 17, 17)
            )

            embed.add_field(
                name="Produto",
                value=produto["nome"],
                inline=False
            )

            await produto["canal"].send(
                embed=embed,
                view=ProdutoPublicado(produto_id)
            )

            pendentes.pop(self.canal_id, None)

            try:
                if interaction.message:
                    await interaction.message.edit(
                        content="✅ Produto publicado com sucesso!",
                        view=None
                    )
            except discord.HTTPException:
                log.warning("Não foi possível atualizar o painel")

            await interaction.followup.send(
                "✅ Produto publicado com sucesso!",
                ephemeral=True
            )

        except Exception:
            log.exception("Erro ao publicar produto")
            await interaction.followup.send(
                "❌ Não consegui publicar. Confira o log do Termux.",
                ephemeral=True
            )

    async def on_error(self, interaction, error, item):
        log.error(
            "Erro no botão de publicação",
            exc_info=(type(error), error, error.__traceback__)
        )
        await responder(
            interaction,
            "Erro ao publicar o produto."
        )


class ProdutoPublicado(discord.ui.View):
    def __init__(self, produto_id):
        super().__init__(timeout=None)
        self.produto_id = produto_id

    @discord.ui.button(
        label="Ouvir prévia",
        emoji="🎧",
        style=discord.ButtonStyle.secondary
    )
    async def previa(self, interaction, button):
        produto = publicados.get(self.produto_id)

        if not produto or not produto.get("arquivo"):
            return await responder(
                interaction,
                "A prévia não está disponível. "
                "Se o bot foi reiniciado, será necessário publicar novamente."
            )

        await interaction.response.defer(
            ephemeral=True,
            thinking=True
        )

        try:
            arquivo = discord.File(
                io.BytesIO(produto["arquivo"]),
                filename=produto["nome_arquivo"]
            )

            await interaction.followup.send(
                content="🎧 **Prévia do beat:**",
                file=arquivo,
                ephemeral=True
            )

        except Exception:
            log.exception("Erro ao enviar prévia")
            await interaction.followup.send(
                "❌ Não consegui enviar a prévia.",
                ephemeral=True
            )

    @discord.ui.button(
        label="Comprar",
        emoji="🛒",
        style=discord.ButtonStyle.success
    )
    async def comprar(self, interaction, button):
        produto = publicados.get(self.produto_id)

        if not produto:
            return await responder(
                interaction,
                "Produto não encontrado. Talvez o bot tenha sido reiniciado."
            )

        await interaction.response.defer(ephemeral=True)

        try:
            arquivo_vazio = discord.File(
                io.BytesIO(b""),
                filename="arquivo_teste.txt"
            )

            await interaction.user.send(
                content=(
                    "🛒 **COMPRA DE TESTE**\n\n"
                    f"🎵 Produto: **{produto['nome']}**\n"
                    f"💰 Preço: **{produto['preco']}**\n\n"
                    "Este é apenas um teste do envio por mensagem privada.\n"
                    "**Nenhum pagamento foi realizado.**"
                ),
                file=arquivo_vazio
            )

            await interaction.followup.send(
                "✅ Mensagem de teste enviada para seu PV.",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.followup.send(
                "❌ Não consegui enviar o PV. Ative as mensagens "
                "diretas deste servidor nas configurações de privacidade.",
                ephemeral=True
            )

        except Exception:
            log.exception("Erro no botão de compra")
            await interaction.followup.send(
                "❌ Ocorreu um erro ao enviar a mensagem privada.",
                ephemeral=True
            )

    async def on_error(self, interaction, error, item):
        log.error(
            "Erro no botão do produto",
            exc_info=(type(error), error, error.__traceback__)
        )
        await responder(
            interaction,
            "Ocorreu um erro ao processar esse botão."
        )


@bot.tree.command(
    name="criar_produto",
    description="Criar um produto para vender"
)
async def criar_produto(interaction: discord.Interaction):
    if interaction.user.id != ADM_ID:
        return await interaction.response.send_message(
            "Você não tem permissão para usar este comando.",
            ephemeral=True
        )

    # O modal é enviado como primeira resposta da interação.
    await interaction.response.send_modal(ProdutoModal())


@criar_produto.error
async def criar_produto_error(interaction, error):
    log.error(
        "Erro em /criar_produto",
        exc_info=(type(error), error, error.__traceback__)
    )
    await responder(
        interaction,
        "Erro ao executar o comando. Confira o log do Termux."
    )


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    try:
        produto = pendentes.get(message.channel.id)

        if (
            produto
            and message.author.id == ADM_ID
            and message.attachments
        ):
            anexo = message.attachments[0]
            extensao = os.path.splitext(anexo.filename)[1].lower()
            tipo_mime = (anexo.content_type or "").lower()

            if not (
                extensao in EXTENSOES_AUDIO
                or tipo_mime.startswith("audio/")
            ):
                await message.channel.send(
                    "❌ **Arquivo não aceito!**\n\n"
                    "Envie somente um arquivo de áudio válido."
                )
                return

            async with message.channel.typing():
                dados = await anexo.read()

            if not dados:
                await message.channel.send(
                    "❌ O arquivo está vazio. Tente novamente."
                )
                return

            produto["arquivo"] = dados
            produto["nome_arquivo"] = os.path.basename(anexo.filename)
            produto["tipo_arquivo"] = tipo_mime or extensao

            try:
                await message.delete()
            except discord.HTTPException:
                pass

            texto = (
                "✅ **Áudio recebido!**\n\n"
                f"🎵 **Arquivo:** `{anexo.filename}`\n"
                f"📦 **Formato:** `{extensao or 'desconhecido'}`\n\n"
                "Confira o produto e confirme para publicar."
            )

            painel = produto.get("painel")

            if painel:
                try:
                    await painel.edit(
                        content=texto,
                        view=ConfirmarProduto(message.channel.id)
                    )
                except discord.HTTPException:
                    await message.channel.send(
                        texto,
                        view=ConfirmarProduto(message.channel.id)
                    )
            else:
                await message.channel.send(
                    texto,
                    view=ConfirmarProduto(message.channel.id)
                )

    except Exception:
        log.exception("Erro ao processar mensagem ou áudio")
        try:
            await message.channel.send(
                "❌ Ocorreu um erro ao receber o áudio. "
                "Confira o log do Termux."
            )
        except discord.HTTPException:
            log.exception("Também não foi possível enviar o aviso")

    finally:
        await bot.process_commands(message)


@bot.event
async def on_ready():
    log.info("Conectado como %s", bot.user)
    log.info("ID do bot: %s", bot.user.id)
    log.info("Bot pronto para receber interações.")


@bot.event
async def on_error(event, *args, **kwargs):
    log.exception("Erro inesperado no evento %s", event)


async def main():
    if not TOKEN or TOKEN == "__TOKEN_PRESERVADO__":
        raise RuntimeError("Token do Discord não configurado.")

    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot encerrado.")
    except Exception:
        log.exception("O bot encerrou com erro")
