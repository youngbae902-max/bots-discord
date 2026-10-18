import os
import random
import re
import shutil
import subprocess

TITULO = "GERAR SAMPLES AUDIO CELL"
ORIGEM = "/sdcard"
DESTINO = "/sdcard/Download/Audio_Cell/Samples_Geradas"
MAX_DURACAO = 10.0

EXTENSOES = (
    ".wav", ".mp3", ".m4a", ".aac", ".ogg",
    ".flac", ".opus", ".wma", ".aiff", ".amr"
)

ESTILOS = [
    "Grave pesado",
    "Agudo brilhante",
    "Estourado",
    "Vibrato",
    "Textura aspera",
    "Reto continuo"
]

def limpar():
    os.system("clear")

def cabecalho():
    limpar()
    print("=" * 42)
    print("          AUDIO CELL")
    print("       SAMPLE GENERATION")
    print("=" * 42)
    print("  PROCESSAMENTO DE AUDIO | WAV")
    print("-" * 42)

def pausa():
    input("\n  Pressione ENTER para continuar...")

def numero(pergunta, padrao, minimo, maximo, inteiro=False):
    while True:
        valor = input(f"  {pergunta} [{padrao}]: ").strip()
        try:
            resultado = (
                int(valor) if inteiro else float(valor.replace(",", "."))
            ) if valor else padrao

            if minimo <= resultado <= maximo:
                return resultado
        except ValueError:
            pass
        print(f"  Digite um valor entre {minimo} e {maximo}.")

def escolher(titulo, opcoes):
    print(f"\n  {titulo}")
    for i, opcao in enumerate(opcoes, 1):
        print(f"  [{i}] {opcao}")

    while True:
        valor = input("  Opcao: ").strip()
        if valor.isdigit() and 1 <= int(valor) <= len(opcoes):
            return int(valor) - 1
        print("  Escolha uma opcao valida.")

def nome_seguro(nome):
    nome = re.sub(r"[^A-Za-z0-9_-]+", "_", nome.strip())
    return nome.strip("_")[:45] or "AudioCell"

def localizar_audios():
    encontrados = []
    ignorar = (
        "/sdcard/Android",
        "/sdcard/Download/Audio_Cell"
    )

    for pasta, subpastas, arquivos in os.walk(ORIGEM):
        subpastas[:] = [
            p for p in subpastas
            if not any(
                os.path.abspath(os.path.join(pasta, p)).startswith(x)
                for x in ignorar
            )
        ]

        for arquivo in arquivos:
            if arquivo.lower().endswith(EXTENSOES):
                caminho = os.path.join(pasta, arquivo)
                if not caminho.startswith(DESTINO):
                    encontrados.append(caminho)

    return encontrados

def duracao_audio(caminho):
    comando = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        caminho
    ]
    try:
        r = subprocess.run(
            comando, capture_output=True, text=True, timeout=15
        )
        return float(r.stdout.strip())
    except Exception:
        return None

def montar_efeitos(estilo):
    if estilo == "Grave pesado":
        filtros = [
            "highpass=f=30",
            f"bass=g={random.randint(5, 14)}:f={random.randint(45, 120)}",
            f"lowpass=f={random.randint(2500, 7000)}"
        ]

    elif estilo == "Agudo brilhante":
        filtros = [
            f"treble=g={random.randint(3, 10)}",
            f"highpass=f={random.randint(150, 700)}"
        ]

    elif estilo == "Estourado":
        filtros = [
            f"acrusher=bits={random.randint(5, 11)}:mix={random.uniform(.4, .85):.2f}",
            f"equalizer=f={random.randint(100, 1000)}:width_type=o:width=1:g={random.randint(2, 8)}"
        ]

    elif estilo == "Vibrato":
        filtros = [
            f"tremolo=f={random.randint(3, 12)}:d={random.uniform(.15, .65):.2f}",
            f"equalizer=f={random.randint(100, 800)}:width_type=o:width=1:g={random.randint(-3, 6)}"
        ]

    elif estilo == "Textura aspera":
        filtros = [
            f"acrusher=bits={random.randint(7, 13)}:mix={random.uniform(.15, .55):.2f}",
            f"highpass=f={random.randint(40, 160)}",
            f"treble=g={random.randint(-2, 7)}"
        ]

    else:
        filtros = [
            "highpass=f=30",
            f"lowpass=f={random.randint(5000, 14000)}",
            f"equalizer=f={random.randint(60, 180)}:width_type=o:width=1:g={random.randint(2, 8)}"
        ]

    if random.random() < 0.35:
        filtros.append(
            f"aecho=0.8:0.45:{random.randint(35, 130)}:{random.uniform(.08, .2):.2f}"
        )

    filtros.append("alimiter=limit=0.92")
    return ",".join(filtros)

def criar_sample(origem, destino, estilo, limite):
    dur_original = duracao_audio(origem)

    if dur_original is None or dur_original <= 0:
        return False

    dur = min(float(limite), MAX_DURACAO, dur_original)
    temporario = destino + ".trecho_tmp.wav"

    try:
        if dur < 1.0:
            # Primeiro cria o microtrecho processado.
            comando_trecho = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", origem,
                "-t", f"{dur:.6f}",
                "-map", "0:a:0", "-vn",
                "-af", montar_efeitos(estilo),
                "-ar", "44100", "-ac", "1",
                "-c:a", "pcm_s16le",
                temporario
            ]

            r = subprocess.run(
                comando_trecho, capture_output=True, text=True,
                timeout=180
            )

            if r.returncode != 0 or not os.path.isfile(temporario):
                print("Erro ao criar microtrecho:", r.stderr[-400:])
                return False

            # Depois repete o arquivo até completar 10 segundos.
            comando_loop = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-stream_loop", "-1",
                "-i", temporario,
                "-t", "10",
                "-map", "0:a:0", "-vn",
                "-ar", "44100", "-ac", "1",
                "-c:a", "pcm_s16le",
                destino
            ]

            r = subprocess.run(
                comando_loop, capture_output=True, text=True,
                timeout=180
            )

            if r.returncode != 0:
                print("Erro ao repetir sample:", r.stderr[-400:])
                return False

        else:
            # Durações de 1 segundo ou mais mantêm o funcionamento normal.
            comando = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", origem,
                "-t", f"{dur:.3f}",
                "-map", "0:a:0", "-vn",
                "-af", montar_efeitos(estilo),
                "-ar", "44100", "-ac", "1",
                "-c:a", "pcm_s16le",
                destino
            ]

            r = subprocess.run(
                comando, capture_output=True, text=True, timeout=180
            )

            if r.returncode != 0:
                print("Erro FFmpeg:", r.stderr[-400:])
                return False

        if os.path.isfile(destino) and os.path.getsize(destino) > 44:
            return True

        return False

    except Exception as e:
        print("Erro ao gerar sample:", e)
        return False

    finally:
        if os.path.exists(temporario):
            os.remove(temporario)

def gerar_lote():
    cabecalho()
    print("  RANDOM LAB")
    print("-" * 42)

    quantidade = numero("Quantidade de samples", 10, 1, 200, True)
    duracao = numero("Duracao maxima em segundos (ex: 0.01 = 10 ms)", 5, .001, 10)
    prefixo = nome_seguro(
        input("  Nome dos arquivos [Cell]: ").strip() or "Cell"
    )

    arquivos = localizar_audios()

    if not arquivos:
        print("\n  Nenhum audio encontrado.")
        print("  Verifique a permissao de arquivos do Termux.")
        pausa()
        return

    print(f"\n  Audios encontrados: {len(arquivos)}")
    print("  Gerando samples...\n")

    os.makedirs(DESTINO, exist_ok=True)
    criadas = 0

    for i in range(quantidade):
        origem = random.choice(arquivos)
        estilo = random.choice(ESTILOS)
        nome = f"Sample {i+1}.wav"
        caminho = os.path.join(DESTINO, nome)

        ok = criar_sample(origem, caminho, estilo, duracao)

        if ok:
            criadas += 1
            print(f"  [{i+1}/{quantidade}] OK - {nome} ({estilo})")
        else:
            print(f"  [{i+1}/{quantidade}] Falha - {base}")

    print("\n" + "-" * 42)
    print(f"  Samples criadas: {criadas}/{quantidade}")
    print(f"  Pasta: {DESTINO}")
    pausa()

def gerar_personalizada():
    cabecalho()
    print("  CUSTOM LAB")
    print("-" * 42)

    arquivos = localizar_audios()
    if not arquivos:
        print("\n  Nenhum audio encontrado.")
        pausa()
        return

    print(f"\n  Arquivos disponiveis: {len(arquivos)}")

    indice = escolher("Estilo da sample", ESTILOS)
    duracao = numero("Duracao em segundos (ex: 0.01 = 10 ms)", 5, .001, 10)

    origem = random.choice(arquivos)
    padrao = nome_seguro(os.path.splitext(os.path.basename(origem))[0])
    nome = nome_seguro(
        input(f"  Nome da sample [{padrao}_Cell]: ").strip()
        or f"{padrao}_Cell"
    )

    os.makedirs(DESTINO, exist_ok=True)
    caminho = os.path.join(DESTINO, nome + ".wav")

    print("\n  Processando audio...")
    ok = criar_sample(origem, caminho, ESTILOS[indice], duracao)

    if ok:
        print("\n  SAMPLE CRIADA")
        print(f"  Arquivo: {caminho}")
    else:
        print("\n  Nao foi possivel processar esse audio.")

    pausa()

def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Instale o FFmpeg: pkg install ffmpeg -y")
        return

    while True:
        cabecalho()
        print("  [1] RANDOM LAB")
        print("      Gerar varias samples automaticamente")
        print()
        print("  [2] CUSTOM LAB")
        print("      Escolher estilo e duracao")
        print()
        print("  [3] SAIR")
        print()
        print("  DURACAO MAXIMA: 10 SEGUNDOS")

        opcao = input("\n  Selecione [1]: ").strip() or "1"

        if opcao == "1":
            gerar_lote()
        elif opcao == "2":
            gerar_personalizada()
        elif opcao == "3":
            print("\n  Audio Cell encerrado.")
            break
        else:
            print("\n  Opcao invalida.")
            pausa()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Operacao cancelada.")
