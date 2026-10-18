import discord
import os

TOKEN = os.getenv("DISCORD_TOKEN", "")
CANAL_ID = 1559848654288715837

class Laizxv(discord.Client):
    async def on_ready(self):
        canal = self.get_channel(CANAL_ID)

        if canal is None:
            canal = await self.fetch_channel(CANAL_ID)

        embed = discord.Embed(
            title="📁 laizxv dos projetos",
            description=(
                "Oii! Sou a **laizxv dos projetos**!\n\n"
                "Vou arrumar os seus projetos do **FL Studio Mobile**.\n\n"
                "📦 **Envie seu projeto em arquivo `.ZIP` aqui no canal.**\n\n"
                "⚙️ O sistema de correção está em desenvolvimento."
            ),
            color=0x2B2D31
        )
        embed.set_footer(text="laizxv dos projetos")

        await canal.send(embed=embed)
        print("Embed publicado com sucesso!")
        await self.close()

intents = discord.Intents.default()
client = Laizxv(intents=intents)
client.run(TOKEN)
