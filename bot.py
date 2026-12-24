import discord
import os
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

class MeuBot(discord.Client):
    def __init__(self):
        super().__init__(
            intents=discord.Intents.default()
        )
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        print(f"Bot conectado: {self.user}")

bot = MeuBot()

def autorizado(interaction):
    return (
        interaction.guild is not None
        and interaction.user.guild_permissions.administrator
    )

@bot.tree.command(
    name="criar_canal",
    description="Cria um canal de texto"
)
async def criar_canal(
    interaction: discord.Interaction,
    nome: str
):
    if not autorizado(interaction):
        return await interaction.response.send_message(
            "Sem permissão.", ephemeral=True
        )

    canal = await interaction.guild.create_text_channel(nome)

    await interaction.response.send_message(
        f"Canal criado: {canal.mention}"
    )

@bot.tree.command(
    name="criar_categoria",
    description="Cria uma categoria"
)
async def criar_categoria(
    interaction: discord.Interaction,
    nome: str
):
    if not autorizado(interaction):
        return await interaction.response.send_message(
            "Sem permissão.", ephemeral=True
        )

    categoria = await interaction.guild.create_category(nome)

    await interaction.response.send_message(
        f"Categoria criada: {categoria.name}"
    )

@bot.tree.command(
    name="criar_cargo",
    description="Cria um cargo"
)
async def criar_cargo(
    interaction: discord.Interaction,
    nome: str
):
    if not autorizado(interaction):
        return await interaction.response.send_message(
            "Sem permissão.", ephemeral=True
        )

    cargo = await interaction.guild.create_role(name=nome)

    await interaction.response.send_message(
        f"Cargo criado: {cargo.mention}"
    )

@bot.tree.command(
    name="enviar",
    description="Envia uma mensagem pelo bot"
)
async def enviar(
    interaction: discord.Interaction,
    mensagem: str
):
    if not autorizado(interaction):
        return await interaction.response.send_message(
            "Sem permissão.", ephemeral=True
        )

    await interaction.response.send_message(
        "Mensagem enviada.", ephemeral=True
    )

    await interaction.channel.send(mensagem)

@bot.tree.command(
    name="servidor",
    description="Mostra a estrutura do servidor"
)
async def servidor(interaction: discord.Interaction):
    if not autorizado(interaction):
        return await interaction.response.send_message(
            "Sem permissão.", ephemeral=True
        )

    texto = f"Servidor: {interaction.guild.name}\n\n"

    for categoria in interaction.guild.categories:
        texto += f"📁 {categoria.name}\n"

        for canal in categoria.channels:
            texto += f" └ {canal.name}\n"

    await interaction.response.send_message(
        texto[:1900], ephemeral=True
    )

if TOKEN == "COLOQUE_SEU_TOKEN_AQUI" or not TOKEN:
    print("Configure o token no arquivo .env")
else:
    bot.run(TOKEN)
