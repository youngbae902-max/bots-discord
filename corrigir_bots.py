from pathlib import Path
from datetime import datetime
import shutil
import re

home = Path.home()
nomes = [
    "bot_vendas_beats.py",
    "bot_drumkit.py",
    "bot_samples.py",
    "bot_canais.py",
    "enviar_pasta.py",
    "laizxv_projetos.py",
    "contador_vendas.py",
]

backup = home / ("backup_bots_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
backup.mkdir()

for nome in nomes:
    p = home / nome
    if not p.exists():
        print(f"FALTANDO: {nome}")
        continue
    shutil.copy2(p, backup / nome)

p = home / "bot_vendas_beats.py"
if p.exists():
    codigo = p.read_text()
    antigo = '''        await produto["canal"].send(
            embed=embed,
            view=ProdutoPublicado(produto_id)
        )
        await interaction.response.edit_message(
            content="✅ Produto publicado com sucesso!",
            view=None
        )
        pendentes.pop(self.canal_id, None)'''

    novo = '''        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await produto["canal"].send(
                embed=embed,
                view=ProdutoPublicado(produto_id)
            )
            await interaction.message.edit(
                content="✅ Produto publicado com sucesso!",
                view=None
            )
            pendentes.pop(self.canal_id, None)
            await interaction.followup.send(
                "✅ Produto publicado com sucesso!", ephemeral=True
            )
        except Exception as erro:
            print(f"Erro ao publicar produto: {erro!r}")
            await interaction.followup.send(
                "❌ Não consegui publicar o produto. Verifique o log.",
                ephemeral=True
            )'''

    if antigo in codigo:
        p.write_text(codigo.replace(antigo, novo, 1))
        print("CORRIGIDO: confirmação de publicação em bot_vendas_beats.py")
    else:
        print("SEM ALTERAÇÃO: trecho de publicação diferente do esperado.")

# Verifica sintaxe antes de reiniciar.
import ast
falhas = []
for nome in nomes:
    p = home / nome
    if p.exists():
        try:
            ast.parse(p.read_text())
            print(f"SINTAXE OK: {nome}")
        except SyntaxError as e:
            falhas.append((nome, e))
            print(f"ERRO DE SINTAXE: {nome}: {e}")

if falhas:
    p = home / "bot_vendas_beats.py"
    original = backup / "bot_vendas_beats.py"
    if original.exists():
        shutil.copy2(original, p)
        print("Restaurei bot_vendas_beats.py por segurança.")
    raise SystemExit("Não reiniciei: há erros de sintaxe.")

print(f"Backups salvos em: {backup}")
