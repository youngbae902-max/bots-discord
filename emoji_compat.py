
import re
import discord

PADRAO = re.compile(r"(?<![<:\w]):([A-Za-z0-9_]{1,32}):(?![0-9])")

def converter(texto, emojis):
    if not isinstance(texto, str):
        return texto

    def substituir(match):
        nome = match.group(1).casefold()
        emoji = emojis.get(nome)
        if emoji is None:
            return match.group(0)

        animado = "a" if emoji.animated else ""
        return f"<{animado}:{emoji.name}:{emoji.id}>"

    return PADRAO.sub(substituir, texto)

def preparar_embed(embed, emojis):
    novo = embed.copy()

    if novo.title:
        novo.title = converter(novo.title, emojis)
    if novo.description:
        novo.description = converter(novo.description, emojis)

    for i, campo in enumerate(novo.fields):
        novo.set_field_at(
            i,
            name=converter(campo.name, emojis),
            value=converter(campo.value, emojis),
            inline=campo.inline,
        )

    if novo.footer.text:
        novo.set_footer(
            text=converter(novo.footer.text, emojis),
            icon_url=novo.footer.icon_url,
        )

    if novo.author.name:
        novo.set_author(
            name=converter(novo.author.name, emojis),
            url=novo.author.url,
            icon_url=novo.author.icon_url,
        )

    return novo

def instalar():
    classe = discord.abc.Messageable
    original = classe.send

    if getattr(original, "_emoji_compat", False):
        return

    async def send_com_emojis(self, *args, **kwargs):
        estado = getattr(self, "_state", None)
        obter_cliente = getattr(estado, "_get_client", None)
        cliente = obter_cliente() if obter_cliente else None

        emojis = {}
        if cliente:
            for emoji in cliente.emojis:
                emojis[emoji.name.casefold()] = emoji

        args = list(args)

        if args and isinstance(args[0], str):
            args[0] = converter(args[0], emojis)
        elif isinstance(kwargs.get("content"), str):
            kwargs["content"] = converter(kwargs["content"], emojis)

        embed = kwargs.get("embed")
        if isinstance(embed, discord.Embed):
            kwargs["embed"] = preparar_embed(embed, emojis)

        embeds = kwargs.get("embeds")
        if embeds:
            kwargs["embeds"] = [
                preparar_embed(e, emojis)
                if isinstance(e, discord.Embed) else e
                for e in embeds
            ]

        return await original(self, *args, **kwargs)

    send_com_emojis._emoji_compat = True
    classe.send = send_com_emojis

instalar()
