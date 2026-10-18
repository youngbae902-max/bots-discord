import os
import io
import json
import wave
import math
import zipfile
import asyncio
from pathlib import Path
from datetime import datetime

import discord
from discord.ext import commands
from discord import app_commands

# CONFIGURAÇÕES
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
PRECO = 0.75
MIN_SAMPLES = 40
MAX_SAMPLES = 1000
CANAL_VENDAS_ID = 1560320948316405863

PASTA = Path.home()
CONFIG_PATH = PASTA / "guru_sampler_config.json"
IMAGE_PATH = PASTA / "guru_sampler.png"


def config_padrao():
    return {
        "title": "GERADOR DE SAMPLES",
        "description": "",
        "footer": "GURU SAMPLER • BETA / PAGAMENTO SIMULADO",
        "color": "171717",
        "banner_url": "",
        "banner_path": str(IMAGE_PATH) if IMAGE_PATH.exists() else "",
        "thumbnail_url": "",
        "thumbnail_path": "",
        "channel_id": None,
        "message_id": None,
    }


def carregar_config():
    config = config_padrao()
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                dados = json.load(f)
            if isinstance(dados, dict):
                config.update(dados)
        except (OSError, json.JSONDecodeError):
            pass
    return config


CONFIG = carregar_config()


def salvar_config():
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(CONFIG, f, ensure_ascii=False, indent=4)


def eh_admin(interaction):
    return (
        interaction.guild is not None
        and interaction.user.guild_permissions.administrator
    )


def dinheiro(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


intents = discord.Intents.default()


class GuruBot(commands.Bot):
    async def setup_hook(self):
        self.add_view(GuruLayout())
        try:
            comandos = await self.tree.sync()
            print(f"{len(comandos)} comandos sincronizados.")
        except Exception as erro:
            print(f"Erro ao sincronizar comandos: {erro}")


bot = GuruBot(command_prefix="!", intents=intents)


# IMAGENS DO PAINEL
def preparar_imagem(chave_url, chave_path, arquivos):
    url = str(CONFIG.get(chave_url, "") or "").strip()
    caminho = str(CONFIG.get(chave_path, "") or "").strip()

    if caminho:
        path = Path(caminho).expanduser()
        if path.is_file():
            nome = path.name
            if not any(getattr(f, "filename", None) == nome for f in arquivos):
                arquivos.append(discord.File(str(path), filename=nome))
            return f"attachment://{nome}"

    if url.startswith(("https://", "http://")):
        return url
    return None


def arquivos_e_imagens():
    arquivos = []
    banner = preparar_imagem("banner_url", "banner_path", arquivos)
    miniatura = preparar_imagem("thumbnail_url", "thumbnail_path", arquivos)
    return arquivos, banner, miniatura


# LAYOUTVIEW
class GuruLayout(discord.ui.LayoutView):
    def __init__(self):
        super().__init__(timeout=None)

        container = discord.ui.Container(
            discord.ui.MediaGallery(
                discord.MediaGalleryItem(
                    media="https://cdn.discordapp.com/ephemeral-attachments/1442529633919570057/1561398296780480613/605081.jpg?ex=6ad634fb&is=6ad4e37b&hm=a0f62c59622d097908919bbad6d7c337b168d56db24c1649b051ae377c8e70fe&"
                )
            ),
            discord.ui.Separator(
                visible=True,
                spacing=discord.SeparatorSpacing.large
            ),
            discord.ui.Section(
                discord.ui.TextDisplay(
                    content=(
                        "## <:emoji_9:1561335899957100555>  GERADOR DE SAMPLES \n"
                        "**Tenha acesso a novas possibilidades para suas produções!**\n"
                        "-# Novo Gerador de Samples da atualidade\n"
                    )
                ),
                accessory=discord.ui.Thumbnail(
                    media="https://cdn.discordapp.com/ephemeral-attachments/1442529633919570057/1561398088805916873/801_Sem_Titulo_20261018095128.png?ex=6ad634c9&is=6ad4e349&hm=6f9689f93817baf2b46c1528f8eccee3ceadf0f98a7f3a5e46f901f535b71900&"
                )
            ),
            discord.ui.Separator(
                visible=True,
                spacing=discord.SeparatorSpacing.large
            ),
            discord.ui.TextDisplay(
                content=(
                    "### <:emoji_14:1561362005104001095> Samples No Estilo Dos Djs!\n"
                    "Escolha o estilo de sample que combina com o seu beat!  "
                    "Gere samples inspiradas em artistas como **DJ ARANA, DAOZE, MP7** "
                    "e muito mais!\n\n"
                    "### <:emoji_14:1561362005104001095> Gere __Quantas Samples Quiser!__\n"
                    "Tenha liberdade para gerar **quantas samples quiser**, "
                    "de forma prática, rápida e direto pelo painel. "
                )
            ),
            discord.ui.Separator(
                visible=True,
                spacing=discord.SeparatorSpacing.small
            ),
            discord.ui.ActionRow(
                discord.ui.Button(
                    label="Gerar Samples",
                    emoji="<:emoji_9:1561335899957100555>",
                    style=discord.ButtonStyle.primary,
                    custom_id="guru_sampler:gerar"
                )
            ),
            accent_colour=discord.Colour(0x171717)
        )

        self.add_item(container)
        for item in container.children:
            if isinstance(item, discord.ui.ActionRow):
                for botao in item.children:
                    botao.callback = self.gerar_samples

    async def gerar_samples(self, interaction):
        await interaction.response.send_modal(QuantidadeModal())


# GERAÇÃO DE ÁUDIO
def criar_audio(frequencia=220, duracao=1.0, taxa=44100):
    memoria = io.BytesIO()
    with wave.open(memoria, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(taxa)
        frames = bytearray()

        for i in range(int(taxa * duracao)):
            instante = i / taxa
            amplitude = int(
                10000 * math.sin(2 * math.pi * frequencia * instante)
            )
            frames.extend(
                amplitude.to_bytes(2, byteorder="little", signed=True)
            )

        wav.writeframes(bytes(frames))

    memoria.seek(0)
    return memoria


def gerar_zip(quantidade):
    memoria = io.BytesIO()
    with zipfile.ZipFile(
        memoria, "w", compression=zipfile.ZIP_DEFLATED
    ) as pacote:
        for numero in range(1, quantidade + 1):
            audio = criar_audio(220 + (numero % 12) * 10)
            pacote.writestr(
                f"sample_{numero:04d}.wav",
                audio.getvalue()
            )

    memoria.seek(0)
    return memoria

# REGISTRO DE PEDIDOS
async def registrar_pedido(interaction, quantidade):
    canal = bot.get_channel(CANAL_VENDAS_ID)

    if canal is None:
        try:
            canal = await bot.fetch_channel(CANAL_VENDAS_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            print("Canal de vendas não encontrado ou sem permissão.")
            return

    embed = discord.Embed(
        title="<:emoji_9:1561335899957100555> Novo pedido de samples",
        color=discord.Color.green(),
        timestamp=datetime.now()
    )
    embed.add_field(
        name="Comprador",
        value=f"{interaction.user.mention}\n`{interaction.user.id}`",
        inline=False
    )
    embed.add_field(
        name="Quantidade",
        value=f"{quantidade} samples",
        inline=True
    )
    embed.add_field(
        name="Valor simulado",
        value=dinheiro(quantidade * PRECO),
        inline=True
    )
    embed.set_footer(text="Guru Sampler • Pagamento simulado")

    try:
        await canal.send(embed=embed)
    except discord.HTTPException as erro:
        print(f"Erro ao registrar pedido: {erro}")


# CONFIRMAÇÃO DO PEDIDO
class ConfirmacaoView(discord.ui.View):
    def __init__(self, quantidade):
        super().__init__(timeout=180)
        self.quantidade = quantidade
        self.processado = False

    @discord.ui.button(
        label="Confirmar e gerar",
        style=discord.ButtonStyle.success,
        emoji="✅"
    )
    async def confirmar(self, interaction, button):
        if self.processado:
            await interaction.response.send_message(
                "Este pedido já foi processado.",
                ephemeral=True
            )
            return

        self.processado = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(view=self)
        await interaction.followup.send(
            "Gerando o pacote e enviando por mensagem privada...",
            ephemeral=True
        )

        try:
            memoria = await asyncio.to_thread(
                gerar_zip, self.quantidade
            )
            arquivo = discord.File(
                memoria,
                filename=f"samples_{self.quantidade}.zip"
            )

            await interaction.user.send(
                content=(
                    f"<:emoji_9:1561335899957100555> **Seu pacote está pronto!**\n"
                    f"Quantidade: **{self.quantidade} samples**\n"
                    f"Valor simulado: **{dinheiro(self.quantidade * PRECO)}**\n"
                    "-# Nenhum pagamento real foi realizado."
                ),
                file=arquivo
            )

            await registrar_pedido(interaction, self.quantidade)
            await interaction.followup.send(
                "✅ ZIP enviado por DM!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.followup.send(
                "Não consegui enviar a DM. Ative as mensagens privadas.",
                ephemeral=True
            )
        except Exception as erro:
            print(f"Erro ao gerar/enviar ZIP: {erro}")
            await interaction.followup.send(
                "Ocorreu um erro ao gerar ou enviar o pacote.",
                ephemeral=True
            )

    @discord.ui.button(
        label="Cancelar",
        style=discord.ButtonStyle.danger,
        emoji="✖️"
    )
    async def cancelar(self, interaction, button):
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content="Pedido cancelado.",
            view=self
        )


# MODAL DE QUANTIDADE
class QuantidadeModal(discord.ui.Modal, title="Gerar Samples"):
    quantidade = discord.ui.TextInput(
        label="Quantidade de samples",
        placeholder="Digite de 40 a 1000",
        min_length=2,
        max_length=4,
        required=True
    )

    async def on_submit(self, interaction):
        try:
            quantidade = int(str(self.quantidade.value).strip())
        except ValueError:
            await interaction.response.send_message(
                "Digite uma quantidade numérica válida.",
                ephemeral=True
            )
            return

        if not MIN_SAMPLES <= quantidade <= MAX_SAMPLES:
            await interaction.response.send_message(
                f"A quantidade precisa estar entre {MIN_SAMPLES} e {MAX_SAMPLES}.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="Confirme seu pedido",
            description=(
                f"**Quantidade:** {quantidade} samples\n"
                f"**Preço por sample:** {dinheiro(PRECO)}\n"
                f"**Total simulado:** {dinheiro(quantidade * PRECO)}\n\n"
                "Confirme para gerar o ZIP e recebê-lo por DM."
            ),
            color=discord.Color.blurple()
        )
        embed.set_footer(text="Pagamento simulado • Nenhuma cobrança real")

        await interaction.response.send_message(
            embed=embed,
            view=ConfirmacaoView(quantidade),
            ephemeral=True
        )


# ATUALIZAÇÃO DO PAINEL PUBLICADO
async def atualizar_painel_existente():
    canal_id = CONFIG.get("channel_id")
    mensagem_id = CONFIG.get("message_id")

    if not canal_id or not mensagem_id:
        return False

    try:
        canal = bot.get_channel(int(canal_id))
        if canal is None:
            canal = await bot.fetch_channel(int(canal_id))

        mensagem = await canal.fetch_message(int(mensagem_id))
        arquivos, _, _ = arquivos_e_imagens()

        await mensagem.edit(
            content=None,
            embeds=[],
            attachments=arquivos,
            view=GuruLayout()
        )
        return True

    except (
        discord.NotFound,
        discord.Forbidden,
        discord.HTTPException,
        TypeError,
        ValueError
    ) as erro:
        print(f"Erro ao atualizar painel: {erro}")
        return False


# EDITAR INFORMAÇÕES
class EditarEmbedModal(discord.ui.Modal, title="Editar informações"):
    titulo = discord.ui.TextInput(
        label="Título",
        max_length=100,
        required=True
    )
    descricao = discord.ui.TextInput(
        label="Texto adicional",
        style=discord.TextStyle.paragraph,
        max_length=1500,
        required=False
    )
    rodape = discord.ui.TextInput(
        label="Rodapé",
        max_length=200,
        required=False
    )
    cor = discord.ui.TextInput(
        label="Cor hexadecimal sem #",
        placeholder="171717",
        min_length=6,
        max_length=6,
        required=True
    )

    def __init__(self):
        super().__init__()
        self.titulo.default = str(CONFIG.get("title", "GERADOR DE SAMPLES"))
        self.descricao.default = str(CONFIG.get("description", ""))
        self.rodape.default = str(CONFIG.get("footer", ""))
        self.cor.default = str(CONFIG.get("color", "171717")).replace("#", "")

    async def on_submit(self, interaction):
        if not eh_admin(interaction):
            await interaction.response.send_message(
                "Somente administradores podem editar o painel.",
                ephemeral=True
            )
            return

        nova_cor = str(self.cor.value).strip().replace("#", "")
        try:
            int(nova_cor, 16)
        except ValueError:
            await interaction.response.send_message(
                "Cor inválida. Exemplo: 171717",
                ephemeral=True
            )
            return

        CONFIG["title"] = str(self.titulo.value).strip()
        CONFIG["description"] = str(self.descricao.value).strip()
        CONFIG["footer"] = str(self.rodape.value).strip()
        CONFIG["color"] = nova_cor.upper()
        salvar_config()

        atualizado = await atualizar_painel_existente()
        resposta = "Informações salvas."

        if atualizado:
            resposta += " O painel foi atualizado."
        else:
            resposta += " Use /painel para publicar o painel atualizado."

        await interaction.response.send_message(
            resposta,
            ephemeral=True
        )


class MenuEdicaoView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(
        label="Editar informações",
        style=discord.ButtonStyle.primary,
        emoji="📝"
    )
    async def editar_info(self, interaction, button):
        if not eh_admin(interaction):
            await interaction.response.send_message(
                "Somente administradores podem editar o painel.",
                ephemeral=True
            )
            return

        await interaction.response.send_modal(EditarEmbedModal())


# PUBLICAR PAINEL
@bot.tree.command(
    name="painel",
    description="Publica o painel Gerador de Samples"
)
@app_commands.default_permissions(administrator=True)
async def painel(interaction: discord.Interaction):
    if not eh_admin(interaction):
        await interaction.response.send_message(
            "Somente administradores podem publicar o painel.",
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    try:
        arquivos, _, _ = arquivos_e_imagens()
        mensagem = await interaction.channel.send(
            files=arquivos,
            view=GuruLayout()
        )

        CONFIG["channel_id"] = mensagem.channel.id
        CONFIG["message_id"] = mensagem.id
        salvar_config()

        await interaction.followup.send(
            "✅ Painel publicado!",
            ephemeral=True
        )
    except Exception as erro:
        print(f"Erro ao publicar painel: {erro}")
        await interaction.followup.send(
            "Não consegui publicar o painel. Confira o erro no Termux.",
            ephemeral=True
        )


# MENU DE EDIÇÃO
@bot.tree.command(
    name="editarpainel",
    description="Abre o menu de edição do painel"
)
@app_commands.default_permissions(administrator=True)
async def editarpainel(interaction: discord.Interaction):
    if not eh_admin(interaction):
        await interaction.response.send_message(
            "Somente administradores podem editar o painel.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        "## ⚙️ Editar painel\nEscolha o que deseja alterar.",
        view=MenuEdicaoView(),
        ephemeral=True
    )


# CONFIGURAR IMAGENS
def extensao_imagem(nome):
    extensao = Path(nome).suffix.lower()
    if extensao not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        return ".png"
    return extensao


async def guardar_anexo(anexo, tipo):
    extensao = extensao_imagem(anexo.filename)
    destino = PASTA / f"guru_sampler_{tipo}{extensao}"
    await anexo.save(destino)
    return str(destino)


@bot.tree.command(
    name="configimagens",
    description="Configura as imagens do painel"
)
@app_commands.default_permissions(administrator=True)
@app_commands.describe(
    banner_url="Link da imagem grande",
    miniatura_url="Link da miniatura",
    banner_anexo="Arquivo da imagem grande",
    miniatura_anexo="Arquivo da miniatura"
)
async def configimagens(
    interaction: discord.Interaction,
    banner_url: str = None,
    miniatura_url: str = None,
    banner_anexo: discord.Attachment = None,
    miniatura_anexo: discord.Attachment = None
):
    if not eh_admin(interaction):
        await interaction.response.send_message(
            "Somente administradores podem configurar as imagens.",
            ephemeral=True
        )
        return

    if banner_url and banner_anexo:
        await interaction.response.send_message(
            "Escolha link ou anexo para o banner, não os dois.",
            ephemeral=True
        )
        return

    if miniatura_url and miniatura_anexo:
        await interaction.response.send_message(
            "Escolha link ou anexo para a miniatura, não os dois.",
            ephemeral=True
        )
        return

    for url in (banner_url, miniatura_url):
        if url and not url.strip().startswith(("https://", "http://")):
            await interaction.response.send_message(
                "Os links precisam começar com https:// ou http://.",
                ephemeral=True
            )
            return

    await interaction.response.defer(ephemeral=True)

    try:
        if banner_anexo:
            CONFIG["banner_path"] = await guardar_anexo(
                banner_anexo, "banner"
            )
            CONFIG["banner_url"] = ""
        elif banner_url is not None:
            CONFIG["banner_url"] = banner_url.strip()
            CONFIG["banner_path"] = ""

        if miniatura_anexo:
            CONFIG["thumbnail_path"] = await guardar_anexo(
                miniatura_anexo, "thumbnail"
            )
            CONFIG["thumbnail_url"] = ""
        elif miniatura_url is not None:
            CONFIG["thumbnail_url"] = miniatura_url.strip()
            CONFIG["thumbnail_path"] = ""

        salvar_config()
        atualizado = await atualizar_painel_existente()

        resposta = "✅ Configuração de imagens salva."
        resposta += (
            " Painel atualizado."
            if atualizado
            else " Use /painel para publicar o painel."
        )

        await interaction.followup.send(resposta, ephemeral=True)

    except Exception as erro:
        print(f"Erro ao configurar imagens: {erro}")
        await interaction.followup.send(
            "Não consegui salvar ou atualizar as imagens.",
            ephemeral=True
        )


# INICIALIZAÇÃO
@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")
    print("Guru Sampler está online.")


if __name__ == "__main__":
    if not TOKEN:
        print("ERRO: configure DISCORD_TOKEN antes de executar.")
        print('Exemplo: export DISCORD_TOKEN="SEU_TOKEN"')
    else:
        bot.run(TOKEN)
