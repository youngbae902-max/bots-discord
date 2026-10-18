import os
import discord

import emoji_compat

TOKEN = os.getenv("DISCORD_TOKEN", "")

CANAL_ID = 1546862551462051901

intents = discord.Intents.default()
intents.members = True

bot = discord.Client(intents=intents)


@bot.event
async def on_ready():
    print(f"Bot conectado: {bot.user}")


@bot.event
async def on_member_join(member):
    canal = bot.get_channel(CANAL_ID)

    if canal is None:
        try:
            canal = await bot.fetch_channel(CANAL_ID)
        except discord.DiscordException as erro:
            print(f"Erro ao encontrar o canal: {erro}")
            return

    embed = discord.Embed(
        title="— 𝖡𝖾𝗆-𝗏𝗂𝗇𝖽𝗈(𝖺) à 𝖼𝗈𝗆𝗎𝗇𝗂𝖽𝖺𝖽𝖾",
        description=(
            f" : Seja bem-vindo(a)! {member.mention} "
            "Eae vagabundo(a) aproveita nossas funcionalidades! 🤣🤣\n"
            "-# leia as regras antes de começar: <#1546860995094511666>"
        ),
        color=discord.Color.from_rgb(30, 30, 30)
    )

    # Foto de perfil de quem entrou
    embed.set_thumbnail(url=member.display_avatar.url)

    await canal.send(embed=embed)
    print(f"Boas-vindas enviadas para {member}")


bot.run(TOKEN)
