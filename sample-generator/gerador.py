
import random
import subprocess
from pathlib import Path

ENTRADA = Path("/sdcard/Download")
SAIDA = ENTRADA / "Minhas_Samples"

QUANTIDADE = 50
DURACAO_SAMPLE = 10
CORTE_MIN_MS = 50
CORTE_MAX_MS = 250


def executar(args):
    return subprocess.run(
        args, capture_output=True, text=False
    )


def duracao_audio(arquivo):
    resultado = executar([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(arquivo)
    ])
    if resultado.returncode != 0:
        return 0
    try:
        return float(resultado.stdout.strip())
    except ValueError:
        return 0


def gerar_sample(arquivo, destino, inicio, corte):
    trecho = executar([
        "ffmpeg", "-y", "-v", "error",
        "-ss", str(inicio),
        "-i", str(arquivo),
        "-t", str(corte),
        "-vn", "-ac", "1", "-ar", "44100",
        "-f", "wav", "pipe:1"
    ])

    if trecho.returncode != 0 or not trecho.stdout:
        return False

    import tempfile
    import os

    with tempfile.NamedTemporaryFile(
        suffix=".wav", delete=False
    ) as temporario:
        temporario.write(trecho.stdout)
        caminho = temporario.name

    try:
        executar([
            "ffmpeg", "-y", "-v", "error",
            "-stream_loop", "-1",
            "-i", caminho,
            "-t", str(DURACAO_SAMPLE),
            "-af", "afade=t=in:d=0.005,afade=t=out:st="
                  + str(DURACAO_SAMPLE - 0.02) + ":d=0.02",
            "-ar", "44100", "-c:a", "pcm_s16le",
            str(destino)
        ])
        return destino.exists() and destino.stat().st_size > 1000
    finally:
        os.unlink(caminho)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)

    audios = [
        p for p in ENTRADA.iterdir()
        if p.is_file()
        and p.suffix.lower() in
        (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac")
        and SAIDA not in p.parents
    ]

    if not audios:
        print("Coloque um áudio na pasta Download primeiro.")
        return

    print("\nÁudios encontrados:")
    for i, audio in enumerate(audios, 1):
        print(f"{i}. {audio.name}")

    try:
        escolha = int(input("\nEscolha o número do áudio: "))
        arquivo = audios[escolha - 1]
    except (ValueError, IndexError):
        print("Escolha inválida.")
        return

    duracao = duracao_audio(arquivo)
    if duracao <= CORTE_MAX_MS / 1000:
        print("O áudio é muito curto ou não pôde ser lido.")
        return

    print(f"\nGerando samples de: {arquivo.name}")

    criadas = 0
    for i in range(1, QUANTIDADE + 1):
        corte_ms = random.randint(CORTE_MIN_MS, CORTE_MAX_MS)
        corte = corte_ms / 1000
        inicio = random.uniform(0, duracao - corte)

        nome = SAIDA / f"sample_{i:03}_{corte_ms}ms.wav"

        if gerar_sample(arquivo, nome, inicio, corte):
            criadas += 1
            print(f"[{criadas}/{QUANTIDADE}] {nome.name}")
        else:
            print(f"Falha ao gerar sample {i}")

    print(f"\nConcluído! {criadas} samples salvas em:")
    print(SAIDA)


if __name__ == "__main__":
    main()

