import os
import discord
from discord.ext import commands
import asyncio

TOKEN = os.getenv("DISCORD_TOKEN", "")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

class Painel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Enviar meu projeto",
        style=discord.ButtonStyle.primary,
        custom_id="laizxv:enviar"
    )
    async def enviar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "Envie seu projeto em um arquivo ZIP pelo chat e informe o nome do projeto.",
            ephemeral=True
        )

@bot.event
async def on_ready():
    bot.add_view(Painel())
    await bot.tree.sync()
    print(f"Conectado como {bot.user}")

@bot.command(name="projetos")
async def projetos(ctx):
    await ctx.send(
        "LAIZXV DOS PROJETOS\nClique abaixo para começar.",
        view=Painel()
    )

@bot.tree.command(name="projetos", description="Abrir painel de envio de projetos")
async def projetos_slash(interaction: discord.Interaction):
    await interaction.response.send_message(
        "LAIZXV DOS PROJETOS\nClique abaixo para começar.",
        view=Painel()
    )

async def main():
    if TOKEN == "COLE_SEU_MARCADOR_AQUI":
        print("Configure o marcador na linha TOKEN do código.")
        return
    await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
