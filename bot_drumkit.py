import os
import discord
from discord.ext import commands
from discord import app_commands

TOKEN = os.getenv("DISCORD_TOKEN", "")

# Coloque aqui o ID do canal que receberá as encomendas.
CANAL_PEDIDOS_ID = 0

intents = discord.Intents.default()
bot = commands.Bot(command_prefix=None, intents=intents)


class EncomendaModal(discord.ui.Modal):
    def __init__(self, tipo):
        super().__init__(title=f"Encomenda {tipo}")
        self.tipo = tipo

        self.nome = discord.ui.TextInput(
            label="Nome da encomenda",
            placeholder="Ex.: Drum Kit de Funk",
            max_length=100
        )
        self.estilo = discord.ui.TextInput(
            label="Estilo musical",
            placeholder="Ex.: Funk, Trap, Mandelão...",
            max_length=100
        )
        self.detalhes = discord.ui.TextInput(
            label="O que você deseja no kit?",
            placeholder="Descreva os samples e elementos desejados",
            style=discord.TextStyle.paragraph,
            max_length=1000
        )

        self.add_item(self.nome)
        self.add_item(self.estilo)
        self.add_item(self.detalhes)

    async def on_submit(self, interaction: discord.Interaction):
        canal = bot.get_channel(CANAL_PEDIDOS_ID)

        if canal is None and CANAL_PEDIDOS_ID:
            try:
                canal = await bot.fetch_channel(CANAL_PEDIDOS_ID)
            except discord.HTTPException:
                canal = None

        if canal is None:
            await interaction.response.send_message(
                "O canal de encomendas não está configurado. "
                "Defina CANAL_PEDIDOS_ID no código.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"Nova encomenda — {self.tipo}",
            color=discord.Color.blurple()
        )
        embed.add_field(
            name="Cliente",
            value=f"{interaction.user.mention}\n`{interaction.user.id}`",
            inline=False
        )
        embed.add_field(name="Nome", value=self.nome.value, inline=False)
        embed.add_field(name="Estilo", value=self.estilo.value, inline=False)
        embed.add_field(
            name="Detalhes",
            value=self.detalhes.value,
            inline=False
        )

        try:
            await canal.send(embed=embed)
        except discord.HTTPException:
            await interaction.response.send_message(
                "Não consegui enviar a encomenda. Verifique as permissões do bot.",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"Sua encomenda de **{self.tipo}** foi enviada!",
            ephemeral=True
        )


class BotaoEncomenda(discord.ui.Button):
    def __init__(self, tipo, estilo, emoji=None):
        super().__init__(
            label=tipo,
            style=estilo,
            emoji=emoji,
            custom_id=f"encomenda_{tipo.lower().replace(' ', '_')}"
        )
        self.tipo = tipo

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(EncomendaModal(self.tipo))


class Components(discord.ui.LayoutView):
    def __init__(self):
        super().__init__(timeout=None)

        self.add_item(
            discord.ui.Container(
                discord.ui.MediaGallery(
                    discord.MediaGalleryItem(
                        media="https://cdn.discordapp.com/ephemeral-attachments/1442529633919570057/1561473336536473722/605303.jpg?ex=6ad67ade&is=6ad5295e&hm=b8e0f9915bc7682b2f37d68feeb1c2daecd9549cc4d9ecc7ac50889bc16b7ae7"
                    )
                ),

                discord.ui.Separator(
                    visible=True,
                    spacing=discord.SeparatorSpacing.large
                ),

                discord.ui.Section(
                    discord.ui.TextDisplay(
                        content=(
                            "## <:emoji_9:1561335899957100555> MONTE SEU DRUM KIT\n"
                            "### **Crie um kit do seu jeito, com os elementos que você precisa para produzir.**\n"
                            "-# Fiz esse painel pensando em produtores pequenos que querem seus packs personalizados."
                        )
                    ),
                    accessory=discord.ui.Thumbnail(
                        media="https://cdn.discordapp.com/ephemeral-attachments/1442529633919570057/1561473087961043004/801_Sem_Titulo_20261018095128.png?ex=6ad67aa2&is=6ad52922&hm=cf2603712c22a996604d82e1e32a3f6dae871a2ec4c68a6458fd6f8281c1a0d2"
                    )
                ),

                discord.ui.Separator(
                    visible=True,
                    spacing=discord.SeparatorSpacing.large
                ),

                discord.ui.TextDisplay(
                    content=(
                        "### <:emoji_10:1561337175621247036> COMPRE E __GANHE!__\n"
                        "-# Confira abaixo os benefícios que você pode ganhar ao comprar.\n\n"
                        "<:emoji_11:1561337206327480414> **Cliente**\n"
                        "<@&1561342551993094154>\n"
                        "-# Receba ao comprar qualquer pack básico.\n\n"
                        "<:emoji_11:1561337206327480414> **Cliente PREMIUM**\n"
                        "<@&1561349172417011897>\n"
                        "-# Receba ao comprar qualquer pack Premium.\n"
                        "-# Acesso a um novo canal com conteúdos __FREE__ atualizados mensalmente."
                    )
                ),

                discord.ui.Separator(
                    visible=True,
                    spacing=discord.SeparatorSpacing.large
                ),

                discord.ui.TextDisplay(
                    content="### ESCOLHA SUA ENCOMENDA\nSelecione uma opção para preencher o formulário."
                ),

                discord.ui.ActionRow(
                    BotaoEncomenda(
                        "PACK BÁSICO",
                        discord.ButtonStyle.secondary,
                        emoji="<:emoji_9:1561335899957100555>"
                    ),
                    BotaoEncomenda(
                        "PACK PREMIUM",
                        discord.ButtonStyle.primary,
                        emoji="<:emoji_9:1561335899957100555>"
                    )
                )
            )
        )


@bot.event
async def setup_hook():
    bot.add_view(Components())
    await bot.tree.sync()


@bot.tree.command(
    name="send_components",
    description="Publica o painel de encomendas de Drum Kits"
)
@app_commands.default_permissions(administrator=True)
async def send_components(interaction: discord.Interaction):
    await interaction.response.send_message(view=Components())


@bot.event
async def on_ready():
    print(f"Bot conectado: {bot.user}")
    print("Use /send_components para publicar o painel.")


bot.run(TOKEN)
