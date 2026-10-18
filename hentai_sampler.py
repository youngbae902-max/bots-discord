import os
import re
import json
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime

HOME = Path.home()
DOWNLOAD = Path("/sdcard/Download")
NAME_FILE = HOME / ".hentai_sampler_name.txt"
ART_FILE = HOME / ".hentai_sampler_art.txt"
HISTORY_FILE = HOME / ".hentai_sampler_history.jsonl"
DEFAULT_NAME = "HENTAI SAMPLER"

EXTENSIONS = {
    ".wav", ".flac", ".mp3", ".m4a", ".aac", ".ogg",
    ".opus", ".wma", ".aiff", ".aif", ".amr", ".mp4",
    ".webm", ".3gp", ".mka", ".alac"
}

RESET = "\033[0m"
WHITE = "\033[97m"
GRAY = "\033[90m"
RED = "\033[91m"
GREEN = "\033[92m"
BOLD = "\033[1m"


def clear():
    os.system("clear")


def center(text):
    width = min(shutil.get_terminal_size((40, 24)).columns, 72)
    return str(text).center(width)


def get_panel_name():
    try:
        return NAME_FILE.read_text(encoding="utf-8").strip() or DEFAULT_NAME
    except OSError:
        return DEFAULT_NAME


def header(subtitle="GERADOR DE SAMPLES", home=False):
    clear()
    if home:
        try:
            if ART_FILE.exists():
                for line in ART_FILE.read_text(encoding="utf-8").splitlines():
                    print(center(line))
                print()
        except OSError:
            pass
        print(RED + BOLD + center(get_panel_name()) + RESET)
        print(WHITE + center(subtitle) + RESET)
    else:
        print(WHITE + BOLD + center(subtitle) + RESET)
    print()


def pause():
    input(WHITE + "\nPressione Enter para continuar..." + RESET)


def run(args):
    return subprocess.run(
        args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )


def get_duration(path):
    result = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ])
    try:
        value = float(result.stdout.strip())
        return value if value > 0 else None
    except (ValueError, TypeError):
        return None


def safe_name(value):
    value = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", value)
    return value.strip(" .")[:90] or "Samples"


def ask_text(label, default=None):
    while True:
        suffix = f" [{default}]" if default else ""
        value = input(WHITE + f"{label}{suffix} (0 = voltar)\n> " + RESET).strip()
        if value == "0":
            return None
        if value:
            return value
        if default:
            return default
        print(RED + "Digite um valor válido." + RESET)


def ask_number(label, default, maximum=None):
    while True:
        value = input(
            WHITE + f"{label} [{default:g}] (0 = voltar)\n> " + RESET
        ).strip().replace(",", ".")
        if value == "0":
            return None
        if not value:
            return float(default)
        try:
            number = float(value)
            if number > 0 and (maximum is None or number <= maximum):
                return number
        except ValueError:
            pass
        print(RED + "Valor inválido." + RESET)


def ask_time(label, default, maximum=None):
    while True:
        value = input(
            WHITE + f"{label} em segundos [{default:g}] (0 = voltar)\n> " + RESET
        ).strip().replace(",", ".")
        if value == "0":
            return None
        if not value:
            return float(default)
        try:
            number = float(value)
            if number >= 0 and (maximum is None or number <= maximum):
                return number
        except ValueError:
            pass
        print(RED + "Tempo inválido." + RESET)


def list_audio():
    files = []
    if not DOWNLOAD.exists():
        return files
    for path in DOWNLOAD.rglob("*"):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            if not path.name.startswith(".hs_temp_"):
                files.append(path)
    return sorted(files, key=lambda p: str(p).lower())


def choose_file(files, title="SELECIONAR ÁUDIO"):
    if not files:
        header(title)
        print("Nenhum arquivo encontrado em Downloads.")
        pause()
        return None

    while True:
        header(title)
        for i, path in enumerate(files, 1):
            try:
                label = str(path.relative_to(DOWNLOAD))
            except ValueError:
                label = path.name
            print(f"[{i}] {label}")
        print("\n[0] Voltar")
        answer = input("\nNúmero do arquivo\n> ").strip()
        if answer == "0":
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(files):
            return files[int(answer) - 1]
        print(RED + "Escolha inválida." + RESET)
        pause()


def choose_audio():
    return choose_file(list_audio())


def record_history(action, source, output, details=""):
    entry = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "action": action,
        "source": str(source),
        "output": str(output),
        "details": details
    }
    try:
        with HISTORY_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass



def choose_good_start(source, clip_ms, preferred_start=0):
    """Tenta evitar silêncio ao escolher o início do sample."""
    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(source)
            ],
            capture_output=True, text=True, timeout=30
        )
        duration = float(probe.stdout.strip())
        clip_sec = clip_ms / 1000.0

        if duration <= clip_sec:
            return 0.0

        result = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-i", str(source),
                "-af", "silencedetect=noise=-45dB:d=0.06",
                "-f", "null", "-"
            ],
            capture_output=True, text=True, timeout=180
        )

        log = result.stderr
        starts = [
            float(x) for x in re.findall(
                r"silence_start:\s*([\d.]+)", log
            )
        ]
        ends = [
            float(x) for x in re.findall(
                r"silence_end:\s*([\d.]+)", log
            )
        ]

        silences = []
        for i, a in enumerate(starts):
            b = ends[i] if i < len(ends) else duration
            silences.append((max(0, a), min(duration, b)))

        regions = []
        cursor = 0.0
        for a, b in sorted(silences):
            if a > cursor:
                regions.append((cursor, a))
            cursor = max(cursor, b)
        if cursor < duration:
            regions.append((cursor, duration))

        valid = [
            (a, b) for a, b in regions
            if b - a >= clip_sec
        ]

        if not valid:
            return max(0.0, min(float(preferred_start), duration - clip_sec))

        a, b = random.choice(valid)
        return random.uniform(a, b - clip_sec)

    except Exception:
        return max(0.0, float(preferred_start))


def make_sample(source, output, start, clip_ms, output_seconds=10, semitones=0, speed_percent=150):
    clip = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="hs_temp_", suffix=".wav",
            dir=str(output.parent), delete=False
        ) as temp:
            clip = Path(temp.name)

        result = run([
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-y", "-ss", f"{start:.9f}", "-i", str(source),
            "-t", f"{clip_ms / 1000:.9f}",
            "-map", "0:a:0", "-vn", "-ac", "2", "-ar", "192000",
            "-c:a", "pcm_s16le", str(clip)
        ])

        if result.returncode != 0 or not clip.exists() or clip.stat().st_size <= 44:
            raise RuntimeError("Não foi possível extrair o recorte.")

        pitch_ratio = 2 ** (semitones / 12)
        result = run([
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-y", "-stream_loop", "-1", "-i", str(clip),
            "-t", f"{output_seconds:.6f}",
            "-map", "0:a:0", "-vn",
            "-af", f"atempo={speed_percent / 100:.6f},rubberband=pitch={pitch_ratio:.8f},loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(output)
        ])

        if result.returncode != 0:
            raise RuntimeError("Não foi possível repetir o recorte.")

        duration = get_duration(output)
        if duration is None or abs(duration - output_seconds) > 0.15:
            raise RuntimeError("A duração final não foi validada.")
    finally:
        if clip and clip.exists():
            clip.unlink()


def choose_clip_size():
    while True:
        header("TAMANHO DO RECORTE")
        print("[1] 15 ms - Muito bom (RECOMENDADO)")
        print("[2] 20 ms - Bom")
        print("[3] 200 ms - Se quiser algo diferente")
        print("[4] 300 ms - Nada a ver, mas dá pra tirar alguma coisa às vezes")
        print("[5] Ambos - misturar tudo")
        print("[0] Voltar")
        choice = input("\n> ").strip()

        if choice == "0":
            return None
        if choice == "1":
            return [15]
        if choice == "2":
            return [20]
        if choice == "3":
            return [200]
        if choice == "4":
            return [300]
        if choice == "5":
            return [15, 20, 200, 300]

        print(RED + "Escolha inválida." + RESET)
        pause()


def create_samples():
    source = choose_audio()
    if source is None:
        return

    duration = get_duration(source)
    if duration is None:
        print(RED + "Não foi possível ler esse áudio." + RESET)
        pause()
        return

    clip_sizes = choose_clip_size()
    if clip_sizes is None:
        return

    if max(clip_sizes) / 1000 >= duration:
        print(RED + "O áudio é curto demais para o tamanho escolhido." + RESET)
        pause()
        return

    print("\nPITCH")
    print("0 = original | positivo = mais agudo | negativo = mais grave")
    try:
        semitones = float(input("Alteração em semitons (-12 a 12): ").strip() or "0")
        while True:
            try:
                speed_percent = float(input("Velocidade em % (padrão 150): ").strip() or "150")
                if 25 <= speed_percent <= 400:
                    break
                print("Digite um valor entre 25 e 400.")
            except ValueError:
                print("Digite uma porcentagem válida.")

        if not -12 <= semitones <= 12:
            print("Valor fora do limite.")
            return
    except ValueError:
        print("Valor inválido.")
        return

    header("CONFIGURAR SAMPLES")
    print("Áudio:", source.name)
    print("Recortes:", " + ".join(f"{ms} ms" for ms in clip_sizes))

    quantity = ask_number("Quantidade (máximo 1000)", 10, 1000)
    if quantity is None:
        return
    folder = ask_text("Nome da pasta de destino")
    if folder is None:
        return
    prefix = ask_text("Nome base das samples", "Sample")
    if prefix is None:
        return

    output_dir = DOWNLOAD / safe_name(folder)
    prefix = safe_name(prefix)
    output_dir.mkdir(parents=True, exist_ok=True)

    created = failed = 0
    header("GERANDO SAMPLES")

    for i in range(1, int(quantity) + 1):
        output = output_dir / f"{prefix}_{i:03d}.wav"
        if output.exists():
            print(GRAY + f"[PULADA] {output.name} já existe." + RESET)
            failed += 1
            continue

        clip_ms = clip_sizes[(i - 1) % len(clip_sizes)]
        clip_seconds = clip_ms / 1000
        start = random.uniform(0, duration - clip_seconds)

        try:
            make_sample(source, output, start, clip_ms, 10, semitones, speed_percent)
            created += 1
            record_history(
                "Criar samples", source, output,
                f"recorte={clip_ms}ms; final=10s"
            )
            print(GREEN + f"[OK] {output.name} ({clip_ms} ms)" + RESET)
        except (RuntimeError, OSError) as error:
            failed += 1
            if output.exists():
                output.unlink()
            print(RED + f"[ERRO] {output.name}: {error}" + RESET)

    print(f"\nCriadas: {created}")
    print(f"Falhas/ignoradas: {failed}")
    print(f"Pasta: {output_dir}")
    pause()


def create_continuous():
    source = choose_audio()
    if source is None:
        return

    duration = get_duration(source)
    if duration is None:
        print(RED + "Não foi possível ler esse áudio." + RESET)
        pause()
        return

    header("SAMPLES CONTÍNUAS")
    print("Defina um recorte curto e quanto tempo ele será repetido.")
    clip_ms = ask_number("Tamanho do recorte em milissegundos", 30, 60000)
    if clip_ms is None:
        return
    if clip_ms / 1000 >= duration:
        print(RED + "O recorte precisa ser menor que o áudio." + RESET)
        pause()
        return

    output_seconds = ask_number("Duração final em segundos", 10, 3600)
    if output_seconds is None:
        return
    name = ask_text("Nome do arquivo de saída", "Continua")
    if name is None:
        return

    output = DOWNLOAD / (safe_name(name) + ".wav")
    if output.exists():
        answer = input("O arquivo existe. Sobrescrever? (s/n)\n> ").strip().lower()
        if answer != "s":
            return

    max_start = duration - clip_ms / 1000
    start = ask_time("Início do recorte em segundos", 0, max_start)
    if start is None:
        return
    if start > max_start:
        print(RED + "O recorte ultrapassa a duração do áudio." + RESET)
        pause()
        return

    try:
        make_sample(source, output, start, int(clip_ms), output_seconds)
        record_history(
            "Sample contínua", source, output,
            f"recorte={clip_ms}ms; duração={output_seconds}s; início={start}s"
        )
        print(GREEN + f"Arquivo criado: {output}" + RESET)
    except (RuntimeError, OSError) as error:
        if output.exists():
            output.unlink()
        print(RED + str(error) + RESET)
    pause()


def edit_sample():
    source = choose_file(list_audio(), "EDITAR SAMPLE")
    if source is None:
        return

    duration = get_duration(source)
    if duration is None:
        print(RED + "Não foi possível ler esse arquivo." + RESET)
        pause()
        return

    header("EDITAR SAMPLE")
    print("Arquivo:", source.name)
    print(f"Duração: {duration:.3f} segundos")

    start = ask_time("Ponto inicial", 0, duration)
    if start is None:
        return
    end = ask_time("Ponto final", duration, duration)
    if end is None:
        return
    if end <= start:
        print(RED + "O ponto final precisa ser maior que o inicial." + RESET)
        pause()
        return

    name = ask_text("Nome do novo arquivo", source.stem + "_editado")
    if name is None:
        return
    output = source.parent / (safe_name(name) + ".wav")

    if output.exists():
        print(RED + "Já existe um arquivo com esse nome." + RESET)
        pause()
        return

    result = run([
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-y", "-ss", str(start), "-i", str(source),
        "-t", str(end - start), "-map", "0:a:0", "-vn",
        "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(output)
    ])

    if result.returncode == 0 and get_duration(output) is not None:
        record_history("Editar sample", source, output,
                       f"início={start}s; final={end}s")
        print(GREEN + f"Arquivo editado: {output}" + RESET)
    else:
        if output.exists():
            output.unlink()
        print(RED + "Falha ao editar o áudio." + RESET)
    pause()


def show_history():
    header("HISTÓRICO")

    if not HISTORY_FILE.exists():
        print("Ainda não há operações registradas.")
        pause()
        return

    entries = []
    try:
        with HISTORY_FILE.open(encoding="utf-8") as file:
            for line in file:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError as error:
        print(RED + str(error) + RESET)
        pause()
        return

    if not entries:
        print("Histórico vazio.")
    else:
        for item in entries[-30:][::-1]:
            print("-" * 32)
            print("Data:", item.get("date", "?"))
            print("Ação:", item.get("action", "?"))
            print("Origem:", Path(item.get("source", "?")).name)
            print("Saída:", item.get("output", "?"))
            if item.get("details"):
                print("Detalhes:", item["details"])
    pause()


def manage_files():
    while True:
        header("GERENCIAR ARQUIVOS")
        print("[1] Ver informações")
        print("[2] Renomear arquivo")
        print("[3] Organizar em uma pasta")
        print("[0] Voltar")
        option = input("\n> ").strip()

        if option == "0":
            return

        if option == "1":
            source = choose_file(list_audio(), "INFORMAÇÕES DO ARQUIVO")
            if source is None:
                continue
            duration = get_duration(source)
            print("\nNome:", source.name)
            print("Caminho:", source)
            print(f"Tamanho: {source.stat().st_size / 1024:.1f} KB")
            print("Duração:", f"{duration:.3f} s" if duration else "Indisponível")
            pause()

        elif option == "2":
            source = choose_file(list_audio(), "RENOMEAR ARQUIVO")
            if source is None:
                continue
            name = ask_text("Novo nome sem extensão", source.stem)
            if name is None:
                continue
            target = source.with_name(safe_name(name) + source.suffix)
            if target.exists():
                print(RED + "Já existe um arquivo com esse nome." + RESET)
            else:
                try:
                    source.rename(target)
                    record_history("Renomear arquivo", source, target)
                    print(GREEN + f"Renomeado para: {target.name}" + RESET)
                except OSError as error:
                    print(RED + str(error) + RESET)
            pause()

        elif option == "3":
            source = choose_file(list_audio(), "ORGANIZAR ARQUIVO")
            if source is None:
                continue
            folder = ask_text("Nome da pasta de destino")
            if folder is None:
                continue
            target_dir = DOWNLOAD / safe_name(folder)
            target = target_dir / source.name
            if target.exists():
                print(RED + "Já existe um arquivo com esse nome na pasta." + RESET)
            else:
                try:
                    target_dir.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(source), str(target))
                    record_history("Organizar arquivo", source, target)
                    print(GREEN + f"Movido para: {target}" + RESET)
                except OSError as error:
                    print(RED + str(error) + RESET)
            pause()

        else:
            print(RED + "Opção inválida." + RESET)
            pause()


def change_panel_name():
    header("MUDAR NOME DO PAINEL")
    print("Nome atual:", get_panel_name())
    name = ask_text("Novo nome do painel")
    if name is None:
        return
    try:
        NAME_FILE.write_text(name[:60] + "\n", encoding="utf-8")
        print(GREEN + "Nome alterado." + RESET)
    except OSError as error:
        print(RED + str(error) + RESET)
    pause()



COLOR_FILE = HOME / ".hentai_sampler_colors.json"

COLOR_CODES = {
    "1": ("\033[97m", "Branco"),
    "2": ("\033[91m", "Vermelho"),
    "3": ("\033[92m", "Verde"),
    "4": ("\033[93m", "Amarelo"),
    "5": ("\033[94m", "Azul"),
    "6": ("\033[95m", "Magenta"),
    "7": ("\033[96m", "Ciano"),
    "8": ("\033[90m", "Cinza"),
}

def load_colors():
    result = {"home": "\033[97m", "exit": "\033[91m"}
    try:
        saved = json.loads(COLOR_FILE.read_text(encoding="utf-8"))
        valid = [item[0] for item in COLOR_CODES.values()]
        for key in ("home", "exit"):
            if saved.get(key) in valid:
                result[key] = saved[key]
    except (OSError, ValueError, TypeError):
        pass
    return result

def customize_colors():
    while True:
        header("CORES DA HOME")
        print("[1] Mudar cor dos textos da home")
        print("[2] Mudar cor do botão Sair")
        print("[3] Restaurar cores padrão")
        print("[0] Voltar")
        option = input("\\n> ").strip()

        if option == "0":
            return
        if option == "3":
            try:
                COLOR_FILE.unlink(missing_ok=True)
                print(GREEN + "Cores padrão restauradas." + RESET)
            except OSError as error:
                print(RED + str(error) + RESET)
            pause()
            continue
        if option not in ("1", "2"):
            print(RED + "Opção inválida." + RESET)
            pause()
            continue

        header("ESCOLHER COR")
        for key, (_, name) in COLOR_CODES.items():
            print(f"[{key}] {name}")
        print("[0] Voltar")
        choice = input("\\n> ").strip()
        if choice == "0":
            continue
        if choice not in COLOR_CODES:
            print(RED + "Opção inválida." + RESET)
            pause()
            continue

        colors = load_colors()
        colors["home" if option == "1" else "exit"] = COLOR_CODES[choice][0]
        try:
            COLOR_FILE.write_text(json.dumps(colors), encoding="utf-8")
            print(GREEN + "Cor salva!" + RESET)
        except OSError as error:
            print(RED + str(error) + RESET)
        pause()


def customize():
    while True:
        header("PERSONALIZAR")
        print("[1] Adicionar/trocar arte")
        print("[2] Excluir arte")
        print("[3] Mudar nome do painel")
        print("[4] Mudar cores da home")
        print("[0] Voltar")
        option = input("\n> ").strip()

        if option == "0":
            return
        elif option == "1":
            header("ADICIONAR ARTE ASCII")
            print("Cole sua arte. Digite FIM sozinho para salvar.")
            lines = []
            try:
                while True:
                    line = input()
                    if line.strip() == "FIM":
                        break
                    lines.append(line)
                art = "\n".join(lines).rstrip()
                if not art.strip():
                    print(RED + "Nenhuma arte informada." + RESET)
                else:
                    ART_FILE.write_text(art + "\n", encoding="utf-8")
                    print(GREEN + "Arte salva." + RESET)
            except (KeyboardInterrupt, EOFError, OSError) as error:
                print(RED + str(error) + RESET)
            pause()
        elif option == "2":
            try:
                if ART_FILE.exists():
                    ART_FILE.unlink()
                    print("Arte excluída.")
                else:
                    print("Não existe arte salva.")
            except OSError as error:
                print(RED + str(error) + RESET)
            pause()
        elif option == "3":
            change_panel_name()
        elif option == "4":
            customize_colors()
        else:
            print(RED + "Opção inválida." + RESET)
            pause()



def download_audio_link():
    from urllib.parse import urlparse

    formats = {
        "1": ("wav", "WAV"),
        "2": ("flac", "FLAC"),
        "3": ("mp3", "MP3"),
        "4": ("m4a", "M4A"),
        "5": ("aac", "AAC"),
        "6": ("vorbis", "OGG"),
        "7": ("opus", "OPUS"),
        "8": ("alac", "ALAC"),
    }

    if not shutil.which("yt-dlp"):
        print(RED + "yt-dlp não está instalado. Execute: pkg install yt-dlp" + RESET)
        pause()
        return

    while True:
        header("BAIXAR ÁUDIO POR LINK")
        print("Cole um link público de uma plataforma compatível.")
        url = ask_text("Link do vídeo ou áudio")
        if url is None:
            return

        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            print(RED + "Link inválido. Use um endereço http ou https." + RESET)
            pause()
            continue
        break

    # Identifica a plataforma e tenta obter o título/remetente.
    info = subprocess.run(
        [
            "yt-dlp", "--no-warnings", "--no-playlist",
            "--skip-download", "--print",
            "%(extractor_key)s|%(uploader)s|%(title)s", url
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    if info.returncode == 0 and info.stdout.strip():
        parts = info.stdout.strip().split("|", 2)
        extractor = parts[0] if parts else "Desconhecido"
        uploader = parts[1] if len(parts) > 1 else ""
        title = parts[2] if len(parts) > 2 else ""
        key = extractor.lower()

        if "youtube" in key:
            platform = "YouTube"
        elif "instagram" in key:
            platform = "Instagram"
        elif "tiktok" in key:
            platform = "TikTok"
        elif "soundcloud" in key:
            platform = "SoundCloud"
        else:
            platform = extractor or "Desconhecido"

        print("\nPlataforma:", platform)
        print("Remetente:", uploader or "Não identificado")
        print("Título:", title or "Não identificado")
    else:
        print("\nPlataforma: Desconhecido ou link não acessível.")
        print("O yt-dlp ainda tentará processar o link.")

    while True:
        header("FORMATO DE ÁUDIO")
        for key, (_, label) in formats.items():
            print(f"[{key}] {label}")
        print("[0] Voltar")
        choice = input("\nFormato desejado\n> ").strip()

        if choice == "0":
            return
        if choice in formats:
            audio_format, label = formats[choice]
            break
        print(RED + "Escolha inválida." + RESET)
        pause()

    # Salva o arquivo diretamente na pasta Downloads.
    output_template = str(DOWNLOAD / "%(title).80B_%(id)s.%(ext)s")

    header("BAIXANDO ÁUDIO")
    print("Formato:", label)
    print("Destino:", DOWNLOAD)
    print("Aguarde o término do download...\n")

    try:
        result = subprocess.run(
            [
                "yt-dlp", "--no-playlist", "--no-warnings",
                "--extract-audio", "--audio-format", audio_format,
                "--audio-quality", "0",
                "--print", "after_move:filepath",
                "-o", output_template, url
            ],
            stdout=subprocess.PIPE,
            stderr=None,
            text=True
        )

        lines = result.stdout.strip().splitlines()
        output = Path(lines[-1].strip()) if lines else None

        if (
            result.returncode == 0
            and output is not None
            and output.is_file()
            and output.stat().st_size > 0
        ):
            print(GREEN + "\nDownload concluído!" + RESET)
            print("Arquivo:", output.name)
            print("Formato:", label)
            print("Caminho:", output)
            record_history(
                "Baixar por link", url, output,
                f"plataforma={platform}; formato={label}; remetente={uploader}"
            )
        else:
            print(RED + "\nNão foi possível concluir o download." + RESET)
            print("O link pode ser incompatível, privado ou exigir autorização.")
            print("Confira se o yt-dlp está atualizado e se o link é acessível.")

    except (OSError, ValueError) as error:
        print(RED + f"Erro no download: {error}" + RESET)

    pause()


def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Instale as dependências com: pkg install python ffmpeg -y")
        return

    if not DOWNLOAD.is_dir():
        print("Execute primeiro: termux-setup-storage")
        return

    while True:
        header("GERADOR DE SAMPLES", home=True)
        colors = load_colors()
        print(colors["home"] + center("[1] Criar samples") + RESET)
        print(colors["home"] + center("[2] Samples contínuas") + RESET)
        print(colors["home"] + center("[3] Editar samples") + RESET)
        print(colors["home"] + center("[4] Histórico") + RESET)
        print(colors["home"] + center("[5] Gerenciar arquivos") + RESET)
        print(colors["home"] + center("[6] Personalizar") + RESET)
        print(colors["home"] + center("[7] Baixar áudio por link") + RESET)
        print(colors["exit"] + center("[0] Sair") + RESET)

        option = input("\n" + center("Escolha uma opção") + "\n> ").strip()

        try:
            if option == "1":
                create_samples()
            elif option == "2":
                create_continuous()
            elif option == "3":
                edit_sample()
            elif option == "4":
                show_history()
            elif option == "5":
                manage_files()
            elif option == "6":
                customize()
            elif option == "7":
                download_audio_link()
            elif option == "0":
                clear()
                print(center(get_panel_name() + " encerrado."))
                break
            else:
                print(RED + "Opção inválida." + RESET)
                pause()
        except KeyboardInterrupt:
            print(WHITE + "\nOperação cancelada." + RESET)
            pause()


if __name__ == "__main__":
    main()
