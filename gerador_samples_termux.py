#!/usr/bin/env python3
# Gerador de samples por síntese — Termux / Android
# Gera WAV sem precisar de áudio de referência.

import math
import os
import random
import wave
import struct

SR = 44100
OUT_DIR = "/sdcard/Download"

def perguntar(texto, padrao, minimo=None, maximo=None, tipo=float):
    while True:
        s = input(f"{texto} [{padrao}]: ").strip()
        if not s:
            v = padrao
        else:
            try:
                v = tipo(s.replace(",", "."))
            except ValueError:
                print("Digite um valor válido.")
                continue
        if minimo is not None and v < minimo:
            print(f"O mínimo é {minimo}.")
            continue
        if maximo is not None and v > maximo:
            print(f"O máximo é {maximo}.")
            continue
        return v

def escolher(texto, opcoes, padrao):
    print("\n" + texto)
    for i, op in enumerate(opcoes, 1):
        print(f"  {i}. {op}")
    while True:
        s = input(f"Escolha [padrão {padrao}]: ").strip()
        if not s:
            return padrao - 1
        if s.isdigit() and 1 <= int(s) <= len(opcoes):
            return int(s) - 1
        print("Escolha um dos números da lista.")

def gerar():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("\n=== GERADOR DE SAMPLES WAV ===")
    print("Os valores padrão criam um som contínuo grave, áspero e com um pouco de agudo.")

    dur = perguntar("Duração em segundos", 10, 0.1, 120)
    forma = escolher("Movimento do som:", ["Reto/contínuo", "Vibrato", "Pulsante"], 1)
    vibrato_hz = 0.0
    vibrato_amt = 0.0
    if forma == 1:
        vibrato_hz = perguntar("Velocidade do vibrato (Hz)", 5, 0.1, 20)
        vibrato_amt = perguntar("Intensidade do vibrato (Hz de variação)", 8, 0, 100)
    elif forma == 2:
        pulsos = perguntar("Pulsos por segundo", 2, 0.2, 20)

    grave = perguntar("Volume do grave (0 a 100)", 72, 0, 100) / 100
    agudo = perguntar("Volume do agudo (0 a 100)", 8, 0, 100) / 100
    aspereza = perguntar("Aspereza/ruído (0 a 100)", 18, 0, 100) / 100
    dist = perguntar("Distorção/estouro (0 a 100)", 20, 0, 100) / 100
    freq_grave = perguntar("Frequência do grave em Hz (30–250)", 52, 30, 250)
    freq_agudo = perguntar("Frequência do agudo em Hz (300–8000)", 1250, 300, 8000)
    freq_meio = perguntar("Frequência da camada áspera em Hz (60–2000)", 104, 60, 2000)
    nome = input("\nNome do arquivo (sem .wav) [Minha_Sample]: ").strip()
    if not nome:
        nome = "Minha_Sample"
    nome = "".join(c if c.isalnum() or c in "-_ " else "_" for c in nome).strip()
    if not nome:
        nome = "Minha_Sample"
    caminho = os.path.join(OUT_DIR, nome + ".wav")

    total = int(SR * dur)
    random.seed()
    p_bass = p_mid = p_high = 0.0
    data = []
    for i in range(total):
        t = i / SR

        if forma == 1:
            mod = vibrato_amt * math.sin(2 * math.pi * vibrato_hz * t)
            env = 1.0
        elif forma == 2:
            phase = (t * pulsos) % 1.0
            env = 0.18 + 0.82 * (0.5 - 0.5 * math.cos(2 * math.pi * phase))
            mod = 0.0
        else:
            env = 1.0
            mod = 0.0

        fb = max(1.0, freq_grave + mod)
        p_bass += 2 * math.pi * fb / SR
        p_mid += 2 * math.pi * freq_meio / SR
        p_high += 2 * math.pi * freq_agudo / SR

        bass = math.sin(p_bass)
        mid = math.sin(p_mid)
        noise = random.uniform(-1.0, 1.0)
        rough = mid * (1 - aspereza * 0.45) + noise * aspereza
        high = math.sin(p_high)

        # Distorção controlável: de quase limpa até som bem saturado.
        mix = (grave * bass + 0.24 * rough + agudo * high) * env
        drive = 1.0 + dist * 24.0
        x = math.tanh(mix * drive)
        # Fade curto apenas para evitar clique no começo/fim.
        fade_in = min(1.0, t / 0.015)
        fade_out = min(1.0, max(0.0, (dur - t) / 0.025))
        data.append(x * fade_in * fade_out)

    peak = max((abs(x) for x in data), default=1.0)
    if peak > 0:
        data = [x * (0.92 / peak) for x in data]

    with wave.open(caminho, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, x)) * 32767))
            for x in data
        ))

    print("\nSample criada!")
    print("Arquivo:", caminho)
    print(f"Duração: {dur:g}s | WAV mono | {SR} Hz")
    print("Abra Arquivos > Download para ouvir.")

if __name__ == "__main__":
    try:
        gerar()
    except KeyboardInterrupt:
        print("\nCancelado.")
