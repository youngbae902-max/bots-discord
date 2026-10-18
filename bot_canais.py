import os
import discord

import emoji_compat
from discord import app_commands

TOKEN = os.getenv("DISCORD_TOKEN", "")

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


class FormularioArtes(discord.ui.Modal, title="Substituir artes em massa"):
    antiga = discord.ui.TextInput(
        label="Arte atual (sequência exata)",
        placeholder="゙𝂽﹒",
        required=True,
        max_length=100
    )

    nova = discord.ui.TextInput(
        label="Nova arte",
        placeholder="✦﹒",
        required=True,
        max_length=100
    )

    async def on_submit(self, interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message(
                "Use este comando dentro de um servidor.",
                ephemeral=True
            )

        if not interaction.user.guild_permissions.manage_channels:
            return await interaction.response.send_message(
                "Você precisa da permissão Gerenciar Canais.",
                ephemeral=True
            )

        antiga = self.antiga.value
        nova = self.nova.value

        if antiga == nova:
            return await interaction.response.send_message(
                "A arte atual e a nova arte são iguais.",
                ephemeral=True
            )

        encontrados = [
            canal for canal in interaction.guild.text_channels
            if antiga in canal.name
        ]

        if not encontrados:
            return await interaction.response.send_message(
                f'Nenhum canal contém "{antiga}". Nada foi alterado.',
                ephemeral=True
            )

        await interaction.response.send_message(
            f"Encontrei **{len(encontrados)} canal(is)** com essa arte.\n\n"
            f"**De:** `{antiga}`\n"
            f"**Para:** `{nova}`\n\n"
            "Confirme para substituir apenas essa sequência nos canais encontrados.",
            view=ConfirmarAlteracao(encontrados, antiga, nova),
            ephemeral=True
        )


class ConfirmarAlteracao(discord.ui.View):
    def __init__(self, canais, antiga, nova):
        super().__init__(timeout=120)
        self.canais = canais
        self.antiga = antiga
        self.nova = nova

    @discord.ui.button(
        label="Confirmar substituição",
        style=discord.ButtonStyle.success
    )
    async def confirmar(self, interaction: discord.Interaction, button):
        if not interaction.user.guild_permissions.manage_channels:
            return await interaction.response.send_message(
                "Você não tem permissão para alterar canais.",
                ephemeral=True
            )

        await interaction.response.defer(ephemeral=True)

        alterados = 0
        erros = 0

        for canal in self.canais:
            nome_atual = canal.name

            if self.antiga not in nome_atual:
                continue

            nome_novo = nome_atual.replace(self.antiga, self.nova)

            # O Discord permite nomes de canal de até 100 caracteres.
            nome_novo = nome_novo[:100]

            if nome_novo == nome_atual:
                continue

            try:
                await canal.edit(
                    name=nome_novo,
                    reason="Substituição de arte em massa"
                )
                alterados += 1
            except discord.HTTPException as erro:
                erros += 1
                print(f'Falha no canal {canal.name} ({canal.id}): {erro}')

        self.stop()

        await interaction.followup.send(
            f"**Substituição concluída!**\n\n"
            f"Canais alterados: **{alterados}**\n"
            f"Falhas: **{erros}**",
            ephemeral=True
        )

    @discord.ui.button(
        label="Cancelar",
        style=discord.ButtonStyle.secondary
    )
    async def cancelar(self, interaction: discord.Interaction, button):
        self.stop()
        await interaction.response.send_message(
            "Operação cancelada. Nenhum canal foi alterado.",
            ephemeral=True
        )


@tree.command(
    name="painel_canais",
    description="Substitui artes nos nomes dos canais em massa"
)
@app_commands.default_permissions(manage_channels=True)
async def painel_canais(interaction: discord.Interaction):
    if not interaction.guild:
        return await interaction.response.send_message(
            "Use este comando dentro do servidor.",
            ephemeral=True
        )

    if not interaction.user.guild_permissions.manage_channels:
        return await interaction.response.send_message(
            "Você precisa da permissão Gerenciar Canais.",
            ephemeral=True
        )

    await interaction.response.send_modal(FormularioArtes())


@client.event
async def on_ready():
    try:
        await tree.sync()
        print(f"Conectado como {client.user}")
        print("Comando /painel_canais sincronizado.")
    except Exception as erro:
        print(f"Erro ao sincronizar comandos: {erro}")


client.run(TOKEN)
