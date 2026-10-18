import os
import subprocess
import shutil

PASTA = "/sdcard/Download/Estetica"
os.makedirs(PASTA, exist_ok=True)

while True:
    os.system("clear")
    print("╔════════════════════════════╗")
    print("║     PINTEREST DOWNLOADER   ║")
    print("╠════════════════════════════╣")
    print("║ 1 - Buscar pessoa          ║")
    print("║ 2 - Abrir pasta            ║")
    print("║ 0 - Sair                   ║")
    print("╚════════════════════════════╝")

    op = input("\nEscolha: ").strip()

    if op == "0":
        break

    elif op == "2":
        subprocess.run(["termux-open", PASTA])

    elif op == "1":
        nome = input("\nNome para buscar no Pinterest: ").strip()
        if not nome:
            continue

        url = "https://www.pinterest.com/search/pins/?q=" + nome.replace(" ", "%20")

        print("\nTentando baixar imagens do Pinterest...")
        print("Destino:", PASTA)

        resultado = subprocess.run([
            "gallery-dl",
            "--directory", PASTA,
            "--range", "1-10",
            url
        ])

        if resultado.returncode == 0:
            print("\nDownload finalizado. Confira a pasta.")
        else:
            print("\nO Pinterest não permitiu a extração dessa busca.")
            print("Tente uma URL de um perfil ou de um pin específico.")

        input("\nEnter para continuar...")
