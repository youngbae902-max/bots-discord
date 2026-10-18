from pathlib import Path
from datetime import datetime
import ast
import shutil

HOME = Path.home()

arquivos = [
    "bot_vendas_beats.py",
    "boas_vindas.py",
    "teste_boas_vindas.py",
    "enviar_pasta.py",
    "buscar_pessoas.py",
    "bot_canais.py",
    "bot_samples.py",
]

modulo = HOME / "emoji_compat.py"

codigo = r'''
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
'''

modulo.write_text(codigo, encoding="utf-8")
print(f"Modulo criado: {modulo}")

data = datetime.now().strftime("%Y%m%d_%H%M%S")
alterados = 0

for nome in arquivos:
    arquivo = HOME / nome

    if not arquivo.exists():
        print(f"[IGNORADO] Não encontrado: {nome}")
        continue

    texto = arquivo.read_text(encoding="utf-8")

    if "import emoji_compat" in texto:
        print(f"[OK] Já configurado: {nome}")
        continue

    try:
        arvore = ast.parse(texto)
    except SyntaxError as erro:
        print(f"[ERRO] {nome}: {erro}")
        continue

    linhas = texto.splitlines(keepends=True)
    linha_import = None

    for no in arvore.body:
        if isinstance(no, (ast.Import, ast.ImportFrom)):
            modulo_importado = (
                no.module if isinstance(no, ast.ImportFrom) else ""
            )
            importa_discord = (
                modulo_importado == "discord"
                or modulo_importado.startswith("discord.")
                or (
                    isinstance(no, ast.Import)
                    and any(a.name == "discord" for a in no.names)
                )
            )
            if importa_discord:
                linha_import = no.end_lineno
                break

    if linha_import is None:
        print(f"[IGNORADO] Não parece usar discord.py: {nome}")
        continue

    backup = arquivo.with_name(
        arquivo.name + f".backup_emojis_{data}"
    )
    shutil.copy2(arquivo, backup)

    linhas.insert(linha_import, "\nimport emoji_compat\n")
    arquivo.write_text("".join(linhas), encoding="utf-8")

    alterados += 1
    print(f"[OK] Configurado: {nome}")
    print(f"     Backup: {backup.name}")

print(f"\nConcluído. Arquivos configurados: {alterados}")
print("Reinicie os bots para aplicar as mudanças.")
