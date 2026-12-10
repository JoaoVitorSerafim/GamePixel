"""Space Invaders - PIXEL STATION.

Interface usada pelo main.py: iniciar(), tratar_evento(evento) e
desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena).
"""
import math
import random

import pygame

from sistemas.recordes import registrar_pontuacao, carregar_recorde

LARGURA, ALTURA = 800, 600
DURACAO_ARMA = 12.0
MAX_VIDAS = 10
LINHA_INVASAO = 430

FUNDO = (8, 8, 28)
BRANCO = (235, 235, 255)
CINZA = (120, 120, 160)
ROXO = (170, 80, 255)
AZUL = (60, 170, 255)
ROSA = (255, 70, 170)
VERDE = (70, 255, 140)
AMARELO = (255, 220, 60)
CIANO = (70, 235, 235)
LARANJA = (255, 130, 50)

HABILIDADES = ["RAIO DE PLASMA", "RICOCHETE", "BOMBAS"]
# (nome, cor, habilidade_idx)
NAVES = [
    ("FALCON", AZUL, 0),
    ("PHANTOM", ROXO, 1),
    ("NOVA", AMARELO, 2),
]

# intervalo, deslocamentos laterais, aberturas (radianos), dano extra, cor
ARMAS = {
    "NORMAL": (0.24, (0,), (0,), 0, BRANCO),
    "RÁPIDO": (0.14, (0,), (0,), 0, AMARELO),
    "DUPLO": (0.28, (-16, 16), (0, 0), 0, AZUL),
    "TRIPLO": (0.35, (0, 0, 0), (-0.22, 0, 0.22), 0, VERDE),
    "DOZE": (0.48, (-5, 5), (0, 0), 1, ROSA),
}
MELHORIAS = ["DANO DO DISPARO", "DANO DO ESPECIAL", "VELOCIDADE DO TIRO"]

# vida, pontos, cor, fase em que aparece, chance relativa de surgir
TIPOS = {
    "SOLDADO": (1, 10, VERDE, 1, 6),
    "ATIRADOR": (1, 20, ROSA, 2, 3),      # mira na nave
    "TANQUE": (3, 30, ROXO, 3, 2),        # aguenta vários tiros
    "KAMIKAZE": (1, 25, AMARELO, 4, 2),   # persegue e ronda a nave
    "ESCUDEIRO": (2, 35, CIANO, 5, 2),    # escudo frontal resistente
    "TELEPORTE": (2, 40, (130, 240, 180), 6, 2),  # salta de posição na formação
    "BOMBARDEIRO": (2, 45, LARANJA, 7, 2), # atira em leque triplo
}


class Inimigo(pygame.Rect):
    __eq__ = object.__eq__  # compara o inimigo, não a posição


estado = {}
escolha = [0]


def _habilidade_atual():
    return NAVES[escolha[0]][2]


def iniciar():
    """Abre a tela de configuração (mantém a última nave escolhida)."""
    estado.clear()
    estado.update(
        fase="config",
        pontos=0,
        salvo=True,
        relogio=pygame.time.get_ticks(),
    )


def _nova_partida():
    estado.update(
        fase="jogo",
        pontos=0,
        vidas=3,
        onda=1,
        salvo=False,
        arma="NORMAL",
        tempo_arma=0.0,
        dano=1,
        dano_esp=2,
        cadencia=1.0,
        bolhas=[],
        angulo=0.0,
        tick=0.0,
        acerto_chefe=0,
        x=400.0,
        y=540.0,
        recarga=0.0,
        invulneravel=0.0,
        energia=0,
        bombas=3,
        laser=0.0,
        tiros=[],
        ricochetes=[],
        granadas=[],
        tiros_inimigos=[],
        particulas=[],
        explosoes=[],
        relogio=pygame.time.get_ticks(),
    )
    _nova_formacao()


def _criar(tipo, x, y, w=34, h=24):
    fase = estado["onda"]
    i = Inimigo(x, y, w, h)
    i.tipo = tipo
    i.mergulho = False
    i.imune = 0.0
    i.fx = float(i.centerx)
    i.fy = float(i.centery)
    i.vx = 0.0
    i.vy = 0.0
    i.escudo = 2 + (fase // 6) if tipo == "ESCUDEIRO" else 0
    i.timer_tp = random.uniform(2.2, 3.8)
    if tipo == "CHEFE":
        i.vida = 80 + 70 * max(0, fase // 10 - 1)
    else:
        i.vida = TIPOS[tipo][0] + (fase // 5)
    i.maxima = i.vida
    return i


def _sortear_tipo():
    nomes = [n for n, d in TIPOS.items() if estado["onda"] >= d[3]]
    pesos = [TIPOS[n][4] for n in nomes]
    return random.choices(nomes, pesos)[0]


def _chance_bolha_arma():
    """Aumenta conforme a fase avança (5% na fase 1 até 22% nas fases altas)."""
    return min(0.22, 0.05 + (estado["onda"] - 1) * 0.015)


def _chance_bolha_vida():
    """Mais rara que a bolha de arma (1.5% na fase 1 até 8% nas fases altas)."""
    return min(0.08, 0.015 + (estado["onda"] - 1) * 0.004)


def _preparar(modo):
    estado.update(
        modo=modo,
        inimigos=[],
        fila=0,
        tiros=[],
        tiros_inimigos=[],
        ricochetes=[],
        granadas=[],
        bolhas=[],
        laser=0.0,
        direcao=1,
        desloc_x=0.0,
        tiro_inimigo=2.0,
        mergulho=3.0,
        aviso=2.0,
        angulo=0.0,
        x=400.0,
        y=300.0 if modo == "especial" else 540.0,
    )


def _rodada_especial():
    _preparar("especial")
    estado["fila"] = 12 + estado["onda"]
    estado["surgir"] = 2.0


def _nova_formacao():
    """Chefe a cada 10 fases (seguido da especial), especial a cada 5."""
    fase = estado["onda"]
    if fase % 10 == 0:
        _preparar("chefe")
        estado["inimigos"] = [_criar("CHEFE", 320, 75, 160, 90)]
        estado["total"] = 1
        return
    if fase % 5 == 0:
        _rodada_especial()
        return
    _preparar("normal")
    linhas = 4 if fase < 3 else 5
    desenho = random.choice(["bloco", "v", "losango", "colunas", "xadrez", "solto"])
    regras = {
        "bloco": lambda f, c: True,
        "v": lambda f, c: abs(c - 4) in (f, f + 1) or f == 0,
        "losango": lambda f, c: abs(c - 4) + abs(f - linhas // 2) <= 4,
        "colunas": lambda f, c: c % 3 != 2,
        "xadrez": lambda f, c: (f + c) % 2 == 0,
        "solto": lambda f, c: random.random() < 0.65,
    }
    estado["inimigos"] = [
        _criar(_sortear_tipo(), 100 + c * 64, 65 + f * 38)
        for f in range(linhas)
        for c in range(9)
        if regras[desenho](f, c)
    ]
    estado["total"] = len(estado["inimigos"])


def _salvar():
    """Registra a partida no ranking central uma única vez."""
    if estado.get("salvo", True):
        return
    estado["salvo"] = True
    if estado["pontos"] > 0:
        try:
            registrar_pontuacao("space_invaders", estado["pontos"])
        except (OSError, ValueError) as erro:
            print("Erro ao salvar recorde:", erro)


def tratar_evento(evento):
    if evento.type == pygame.QUIT:
        _salvar()
        return
    if evento.type != pygame.KEYDOWN:
        return
    tecla = evento.key
    if tecla == pygame.K_ESCAPE:
        _salvar()
        return
    fase = estado.get("fase")
    if fase == "config":
        if tecla in (pygame.K_LEFT, pygame.K_a):
            escolha[0] = (escolha[0] - 1) % len(NAVES)
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            escolha[0] = (escolha[0] + 1) % len(NAVES)
        elif tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
            _nova_partida()
    elif fase == "powerup" and tecla in (pygame.K_1, pygame.K_2, pygame.K_3):
        if tecla == pygame.K_1:
            estado["dano"] += 1
        elif tecla == pygame.K_2:
            estado["dano_esp"] += 1
        else:
            estado["cadencia"] = max(0.35, estado["cadencia"] * 0.85)
        estado["fase"] = "jogo"
        estado["onda"] += 1
        _nova_formacao()
    elif fase == "jogo" and tecla == pygame.K_q:
        _usar_habilidade()
    elif fase == "fim" and tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
        iniciar()


def _girar(vx, vy):
    c, s = math.cos(estado["angulo"]), math.sin(estado["angulo"])
    return vx * c - vy * s, vx * s + vy * c


def _usar_habilidade():
    e = estado
    hab = _habilidade_atual()
    if hab == 2:
        if e["bombas"] > 0:
            e["bombas"] -= 1
            e["granadas"].append([e["x"], e["y"], *_girar(0, -380), 0.6])
    elif e["energia"] >= 100:
        e["energia"] = 0
        if hab == 0:
            e["laser"], e["tick"] = 3.0, 0.0
        else:
            for vx in (-360, -180, 60, 220, 400):
                e["ricochetes"].append([e["x"], e["y"], *_girar(vx, -380), 6.0])


def _particulas(x, y, cor, quantidade=10):
    for _ in range(quantidade):
        estado["particulas"].append([
            x,
            y,
            random.uniform(-140, 140),
            random.uniform(-140, 140),
            random.uniform(0.2, 0.65),
            cor,
        ])


def _destruir(inimigo):
    e = estado
    if inimigo not in e["inimigos"]:
        return
    e["inimigos"].remove(inimigo)
    e["pontos"] += (500 if inimigo.tipo == "CHEFE" else TIPOS[inimigo.tipo][1]) * e["onda"]

    if e["laser"] <= 0 and not e["ricochetes"]:
        e["energia"] = min(100, e["energia"] + 2)

    if _habilidade_atual() == 2 and random.random() < min(0.20, 0.07 + (e["onda"] - 1) * 0.01):
        e["bombas"] = min(3, e["bombas"] + 1)

    chefe = inimigo.tipo == "CHEFE"
    _particulas(
        *inimigo.center,
        AMARELO if chefe else TIPOS[inimigo.tipo][2],
        90 if chefe else 14,
    )

    if not chefe:
        rolagem = random.random()
        if rolagem < _chance_bolha_vida():
            e["bolhas"].append([*inimigo.center, "VIDA"])
        elif rolagem < _chance_bolha_vida() + _chance_bolha_arma():
            arma = random.choice([a for a in ARMAS if a != "NORMAL"])
            e["bolhas"].append([*inimigo.center, arma])


def _perder_vida():
    estado["vidas"] -= 1
    estado["arma"] = "NORMAL"
    estado["tempo_arma"] = 0.0
    estado["invulneravel"] = 1.8
    _particulas(estado["x"], estado["y"], AMARELO, 28)


def _dano(inimigo, valor, de_cima=False):
    if inimigo.tipo == "ESCUDEIRO" and inimigo.escudo > 0 and de_cima and not inimigo.mergulho:
        inimigo.escudo -= 1
        _particulas(inimigo.centerx, inimigo.top, CIANO, 6)
        return

    inimigo.vida -= valor
    if inimigo.vida <= 0:
        _destruir(inimigo)
    else:
        _particulas(*inimigo.center, BRANCO, 2)


def _explodir(x, y):
    estado["explosoes"].append([x, y, 0.35])
    for i in estado["inimigos"][:]:
        perto = (max(i.left, min(x, i.right)), max(i.top, min(y, i.bottom)))
        if math.dist((x, y), perto) <= 90:
            _dano(i, estado["dano_esp"], de_cima=False)


def _no_feixe(i):
    vx, vy = _girar(0, -1)
    dx, dy = i.centerx - estado["x"], i.centery - estado["y"]
    return dx * vx + dy * vy > 0 and abs(dx * vy - dy * vx) < 45 + i.w / 2


def _atualizar(dt):
    e = estado
    teclas = pygame.key.get_pressed()
    dx = teclas[pygame.K_d] - teclas[pygame.K_a]
    if e["modo"] == "especial":
        e["angulo"] += dx * 3.8 * dt
    else:
        dy = teclas[pygame.K_s] - teclas[pygame.K_w]
        e["x"] = max(24, min(LARGURA - 24, e["x"] + dx * 340 * dt))
        e["y"] = max(LINHA_INVASAO - 135, min(ALTURA - 24, e["y"] + dy * 280 * dt))

    e["recarga"] = max(0.0, e["recarga"] - dt)
    e["invulneravel"] = max(0.0, e["invulneravel"] - dt)
    e["laser"] = max(0.0, e["laser"] - dt)

    if e["arma"] != "NORMAL":
        e["tempo_arma"] -= dt
        if e["tempo_arma"] <= 0:
            e["arma"] = "NORMAL"
            e["tempo_arma"] = 0.0

    intervalo, lados, aberturas, extra, cor = ARMAS[e["arma"]]
    vel_tiro = 630 if e["arma"] == "NORMAL" else 570
    if teclas[pygame.K_SPACE] and e["recarga"] <= 0:
        e["recarga"] = intervalo * e["cadencia"]
        for lado, a in zip(lados, aberturas):
            ox, oy = _girar(lado, -22)
            vx, vy = _girar(vel_tiro * math.sin(a), -vel_tiro * math.cos(a))
            e["tiros"].append([e["x"] + ox, e["y"] + oy, vx, vy, e["dano"] + extra, cor])

    _mover_inimigos(dt)
    tela = pygame.Rect(0, 0, LARGURA, ALTURA)

    for tiro in e["tiros"][:]:
        tiro[0] += tiro[2] * dt
        tiro[1] += tiro[3] * dt
        area = pygame.Rect(int(tiro[0]) - 4, int(tiro[1]) - 4, 8, 8)
        n = area.collidelist(e["inimigos"])
        if n >= 0:
            alvo = e["inimigos"][n]
            if alvo.tipo == "CHEFE" and e["laser"] <= 0 and not e["ricochetes"]:
                e["acerto_chefe"] += 1
                if e["acerto_chefe"] % 2 == 0:
                    e["energia"] = min(100, e["energia"] + 1)
            de_cima = tiro[3] < 0 and area.bottom <= alvo.centery + 4
            _dano(alvo, tiro[4], de_cima=de_cima)
        if n >= 0 or not tela.colliderect(area):
            e["tiros"].remove(tiro)

    for i in e["inimigos"]:
        i.imune = max(0.0, i.imune - dt)

    for bola in e["ricochetes"][:]:
        bola[0] += bola[2] * dt
        bola[1] += bola[3] * dt
        bola[4] -= dt
        for eixo, limite in ((0, LARGURA), (1, ALTURA)):
            if not 6 <= bola[eixo] <= limite - 6:
                bola[eixo + 2] *= -1
                bola[eixo] = max(6, min(limite - 6, bola[eixo]))
        area = pygame.Rect(int(bola[0]) - 7, int(bola[1]) - 7, 14, 14)
        for n in area.collidelistall(e["inimigos"])[::-1]:
            alvo = e["inimigos"][n]
            if alvo.imune <= 0:
                alvo.imune = 0.35
                _dano(alvo, e["dano_esp"], de_cima=False)
        if bola[4] <= 0:
            e["ricochetes"].remove(bola)

    for b in e["granadas"][:]:
        b[0] += b[2] * dt
        b[1] += b[3] * dt
        b[4] -= dt
        area = pygame.Rect(int(b[0]) - 8, int(b[1]) - 8, 16, 16)
        if area.collidelist(e["inimigos"]) >= 0 or b[4] <= 0:
            e["granadas"].remove(b)
            _explodir(b[0], b[1])

    if e["laser"] > 0:
        e["tick"] -= dt
        if e["tick"] <= 0:
            e["tick"] = 0.3
            for i in [i for i in e["inimigos"] if _no_feixe(i)]:
                _dano(i, e["dano_esp"], de_cima=False)

    nave = pygame.Rect(int(e["x"]) - 16, int(e["y"]) - 14, 32, 30)
    for i in e["inimigos"][:]:
        toca = (i.mergulho or e["modo"] != "normal") and nave.colliderect(i)
        if toca:
            if i.tipo != "CHEFE" and (e["invulneravel"] <= 0 or e["modo"] == "especial"):
                e["inimigos"].remove(i)
            if e["invulneravel"] <= 0:
                _perder_vida()

    for tiro in e["tiros_inimigos"][:]:
        tiro[0] += tiro[2] * dt
        tiro[1] += tiro[3] * dt
        if nave.collidepoint(tiro[0], tiro[1]) and e["invulneravel"] <= 0:
            e["tiros_inimigos"].remove(tiro)
            _perder_vida()
        elif tiro[1] > ALTURA or tiro[1] < -20 or tiro[0] < -20 or tiro[0] > LARGURA + 20:
            e["tiros_inimigos"].remove(tiro)

    for b in e["bolhas"][:]:
        if e["modo"] == "especial":
            d = math.dist(b[:2], (e["x"], e["y"])) or 1
            b[0] += (e["x"] - b[0]) / d * 95 * dt
            b[1] += (e["y"] - b[1]) / d * 95 * dt
        else:
            b[1] += 95 * dt
        if math.dist(b[:2], (e["x"], e["y"])) < 32:
            if b[2] == "VIDA":
                e["vidas"] = min(MAX_VIDAS, e["vidas"] + 1)
                _particulas(e["x"], e["y"], VERDE, 16)
            else:
                e["arma"] = b[2]
                e["tempo_arma"] = DURACAO_ARMA
            e["bolhas"].remove(b)
        elif b[1] > ALTURA + 25 or b[1] < -25 or b[0] < -25 or b[0] > LARGURA + 25:
            e["bolhas"].remove(b)

    invadiu = e["modo"] == "normal" and any(
        i.bottom >= LINHA_INVASAO and not i.mergulho for i in e["inimigos"]
    )
    if e["vidas"] <= 0 or invadiu:
        e["fase"] = "fim"
        _salvar()
    elif not e["inimigos"] and not e["fila"] and not e["bolhas"]:
        if e["modo"] == "chefe":
            _rodada_especial()
        elif e["modo"] == "especial":
            e["fase"] = "powerup"
        else:
            e["onda"] += 1
            _nova_formacao()


def _perseguir(i, dt, velocidade):
    """Persegue a nave com inércia: se errar, faz a volta e tenta de novo."""
    dx, dy = estado["x"] - i.fx, estado["y"] - i.fy
    d = math.hypot(dx, dy) or 1
    i.vx += (dx / d * velocidade - i.vx) * min(1, 2.2 * dt)
    i.vy += (dy / d * velocidade - i.vy) * min(1, 2.2 * dt)
    i.fx = max(15, min(LARGURA - 15, i.fx + i.vx * dt))
    i.fy = max(55, min(ALTURA - 15, i.fy + i.vy * dt))
    i.center = (round(i.fx), round(i.fy))


def _mover_inimigos(dt):
    e = estado
    fase = e["onda"]
    e["aviso"] = max(0.0, e["aviso"] - dt)

    if e["modo"] == "especial":
        e["surgir"] -= dt
        if e["fila"] and e["surgir"] <= 0:
            e["fila"] -= 1
            e["surgir"] = max(0.5, 1.4 - 0.03 * fase)
            a = random.uniform(0, math.tau)
            i = _criar(_sortear_tipo(), 0, 0)
            i.center = (400 + round(480 * math.cos(a)), 300 + round(380 * math.sin(a)))
            i.fx, i.fy = i.center
            e["inimigos"].append(i)
        for i in e["inimigos"]:
            d = math.dist((i.fx, i.fy), (400, 300)) or 1
            v = min(120, 45 + 3 * fase) * (1.4 if i.tipo == "KAMIKAZE" else 1)
            i.fx += (400 - i.fx) / d * v * dt
            i.fy += (300 - i.fy) / d * v * dt
            i.center = (round(i.fx), round(i.fy))
        return

    if e["modo"] == "chefe":
        e["tiro_inimigo"] -= dt
        for c in e["inimigos"]:
            c.x += e["direcao"] * round((70 + 2 * fase) * dt)
            if c.right >= LARGURA - 15 or c.left <= 15:
                e["direcao"] = 1 if c.left <= 15 else -1
            if e["tiro_inimigo"] <= 0:
                e["tiro_inimigo"] = max(0.6, 1.4 - 0.02 * fase)
                for vx in (-160, -80, 0, 80, 160):
                    e["tiros_inimigos"].append([c.centerx, c.bottom, vx, 230])
        return

    for i in e["inimigos"]:
        if i.mergulho:
            _perseguir(i, dt, min(300, 190 + 8 * fase))
        elif i.tipo == "TELEPORTE" and e["aviso"] <= 0:
            i.timer_tp -= dt
            if i.timer_tp <= 0:
                i.timer_tp = random.uniform(2.4, 3.8)
                _particulas(i.centerx, i.centery, TIPOS["TELEPORTE"][2], 10)
                nx = max(35, min(LARGURA - 35, i.x + random.choice([-64, -32, 32, 64])))
                ny = max(65, min(340, i.y + random.choice([-24, 0, 24])))
                i.topleft = (nx, ny)
                _particulas(i.centerx, i.centery, TIPOS["TELEPORTE"][2], 12)

    grupo = [i for i in e["inimigos"] if not i.mergulho]
    if not grupo:
        return
    # Percurso mais longo: velocidade moderada e passo vertical menor por ida e volta
    velocidade = min(175, 24 + 8 * fase + (e["total"] - len(grupo)) * 1.2)
    e["desloc_x"] += velocidade * dt
    passo = int(e["desloc_x"])
    e["desloc_x"] -= passo
    for i in grupo:
        i.x += passo * e["direcao"]
    if (max(i.right for i in grupo) >= LARGURA - 15 and e["direcao"] > 0) or (
        min(i.left for i in grupo) <= 15 and e["direcao"] < 0
    ):
        e["direcao"] *= -1
        for i in grupo:
            i.y += min(16, 9 + fase * 0.5)

    if e["aviso"] > 0:
        return

    e["mergulho"] -= dt
    kamikazes = [i for i in grupo if i.tipo == "KAMIKAZE"]
    if kamikazes and e["mergulho"] <= 0:
        k = random.choice(kamikazes)
        k.mergulho = True
        k.fx, k.fy = float(k.centerx), float(k.centery)
        k.vx, k.vy = 0.0, 120.0
        e["mergulho"] = max(0.9, 3.5 - 0.25 * fase)

    e["tiro_inimigo"] -= dt
    if e["tiro_inimigo"] <= 0:
        pesos = [5 if i.tipo in ("ATIRADOR", "BOMBARDEIRO") else 1 for i in grupo]
        a = random.choices(grupo, pesos)[0]
        vy = min(420, 200 + 20 * fase)
        if a.tipo == "BOMBARDEIRO":
            for vx in (-110, 0, 110):
                e["tiros_inimigos"].append([a.centerx, a.bottom, vx, vy * 0.85])
        else:
            vx = 0
            if a.tipo == "ATIRADOR":
                tempo = max(0.2, (e["y"] - a.bottom) / vy)
                vx = max(-180, min(180, (e["x"] - a.centerx) / tempo))
            e["tiros_inimigos"].append([a.centerx, a.bottom, vx, vy])
        e["tiro_inimigo"] = max(0.28, 1.3 - 0.1 * fase)


def _efeitos(dt):
    for p in estado.get("particulas", [])[:]:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[4] -= dt
        if p[4] <= 0:
            estado["particulas"].remove(p)
    for x in estado.get("explosoes", [])[:]:
        x[2] -= dt
        if x[2] <= 0:
            estado["explosoes"].remove(x)


def _texto(sup, fonte, texto, cor, pos, ancora="center", maximo=760):
    imagem = fonte.render(str(texto), False, cor)
    if imagem.get_width() > maximo:
        altura = imagem.get_height() * maximo // imagem.get_width()
        imagem = pygame.transform.scale(imagem, (maximo, altura))
    sup.blit(imagem, imagem.get_rect(**{ancora: pos}))


def _bolha(sup, x, y, tipo_bolha, agora):
    eh_vida = tipo_bolha == "VIDA"
    cor = VERDE if eh_vida else ARMAS[tipo_bolha][4]
    escura = [c // 3 for c in cor]
    clara = [min(255, c + 80) for c in cor]
    pulso = math.sin(agora * 0.008) * 2.0
    raio = int(20 + pulso)
    ix, iy = int(x), int(y)

    bola = pygame.Surface((raio * 2 + 12, raio * 2 + 12), pygame.SRCALPHA)
    c = raio + 6
    pygame.draw.circle(bola, (*escura, 155), (c, c), raio)
    pygame.draw.circle(bola, (*cor, 75), (c, c), max(6, raio - 4))
    pygame.draw.circle(bola, cor, (c, c), raio, 3)
    pygame.draw.circle(bola, clara, (c, c), max(5, raio - 5), 1)
    pygame.draw.arc(
        bola,
        BRANCO,
        (c - raio + 4, c - raio + 4, (raio - 4) * 2, (raio - 4) * 2),
        0.6,
        1.9,
        2,
    )
    pygame.draw.circle(bola, BRANCO, (c - raio // 3, c - raio // 3), 2)
    sup.blit(bola, bola.get_rect(center=(ix, iy)))

    if eh_vida:
        pygame.draw.rect(bola, BRANCO, (c - 2, c - 7, 4, 14))
        pygame.draw.rect(bola, BRANCO, (c - 7, c - 2, 14, 4))
        sup.blit(bola, bola.get_rect(center=(ix, iy)))
    else:
        _texto(sup, estado["_fonte_pequena"], tipo_bolha, BRANCO, (ix, iy), maximo=44)


def _nave(sup, modelo, x, y, angulo=0.0):
    cor = NAVES[modelo][1]
    escura = [c // 2 for c in cor]
    clara = [min(255, c + 65) for c in cor]
    img = pygame.Surface((64, 64), pygame.SRCALPHA)
    formas = [
        [(0, -25), (8, -4), (27, 15), (8, 10), (0, 17), (-8, 10), (-27, 15), (-8, -4)],
        [(0, -23), (7, 0), (25, -15), (19, 19), (0, 8), (-19, 19), (-25, -15), (-7, 0)],
        [(0, -25), (15, -8), (25, 15), (8, 19), (-8, 19), (-25, 15), (-15, -8)],
    ]
    pontos = [(32 + a, 32 + b) for a, b in formas[modelo]]
    chama = 8 + pygame.time.get_ticks() // 60 % 3 * 3

    for lado in (-7, 7):
        pygame.draw.polygon(img, AMARELO, [(28 + lado, 44), (36 + lado, 44), (32 + lado, 44 + chama)])
        pygame.draw.polygon(img, ROSA, [(30 + lado, 44), (34 + lado, 44), (32 + lado, 40 + chama)])

    pygame.draw.polygon(img, cor, pontos)
    pygame.draw.polygon(img, escura, [(32, 13), (40, 40), (32, 47), (24, 40)])
    pygame.draw.line(img, clara, (32, 9), (32, 38), 2)
    pygame.draw.polygon(img, BRANCO, pontos, 2)
    pygame.draw.ellipse(img, AZUL, (28, 21, 8, 14))
    pygame.draw.ellipse(img, BRANCO, (30, 23, 3, 5))

    for lado in (13, 48):
        pygame.draw.rect(img, ROSA, (lado, 36, 4, 8))
        pygame.draw.rect(img, AMARELO, (lado + 1, 34, 2, 3))

    img = pygame.transform.rotate(img, -math.degrees(angulo))
    sup.blit(img, img.get_rect(center=(int(x), int(y))))


def _inimigo(sup, i):
    t = pygame.time.get_ticks() // 250 % 2
    if i.tipo == "CHEFE":
        pygame.draw.ellipse(sup, (95, 18, 65), i)
        pygame.draw.ellipse(sup, ROSA, i, 4)
        pygame.draw.ellipse(sup, ROXO, (i.x + 42, i.y - 16, 76, 48))
        pygame.draw.ellipse(sup, BRANCO, (i.x + 42, i.y - 16, 76, 48), 2)
        for lado, ponta in ((i.left, -1), (i.right, 1)):
            pygame.draw.polygon(
                sup,
                AMARELO,
                [(lado, i.centery - 18), (lado + 32 * ponta, i.y - 2), (lado, i.centery + 12)],
            )
            pygame.draw.line(
                sup,
                ROSA,
                (lado, i.centery - 4),
                (lado + 22 * ponta, i.centery - 4),
                3,
            )
        for n in range(5):
            pygame.draw.circle(
                sup,
                AMARELO if (n + t) % 2 else BRANCO,
                (i.x + 32 + n * 24, i.centery + 14),
                6,
            )
        pygame.draw.circle(sup, BRANCO, (i.centerx, i.y + 12), 14)
        pygame.draw.circle(sup, ROSA, (i.centerx, i.y + 14), 7)
        pygame.draw.circle(sup, FUNDO, (i.centerx + (2 if t else -2), i.y + 14), 3)
        pygame.draw.rect(sup, CINZA, (200, 62, 400, 8))
        pygame.draw.rect(sup, ROSA, (200, 62, 400 * max(0, i.vida) // max(1, i.maxima), 8))
        return

    cor = TIPOS[i.tipo][2]
    escura = [c // 2 for c in cor]
    x, y, cx = i.x, i.y, i.centerx
    for lado in (-1, 1):
        pygame.draw.line(sup, cor, (cx + lado * 8, y + 5), (cx + lado * (12 + t * 3), y - 4), 2)
        pygame.draw.circle(sup, AMARELO, (cx + lado * (12 + t * 3), y - 5), 2)
        pygame.draw.line(sup, cor, (cx + lado * 10, y + 16), (cx + lado * (18 - t * 4), y + 27), 3)

    if i.tipo == "TANQUE":
        pygame.draw.rect(sup, escura, i, border_radius=5)
        pygame.draw.rect(sup, cor, i.inflate(-8, -6), border_radius=3)
        pygame.draw.rect(sup, BRANCO, i, 2, border_radius=5)
        pygame.draw.rect(sup, CINZA, (cx - 4, i.bottom - 4, 8, 9))
    elif i.tipo == "KAMIKAZE":
        pygame.draw.polygon(sup, cor, [i.topleft, (cx, y + 6), i.topright, i.midbottom])
        pygame.draw.polygon(sup, BRANCO, [i.topleft, (cx, y + 6), i.topright, i.midbottom], 2)
        pygame.draw.circle(sup, ROSA, (cx, y + 11), 5)
    elif i.tipo == "ATIRADOR":
        pygame.draw.polygon(sup, cor, [i.midtop, i.midright, i.midbottom, i.midleft])
        pygame.draw.polygon(sup, BRANCO, [i.midtop, i.midright, i.midbottom, i.midleft], 2)
        pygame.draw.rect(sup, BRANCO, (cx - 2, i.bottom - 5, 4, 10))
    elif i.tipo == "ESCUDEIRO":
        pygame.draw.rect(sup, escura, i, border_radius=4)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=3)
        if i.escudo > 0 and not i.mergulho:
            pygame.draw.line(sup, BRANCO, (i.left - 2, y - 3), (i.right + 2, y - 3), 4)
            pygame.draw.line(sup, CIANO, (i.left - 2, y - 5), (i.right + 2, y - 5), 2)
    elif i.tipo == "TELEPORTE":
        pygame.draw.polygon(sup, cor, [(cx, y), (i.right, i.centery), (cx, i.bottom), (i.left, i.centery)])
        pygame.draw.circle(sup, BRANCO, (cx, i.centery), 4)
    elif i.tipo == "BOMBARDEIRO":
        pygame.draw.rect(sup, escura, i, border_radius=6)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=4)
        pygame.draw.rect(sup, AMARELO, (cx - 6, i.bottom - 4, 12, 5))
    else:
        pygame.draw.ellipse(sup, escura, i)
        pygame.draw.ellipse(sup, cor, (x + 4, y + 2, 26, 15))
        pygame.draw.ellipse(sup, BRANCO, i, 1)

    for olho in (cx - 8, cx + 3):
        pygame.draw.rect(sup, BRANCO, (olho, y + 7, 5, 5))
        pygame.draw.rect(sup, FUNDO, (olho + 1 + t, y + 9, 3, 3))

    for n in range(min(i.vida, 8) if i.maxima > 1 else 0):
        pygame.draw.rect(sup, VERDE, (x + n * 5, y - 8, 4, 3))


_temas_cenario = [
    ((6, 6, 24), (22, 10, 48), (150, 160, 170, ROXO), (640, 330, 200, AZUL), (300, 520, 150, ROSA), (690, 140), (45, 30, 90), (75, 50, 135), (130, 110, 195)),
    ((18, 6, 18), (42, 14, 24), (180, 150, 165, LARANJA), (620, 240, 180, ROSA), (240, 460, 155, AMARELO), (130, 135), (85, 28, 35), (135, 55, 45), (210, 130, 90)),
    ((5, 12, 26), (10, 34, 46), (220, 180, 180, CIANO), (580, 350, 190, VERDE), (360, 150, 145, AZUL), (670, 155), (20, 65, 85), (45, 115, 130), (110, 220, 220)),
    ((12, 8, 26), (34, 18, 52), (200, 190, 175, AMARELO), (590, 290, 185, ROXO), (220, 490, 150, AZUL), (685, 130), (80, 58, 22), (135, 105, 40), (235, 195, 85)),
    ((10, 5, 28), (28, 8, 58), (170, 140, 175, ROSA), (630, 310, 195, ROXO), (290, 480, 160, CIANO), (140, 150), (65, 18, 78), (115, 35, 125), (205, 95, 215)),
    ((6, 10, 24), (12, 28, 54), (190, 170, 170, VERDE), (610, 270, 180, AZUL), (260, 510, 145, CIANO), (680, 145), (20, 55, 75), (40, 105, 120), (95, 215, 165)),
    ((14, 7, 22), (38, 15, 36), (180, 160, 170, LARANJA), (600, 340, 190, ROXO), (320, 180, 150, ROSA), (125, 145), (75, 32, 58), (125, 58, 88), (225, 155, 95)),
]
_cenarios_cache = {}


def _construir_cenario(idx):
    topo, base, n1, n2, n3, p_pos, p_esc, p_cla, anel = _temas_cenario[idx % len(_temas_cenario)]
    ceu = pygame.Surface((LARGURA, ALTURA))
    for y in range(ALTURA):
        t = y / ALTURA
        cor_linha = (
            int(topo[0] + (base[0] - topo[0]) * t),
            int(topo[1] + (base[1] - topo[1]) * t),
            int(topo[2] + (base[2] - topo[2]) * t),
        )
        ceu.fill(cor_linha, (0, y, LARGURA, 1))

    nevoa = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    for x, y, raio, cor in (n1, n2, n3):
        for r in range(raio, 0, -20):
            bola = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            pygame.draw.circle(bola, (*cor, 7), (x, y), r)
            nevoa.blit(bola, (0, 0))
    ceu.blit(nevoa, (0, 0))

    px, py = p_pos
    pygame.draw.circle(ceu, p_esc, (px, py), 48)
    pygame.draw.circle(ceu, p_cla, (px - 12, py - 12), 30)
    pygame.draw.arc(ceu, anel, (px - 75, py - 16, 150, 34), 3.4, 6.1, 3)
    pygame.draw.arc(ceu, [c * 3 // 4 for c in anel], (px - 75, py - 16, 150, 34), 0.2, 2.9, 3)
    return ceu


def _cenario(sup, agora):
    idx = (estado.get("onda", 1) - 1) % len(_temas_cenario)
    if idx not in _cenarios_cache:
        _cenarios_cache[idx] = _construir_cenario(idx)
    sup.blit(_cenarios_cache[idx], (0, 0))

    for n in range(120):
        camada = n % 3 + 1
        y = (n * 97 + agora * camada // 60) % ALTURA
        piscar = 0.75 + 0.25 * math.sin(agora * 0.004 + n)
        brilho = min(255, int((70 + camada * 55) * piscar))
        sup.fill((brilho, brilho, 255), ((n * 137) % LARGURA, y, camada, camada))


def _desenhar_linha_invasao(sup):
    cor_linha = (75, 95, 145)
    for x in range(20, LARGURA - 20, 24):
        pygame.draw.line(sup, cor_linha, (x, LINHA_INVASAO), (x + 12, LINHA_INVASAO), 1)
    pygame.draw.line(sup, (110, 140, 200), (14, LINHA_INVASAO - 4), (14, LINHA_INVASAO + 4), 2)
    pygame.draw.line(sup, (110, 140, 200), (LARGURA - 14, LINHA_INVASAO - 4), (LARGURA - 14, LINHA_INVASAO + 4), 2)


def _desenhar_config(sup, ft, fp, fs):
    nome_nave, cor_nave, hab_idx = NAVES[escolha[0]]
    nome_hab = HABILIDADES[hab_idx]

    _texto(sup, ft, "SPACE INVADERS", VERDE, (400, 60))
    pygame.draw.rect(sup, cor_nave, (140, 135, 520, 84), 3, border_radius=8)
    _texto(sup, fs, "ESCOLHA SUA NAVE", cor_nave, (400, 156))
    _texto(sup, fp, f"<  {nome_nave}  >", BRANCO, (400, 190), maximo=500)

    _nave(sup, escolha[0], 400, 295)
    _texto(sup, fs, f"HABILIDADE: {nome_hab}", AMARELO, (400, 365))
    _texto(sup, fs, "CAPTURE BOLHAS PARA MUDAR O DISPARO", CINZA, (400, 415))

    _texto(sup, fs, "A/D OU SETAS: TROCAR NAVE   ENTER: JOGAR   ESC: VOLTAR", AZUL, (400, 495))
    _texto(sup, fs, "WASD: MOVER   ESPAÇO: ATIRAR   Q: ESPECIAL", CINZA, (400, 530))
    try:
        recorde = carregar_recorde("space_invaders")
    except (OSError, ValueError):
        recorde = None
    if isinstance(recorde, int):
        _texto(sup, fs, f"RECORDE: {recorde}", ROSA, (400, 570))


def _desenhar_jogo(sup, fs, agora):
    e = estado
    e["_fonte_pequena"] = fs
    if e["modo"] == "normal":
        _desenhar_linha_invasao(sup)

    if e["laser"] > 0:
        vx, vy = _girar(0, -1)
        fim = (e["x"] + vx * 900, e["y"] + vy * 900)
        for largura, cor in ((90, (70, 20, 120)), (56, ROXO), (20, BRANCO)):
            pygame.draw.line(sup, cor, (e["x"], e["y"]), fim, largura)

    for i in e["inimigos"]:
        _inimigo(sup, i)
    for t in e["tiros"]:
        pygame.draw.circle(sup, t[5], (int(t[0]), int(t[1])), 3 + min(4, t[4]))
    for x, y, tipo_bolha in e["bolhas"]:
        _bolha(sup, x, y, tipo_bolha, agora)
    for t in e["tiros_inimigos"]:
        pygame.draw.rect(sup, ROSA, (t[0] - 3, t[1] - 6, 6, 12))
    for b in e["ricochetes"]:
        pygame.draw.circle(sup, VERDE, (int(b[0]), int(b[1])), 7)
    for g in e["granadas"]:
        pygame.draw.circle(sup, AMARELO, (int(g[0]), int(g[1])), 9)
    for x, y, tempo in e["explosoes"]:
        raio = int(95 * (1 - tempo / 0.35)) + 6
        pygame.draw.circle(sup, AMARELO, (int(x), int(y)), raio, 4)
    for p in e["particulas"]:
        pygame.draw.rect(sup, p[5], (p[0], p[1], 4, 4))

    if e["invulneravel"] <= 0 or int(e["invulneravel"] * 10) % 2:
        _nave(sup, escolha[0], e["x"], e["y"], e["angulo"])

    _texto(sup, fs, f"PONTOS {e['pontos']}", BRANCO, (15, 15), "topleft", 260)
    _texto(sup, fs, f"FASE {e['onda']}", AZUL, (400, 15), "midtop", 180)
    _texto(sup, fs, f"VIDAS {e['vidas']}/{MAX_VIDAS}", ROSA, (785, 15), "topright", 220)

    texto_arma = f"ARMA: {e['arma']}"
    if e["arma"] != "NORMAL":
        texto_arma += f" {max(0.0, e['tempo_arma']):.1f}S"
    _texto(sup, fs, texto_arma, ARMAS[e["arma"]][4], (785, 40), "topright", 270)

    if _habilidade_atual() == 2:
        _texto(sup, fs, f"[Q] BOMBAS {e['bombas']}", AMARELO, (15, 40), "topleft", 300)
    else:
        pronto = e["energia"] >= 100
        cor = VERDE if pronto else ROXO
        pygame.draw.rect(sup, cor, (15, 40, e["energia"] * 2, 12))
        pygame.draw.rect(sup, BRANCO, (15, 40, 200, 12), 2)
        if pronto:
            _texto(sup, fs, "APERTE Q", VERDE, (225, 46), "midleft", 200)


def _desenhar_powerup(sup, fp, fs):
    pygame.draw.rect(sup, (12, 14, 38), (80, 130, 640, 340), border_radius=10)
    pygame.draw.rect(sup, VERDE, (80, 130, 640, 340), 4, border_radius=10)
    _texto(sup, fp, "ESCOLHA UM POWER-UP", AMARELO, (400, 175), maximo=580)

    opcoes = [
        (f"[1] {MELHORIAS[0]} ({estado['dano']})", ROSA),
        (f"[2] {MELHORIAS[1]} ({estado['dano_esp']})", CIANO),
        (f"[3] {MELHORIAS[2]} ({estado['cadencia']:.2f}X)", VERDE),
    ]
    for n, (rotulo, cor_destaque) in enumerate(opcoes):
        y = 248 + n * 58
        pygame.draw.rect(sup, (22, 26, 62), (120, y - 22, 560, 44), border_radius=6)
        pygame.draw.rect(sup, cor_destaque, (120, y - 22, 560, 44), 2, border_radius=6)
        _texto(sup, fp, rotulo, BRANCO, (400, y), maximo=520)

    _texto(sup, fs, "PRESSIONE 1, 2 OU 3 PARA CONTINUAR", CINZA, (400, 442), maximo=560)


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    if not estado:
        iniciar()
    agora = pygame.time.get_ticks()
    dt = min((agora - estado["relogio"]) / 1000, 0.05)
    estado["relogio"] = agora
    if estado["fase"] == "jogo":
        _atualizar(dt)
    _efeitos(dt)

    sup = pygame.Surface((LARGURA, ALTURA))
    _cenario(sup, agora)

    if estado["fase"] == "config":
        _desenhar_config(sup, fonte_titulo, fonte_pixel, fonte_pequena)
    else:
        _desenhar_jogo(sup, fonte_pequena, agora)
        if estado["fase"] == "jogo" and estado["aviso"] > 0:
            fase = estado["onda"]
            _texto(sup, fonte_titulo, f"FASE {fase}", AMARELO, (400, 305))
            modo = estado["modo"]
            aviso = {"chefe": "CHEFÃO!", "especial": "CERCO: A E D GIRAM A NAVE"}
            _texto(sup, fonte_pequena, aviso.get(modo, "PREPARE-SE"), ROSA, (400, 360))
        if estado["fase"] == "powerup":
            _desenhar_powerup(sup, fonte_pixel, fonte_pequena)
        if estado["fase"] == "fim":
            pygame.draw.rect(sup, FUNDO, (120, 190, 560, 200))
            pygame.draw.rect(sup, ROSA, (120, 190, 560, 200), 4)
            _texto(sup, fonte_titulo, "GAME OVER", ROSA, (400, 240), maximo=520)
            _texto(sup, fonte_pixel, f"PONTOS: {estado['pontos']}", AMARELO, (400, 300), maximo=520)
            _texto(sup, fonte_pequena, "ENTER: NOVA PARTIDA   ESC: MENU", BRANCO, (400, 355), maximo=520)

    largura, altura = tela.get_size()
    escala = min(largura / LARGURA, altura / ALTURA)
    tamanho = (int(LARGURA * escala), int(ALTURA * escala))
    tela.fill(FUNDO)
    tela.blit(
        pygame.transform.scale(sup, tamanho),
        ((largura - tamanho[0]) // 2, (altura - tamanho[1]) // 2),
    )