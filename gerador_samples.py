import math, os, random, re, struct, wave

SR = 44100
OUT = "/sdcard/Download"

def perguntar(msg, padrao, minimo, maximo, inteiro=False):
    while True:
        s = input(f"{msg} [{padrao}]: ").strip().replace(",", ".")
        try:
            v = (int(s) if inteiro else float(s)) if s else padrao
            if minimo <= v <= maximo:
                return v
        except ValueError:
            pass
        print(f"Digite um valor entre {minimo} e {maximo}.")

def menu(titulo, opcoes, padrao=1):
    print("\n" + titulo)
    for i, op in enumerate(opcoes, 1):
        print(f" {i}. {op}")
    while True:
        s = input(f"Escolha [{padrao}]: ").strip()
        if not s:
            return padrao - 1
        if s.isdigit() and 1 <= int(s) <= len(opcoes):
            return int(s) - 1
        print("Escolha um número válido.")

def nome_seguro(nome):
    nome = re.sub(r"[^A-Za-z0-9_-]+", "_", nome.strip())
    return nome.strip("_") or "Sample"

def base():
    return {
        "dur": 10, "mov": "reto",
        "grave": .72, "agudo": .08,
        "asp": .18, "dist": .20,
        "fg": 52, "fm": 104, "fa": 1250,
        "vib_prof": 8, "vib_vel": 5,
        "pulsos": 2, "onda_prof": 12, "onda_vel": 1
    }

def gerar(c, caminho):
    random.seed(c.get("seed"))
    n = int(SR * c["dur"])
    pb = pm = pa = 0.0
    dados = []

    for i in range(n):
        t = i / SR
        mod, env = 0.0, 1.0

        if c["mov"] == "vibrato":
            mod = c["vib_prof"] * math.sin(
                2 * math.pi * c["vib_vel"] * t)
        elif c["mov"] == "pulsante":
            fase = (t * c["pulsos"]) % 1
            env = .18 + .82 * (.5 - .5 * math.cos(2*math.pi*fase))
        elif c["mov"] == "onda":
            mod = c["onda_prof"] * math.sin(
                2 * math.pi * c["onda_vel"] * t)

        pb += 2 * math.pi * max(1, c["fg"] + mod) / SR
        pm += 2 * math.pi * c["fm"] / SR
        pa += 2 * math.pi * c["fa"] / SR

        grave = math.sin(pb)
        meio = math.sin(pm)
        ruido = random.uniform(-1, 1)
        textura = meio * (1 - c["asp"]*.45) + ruido*c["asp"]
        agudo = math.sin(pa)

        som = (c["grave"]*grave + .24*textura +
               c["agudo"]*agudo) * env
        som = math.tanh(som * (1 + c["dist"]*24))

        entrada = min(1, t/.015)
        saida = min(1, max(0, (c["dur"]-t)/.025))
        dados.append(som * entrada * saida)

    pico = max((abs(x) for x in dados), default=1)
    if pico:
        dados = [x * .92/pico for x in dados]

    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, x))*32767))
            for x in dados
        ))

def personalizado():
    c = base()
    print("\n=== SAMPLE PERSONALIZADA ===")
    c["dur"] = perguntar("Duração em segundos", 10, .1, 120)

    i = menu("Movimento do som:", [
        "Reto/contínuo", "Vibrato", "Pulsante", "Onda"
    ])
    c["mov"] = ["reto", "vibrato", "pulsante", "onda"][i]

    print("\nIntensidade: 0 a 100")
    c["grave"] = perguntar("Grave", 72, 0, 100)/100
    c["agudo"] = perguntar("Agudo", 8, 0, 100)/100
    c["asp"] = perguntar("Aspereza/ruído", 18, 0, 100)/100
    c["dist"] = perguntar("Distorção/estouro", 20, 0, 100)/100

    print("\nFrequências em Hz")
    c["fg"] = perguntar("Frequência do grave", 52, 30, 250)
    c["fm"] = perguntar("Frequência da textura", 104, 60, 2000)
    c["fa"] = perguntar("Frequência do agudo", 1250, 300, 8000)

    if c["mov"] == "vibrato":
        c["vib_vel"] = perguntar("Velocidade do vibrato", 5, .1, 20)
        c["vib_prof"] = perguntar("Profundidade do vibrato", 8, 0, 100)
    elif c["mov"] == "pulsante":
        c["pulsos"] = perguntar("Pulsos por segundo", 2, .2, 20)
    elif c["mov"] == "onda":
        c["onda_vel"] = perguntar("Velocidade da onda", 1, .1, 10)
        c["onda_prof"] = perguntar("Profundidade da onda", 12, 0, 100)

    nome = nome_seguro(input("Nome do arquivo [Minha_Sample]: ") or "Minha_Sample")
    caminho = os.path.join(OUT, nome + ".wav")
    gerar(c, caminho)
    print("\nSample criada:", caminho)

def aleatorio():
    print("\n=== LOTE ALEATÓRIO ===")
    qtd = perguntar("Quantidade de samples", 10, 1, 200, True)
    dur = perguntar("Duração de cada sample em segundos", 10, .1, 120)
    nome = nome_seguro(input("Nome base [Aleatoria]: ") or "Aleatoria")
    pasta = os.path.join(OUT, "Samples_Aleatorias")
    os.makedirs(pasta, exist_ok=True)

    movimentos = ["reto", "vibrato", "pulsante", "onda"]
    for i in range(qtd):
        c = base()
        c["dur"] = dur
        c["mov"] = random.choice(movimentos)
        c["grave"] = random.uniform(.25, 1)
        c["agudo"] = random.uniform(0, .45)
        c["asp"] = random.uniform(0, .65)
        c["dist"] = random.uniform(0, .85)
        c["fg"] = random.uniform(35, 120)
        c["fm"] = random.uniform(70, 700)
        c["fa"] = random.uniform(500, 5000)
        c["vib_vel"] = random.uniform(2, 9)
        c["vib_prof"] = random.uniform(1, 18)
        c["pulsos"] = random.uniform(.5, 8)
        c["onda_prof"] = random.uniform(1, 35)
        c["onda_vel"] = random.uniform(.2, 4)
        c["seed"] = random.randrange(1, 10**9)

        caminho = os.path.join(pasta, f"{nome}_{i+1:03}.wav")
        gerar(c, caminho)
        print(f"{i+1}/{qtd} criada: {os.path.basename(caminho)}")

    print("\nConcluído! Pasta: Download/Samples_Aleatorias")

def main():
    while True:
        print("\n" + "="*36)
        print("       GERADOR DE SAMPLES WAV")
        print("="*36)
        i = menu("O que deseja fazer?", [
            "Criar sample personalizada",
            "Criar várias samples aleatórias",
            "Sair"
        ])
        if i == 0:
            personalizado()
        elif i == 1:
            aleatorio()
        else:
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelado.")
