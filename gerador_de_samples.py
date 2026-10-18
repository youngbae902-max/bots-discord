import os, random, subprocess, tempfile, math

DOWNLOAD = "/sdcard/Download"
PASTA = os.path.join(DOWNLOAD, "Samples")

def rodar(cmd):
    subprocess.run(
        cmd, check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

print(r"""
──────▄▀▄─────▄▀▄
─────▄█░░▀▀▀▀▀░░█▄
─▄▄──█░░░░░░░░░░░█──▄▄
█▄▄█─█░░▀░░┬░░▀░░█─█▄▄█
""")
print("=== GERADOR DE SAMPLES ===\n")
print(" [1] Módulo 1 — Microcorte de 10 ms")
print(" [2] Módulo 2 — Microcorte de 30 ms")
print(" [3] Ambos os módulos\n")

modulo = input("Escolha o módulo (1, 2 ou 3): ").strip()
if modulo not in ("1", "2", "3"):
    print("Opção inválida.")
    raise SystemExit

try:
    quantidade = int(input("Quantas samples gerar? ").strip())
    if quantidade < 1:
        raise ValueError
except ValueError:
    print("Digite uma quantidade inteira maior que zero.")
    raise SystemExit

nome = input("\nNome do áudio na pasta Download: ").strip().strip('"').strip("'")
origem = os.path.join(DOWNLOAD, os.path.basename(nome))

if not os.path.isfile(origem):
    print("Arquivo não encontrado na pasta Download.")
    raise SystemExit

duracao = float(subprocess.check_output([
    "ffprobe", "-v", "error",
    "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1",
    origem
], text=True).strip())

os.makedirs(PASTA, exist_ok=True)

existentes = []
for f in os.listdir(PASTA):
    if f.startswith("sample ") and f.endswith(".wav"):
        try:
            existentes.append(int(f[7:-4]))
        except ValueError:
            pass

numero = max(existentes, default=0) + 1

if modulo == "1":
    modulos = [0.01]
elif modulo == "2":
    modulos = [0.03]
else:
    modulos = [0.01, 0.03]

print(f"\nGerando {quantidade} samples...\n")
geradas = 0

with tempfile.TemporaryDirectory() as temp:
    for i in range(quantidade):
        ms = modulos[i % len(modulos)]

        if duracao <= ms:
            print("O áudio é curto demais para esse módulo.")
            break

        inicio = random.uniform(0, duracao - ms)
        trecho = os.path.join(temp, "trecho.wav")
        destino = os.path.join(PASTA, f"sample {numero}.wav")

        try:
            rodar([
                "ffmpeg", "-y", "-ss", str(inicio), "-i", origem,
                "-t", str(ms), "-vn", "-ac", "1", "-ar", "44100",
                "-c:a", "pcm_s16le", trecho
            ])
            rodar([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", trecho,
                "-t", "10", "-af", "volume=2", "-ac", "1",
                "-ar", "44100", "-c:a", "pcm_s16le", destino
            ])
            geradas += 1
            print(f"[{geradas}/{quantidade}] sample {numero}.wav")
            numero += 1
        except subprocess.CalledProcessError:
            print(f"Falha ao gerar a sample {numero}.")

print(f"\nConcluído! {geradas} samples geradas.")
print("Pasta: Download/Samples")
input("\nPressione Enter para fechar...")
