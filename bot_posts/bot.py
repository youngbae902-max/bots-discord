import os
import json
import time
import sqlite3
import logging
import mimetypes
from pathlib import Path
from datetime import datetime

import requests

BASE = Path.home() / "bot_posts"
AGENDA = BASE / "agenda.json"
DB = BASE / "publicacoes.db"

GRAPH_VERSION = os.getenv("IG_GRAPH_VERSION", "")
IG_TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
IG_USER_ID = os.getenv("IG_USER_ID", "")

TT_TOKEN = os.getenv("TT_ACCESS_TOKEN", "")
TT_PRIVACY = os.getenv("TT_PRIVACY", "SELF_ONLY")

TIKTOK = "https://open.tiktokapis.com"
GRAPH = "https://graph.facebook.com"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(BASE / "bot.log"),
        logging.StreamHandler()
    ]
)

def banco():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS publicacoes (
                job_id TEXT,
                plataforma TEXT,
                status TEXT,
                detalhe TEXT,
                atualizado TEXT,
                PRIMARY KEY (job_id, plataforma)
            )
        """)

def estado(job_id, plataforma):
    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT status FROM publicacoes "
            "WHERE job_id=? AND plataforma=?",
            (job_id, plataforma)
        ).fetchone()
    return row[0] if row else None

def registrar(job_id, plataforma, status, detalhe=""):
    with sqlite3.connect(DB) as con:
        con.execute("""
            INSERT INTO publicacoes
            (job_id, plataforma, status, detalhe, atualizado)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(job_id, plataforma) DO UPDATE SET
                status=excluded.status,
                detalhe=excluded.detalhe,
                atualizado=excluded.atualizado
        """, (
            job_id, plataforma, status, detalhe[:2000],
            datetime.now().isoformat(timespec="seconds")
        ))

def requisicao(method, url, **kwargs):
    r = requests.request(method, url, timeout=90, **kwargs)
    try:
        data = r.json()
    except ValueError:
        data = {"resposta": r.text[:1000]}
    if not r.ok:
        raise RuntimeError(
            f"HTTP {r.status_code}: {json.dumps(data, ensure_ascii=False)}"
        )
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(json.dumps(data["error"], ensure_ascii=False))
    return data

def instagram(job):
    if not all([GRAPH_VERSION, IG_TOKEN, IG_USER_ID]):
        raise RuntimeError(
            "Configure IG_GRAPH_VERSION, IG_ACCESS_TOKEN e IG_USER_ID."
        )

    video_url = job.get("instagram_video_url", "")
    if not video_url.startswith("https://"):
        raise RuntimeError(
            "O Instagram precisa de instagram_video_url pública em HTTPS."
        )

    base = f"{GRAPH}/{GRAPH_VERSION}"
    auth = {"access_token": IG_TOKEN}

    # Cria o contêiner do Reel.
    data = requisicao(
        "POST", f"{base}/{IG_USER_ID}/media",
        params={
            **auth,
            "media_type": "REELS",
            "video_url": video_url,
            "caption": job.get("legenda", ""),
            "share_to_feed": "true"
        }
    )
    container_id = data["id"]

    # Aguarda o processamento do vídeo.
    pronto = False
    for _ in range(60):
        time.sleep(5)
        status = requisicao(
            "GET", f"{base}/{container_id}",
            params={
                **auth,
                "fields": "status_code,status"
            }
        )
        codigo = status.get("status_code")
        if codigo == "FINISHED":
            pronto = True
            break
        if codigo == "ERROR":
            raise RuntimeError(
                f"Instagram não processou o vídeo: {status}"
            )

    if not pronto:
        raise RuntimeError(
            "O contêiner ainda não ficou pronto. Verifique no log antes de tentar novamente."
        )

    # Publica o Reel.
    resultado = requisicao(
        "POST", f"{base}/{IG_USER_ID}/media_publish",
        params={
            **auth,
            "creation_id": container_id
        }
    )
    return f"Instagram publicou media ID {resultado['id']}"

def tiktok(job):
    if not TT_TOKEN:
        raise RuntimeError("Configure TT_ACCESS_TOKEN.")

    arquivo = Path(job["video"])
    if not arquivo.is_file():
        raise RuntimeError(f"Vídeo não encontrado: {arquivo}")

    tamanho = arquivo.stat().st_size
    if tamanho == 0:
        raise RuntimeError("O vídeo está vazio.")

    headers = {
        "Authorization": f"Bearer {TT_TOKEN}",
        "Content-Type": "application/json"
    }

    # Consulta as regras atuais da conta.
    info = requisicao(
        "POST",
        f"{TIKTOK}/v2/post/publish/creator_info/query/",
        headers=headers,
        json={}
    )
    criador = info.get("data", {})
    opcoes = criador.get("privacy_level_options", [])

    if TT_PRIVACY not in opcoes:
        raise RuntimeError(
            f"Privacidade {TT_PRIVACY} indisponível. "
            f"Opções retornadas: {opcoes}"
        )

    duracao_max = criador.get("max_video_post_duration_sec")
    if duracao_max is not None:
        try:
            import subprocess
            resultado = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(arquivo)
                ],
                capture_output=True, text=True, check=True
            )
            duracao = float(resultado.stdout.strip())
            if duracao > duracao_max:
                raise RuntimeError(
                    f"Vídeo com {duracao:.1f}s; limite da conta: "
                    f"{duracao_max}s."
                )
        except FileNotFoundError:
            logging.warning("ffprobe não instalado; duração não verificada.")

    # Inicializa o envio do vídeo.
    chunk = min(10_000_000, tamanho)
    total_chunks = (tamanho + chunk - 1) // chunk

    inicio = requisicao(
        "POST",
        f"{TIKTOK}/v2/post/publish/video/init/",
        headers=headers,
        json={
            "post_info": {
                "title": job.get("legenda", ""),
                "privacy_level": TT_PRIVACY,
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
                "brand_content_toggle": False,
                "brand_organic_toggle": False
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": tamanho,
                "chunk_size": chunk,
                "total_chunk_count": total_chunks
            }
        }
    )

    dados = inicio.get("data", {})
    upload_url = dados.get("upload_url")
    publish_id = dados.get("publish_id")

    if not upload_url or not publish_id:
        raise RuntimeError(f"Resposta de inicialização inesperada: {inicio}")

    # Envia o arquivo em partes.
    with arquivo.open("rb") as f:
        inicio_byte = 0
        while inicio_byte < tamanho:
            bloco = f.read(chunk)
            fim_byte = inicio_byte + len(bloco) - 1

            mime = mimetypes.guess_type(arquivo.name)[0] or "video/mp4"
            r = requests.put(
                upload_url,
                headers={
                    "Content-Type": mime,
                    "Content-Length": str(len(bloco)),
                    "Content-Range": f"bytes {inicio_byte}-{fim_byte}/{tamanho}"
                },
                data=bloco,
                timeout=180
            )
            if not r.ok:
                raise RuntimeError(
                    f"Falha no envio TikTok: HTTP {r.status_code} "
                    f"{r.text[:1000]}"
                )
            inicio_byte = fim_byte + 1

    # Confere o resultado do processamento/publicação.
    for _ in range(60):
        time.sleep(5)
        status = requisicao(
            "POST",
            f"{TIKTOK}/v2/post/publish/status/fetch/",
            headers=headers,
            json={"publish_id": publish_id}
        )
        dados = status.get("data", {})
        codigo = dados.get("status")

        if codigo == "PUBLISH_COMPLETE":
            return f"TikTok publicou. ID: {publish_id}"
        if codigo in ("FAILED", "PUBLISH_FAILED"):
            raise RuntimeError(
                f"TikTok falhou: {dados.get('fail_reason', dados)}"
            )

    # Não marca como falha: o envio pode terminar depois.
    raise RuntimeError(
        f"Processamento ainda pendente. publish_id={publish_id}. "
        "Confira o status antes de reenviar."
    )

def executar(job, plataforma):
    job_id = str(job["id"])
    atual = estado(job_id, plataforma)

    if atual in ("publicado", "pendente_verificacao"):
        return

    registrar(job_id, plataforma, "em_andamento")
    try:
        if plataforma == "instagram":
            detalhe = instagram(job)
        elif plataforma == "tiktok":
            detalhe = tiktok(job)
        else:
            raise RuntimeError(f"Plataforma desconhecida: {plataforma}")

        registrar(job_id, plataforma, "publicado", detalhe)
        logging.info("%s | %s | %s", job_id, plataforma, detalhe)

    except Exception as e:
        mensagem = str(e)
        pendente = "pendente" in mensagem.lower() or "antes de tentar novamente" in mensagem.lower()
        registrar(
            job_id, plataforma,
            "pendente_verificacao" if pendente else "falhou",
            mensagem
        )
        logging.exception("%s | %s | %s", job_id, plataforma, mensagem)

def carregar_agenda():
    if not AGENDA.exists():
        AGENDA.write_text("[]", encoding="utf-8")
    with AGENDA.open(encoding="utf-8") as f:
        dados = json.load(f)
    if not isinstance(dados, list):
        raise ValueError("agenda.json deve conter uma lista de tarefas.")
    return dados

def main():
    banco()
    logging.info("Bot iniciado. Fuso horário: %s", time.tzname)

    while True:
        try:
            agora = datetime.now()

            for job in carregar_agenda():
                try:
                    data = datetime.fromisoformat(job["data_hora"])
                    if data > agora:
                        continue

                    if not job.get("id") or not job.get("video"):
                        logging.error("Tarefa sem id ou video: %s", job)
                        continue

                    plataformas = job.get("plataformas", [])
                    if not isinstance(plataformas, list):
                        continue

                    for plataforma in plataformas:
                        if plataforma not in ("instagram", "tiktok"):
                            logging.error(
                                "Plataforma inválida: %s", plataforma
                            )
                            continue
                        if estado(str(job["id"]), plataforma) is None:
                            executar(job, plataforma)

                except Exception:
                    logging.exception("Erro ao processar tarefa: %s", job)

        except Exception:
            logging.exception("Erro ao ler agenda.")

        time.sleep(30)

if __name__ == "__main__":
    main()
