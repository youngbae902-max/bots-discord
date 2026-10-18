import discord
import os

TOKEN = input("Token do bot: ").strip()
CANAL_ID = 1546862551462051901
REGRAS_ID = 1546860995094511666

intents = discord.Intents.default()
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    try:
        canal = bot.get_channel(CANAL_ID) or await bot.fetch_channel(CANAL_ID)

        embed = discord.Embed(
            title="— 𝖡𝖾𝗆-𝗏𝗂𝗇𝖽𝗈(𝖺) à 𝖼𝗈𝗆𝗎𝗇𝗂𝖽𝖺𝖽𝖾",
            description=(
                f"Seja bem-vindo(a)! {bot.user.mention}\n"
                "Eae vagabundo(a), aproveita nossas funcionalidades! 🤣🤣\n"
                f"-# leia as regras antes de começar: <#{REGRAS_ID}>"
            ),
            color=discord.Color.from_rgb(30, 30, 30)
        )
        embed.set_thumbnail(url=bot.user.display_avatar.url)
        await canal.send(embed=embed)
        print("Teste enviado com sucesso!")
    except Exception as erro:
        print(f"Erro: {erro}")
    finally:
        await bot.close()

bot.run(TOKEN)
