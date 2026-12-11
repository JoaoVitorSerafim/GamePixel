"""Space Invaders - PIXEL STATION.

Interface usada pelo main.py: iniciar(), tratar_evento(evento) e
desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena).
"""
import array
import inspect
import json
import math
import os
import random

import pygame

from sistemas.recordes import registrar_pontuacao, carregar_recorde

try:
    from sistemas.recordes import carregar_nome_jogador
except ImportError:
    carregar_nome_jogador = None

LARGURA, ALTURA = 800, 600
MAX_FASE = 100
TEMPO_RECARGA_HABILIDADE = 15.0
DURACAO_ARMA = 12.0
DURACAO_ESCUDO = 5.0
DURACAO_BUFF = 7.0
MAX_VIDAS = 10
LINHA_INVASAO = 430
MAX_PARTICULAS = 400
MAX_EXPLOSOES = 40

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJETO_DIR = os.path.abspath(os.path.join(_BASE_DIR, ".."))
ARQUIVO_PERFIS = os.path.join(_PROJETO_DIR, "sistemas", "perfis_space_invaders.json")

FUNDO = (8, 8, 28)
PRETO = (4, 4, 10)
BRANCO = (235, 235, 255)
CINZA = (120, 120, 160)
ROXO = (170, 80, 255)
AZUL = (60, 170, 255)
ROSA = (255, 70, 170)
VERDE = (70, 255, 140)
AMARELO = (255, 220, 60)
CIANO = (70, 235, 235)
LARANJA = (255, 130, 50)
LILAS = (200, 140, 255)
VERMELHO_CLARO = (255, 100, 110)

# Habilidades principais (tecla R) na ordem exata:
# 0: FALCON -> RAIO DE PLASMA
# 1: PHANTOM -> RICOCHETE
# 2: NOVA -> BOMBA CLUSTER
# 3: ESTELAR -> BUMERANGUES
# 4: BIGODE -> BOMBAS SUPER
HABILIDADES_R = [
    "RAIO DE PLASMA",
    "RICOCHETE",
    "BOMBA CLUSTER",
    "BUMERANGUES",
    "BOMBAS SUPER",
]

# Habilidades secundárias escolhíveis por todas as naves (tecla C, carga mais lenta)
SECUNDARIAS_C = [
    "CAMPO ESTÁTICO",
    "ESQUADRÃO",
    "SOBRECARGA 7S",
]

# Ordem exata das naves: 1 FALCON, 2 PHANTOM, 3 NOVA, 4 ESTELAR, 5 BIGODE
NAVES = [
    ("FALCON", AZUL, 0, 1),
    ("PHANTOM", ROXO, 1, 10),
    ("NOVA", VERDE, 2, 20),
    ("ESTELAR", LARANJA, 3, 30),
    ("BIGODE", AMARELO, 4, 40),
]

# Ordem de desbloqueio: 1 bolha de tiro nas fases 1-5, +1 a cada 5 fases
ORDEM_ARMAS = ["RÁPIDO", "DUPLO", "TRIPLO", "DOZE", "CANHÃO", "ONDA"]

# intervalo, deslocamentos laterais, aberturas (radianos), dano extra, cor, raio_tiro, padrao
ARMAS = {
    "NORMAL": (0.22, (0,), (0,), 0, BRANCO, 5, "reto"),
    "RÁPIDO": (0.12, (0,), (0,), 0, AMARELO, 5, "reto"),
    "DUPLO": (0.25, (-16, 16), (0, 0), 0, AZUL, 5, "reto"),
    "TRIPLO": (0.31, (0, 0, 0), (-0.22, 0, 0.22), 0, VERDE, 5, "reto"),
    "DOZE": (0.46, (-14, -7, 0, 7, 14), (-0.40, -0.20, 0.0, 0.20, 0.40), 1, ROSA, 5, "leque_amplo"),
    "CANHÃO": (0.38, (0,), (0,), 2, LARANJA, 8, "reto"),
    "ONDA": (0.26, (-12, 0, 12), (0, 0, 0), 0, CIANO, 7, "onda"),
}

MELHORIAS = ["DANO DO DISPARO", "DANO DO ESPECIAL", "VELOCIDADE DO TIRO"]

# vida, pontos, cor, fase em que aparece, chance relativa de surgir
TIPOS = {
    "SOLDADO": (1, 10, VERDE, 1, 6),
    "ATIRADOR": (1, 20, ROSA, 2, 3),
    "TANQUE": (2, 30, ROXO, 3, 2),
    "KAMIKAZE": (1, 25, AMARELO, 4, 2),
    "ESCUDEIRO": (2, 35, CIANO, 5, 2),
    "TELEPORTE": (2, 40, (130, 240, 180), 6, 2),
    "BOMBARDEIRO": (2, 45, LARANJA, 7, 2),
    "CURANDEIRO": (2, 50, (120, 255, 190), 8, 2),
    "ZIGZAGUE": (1, 45, LILAS, 10, 2),
    "SNIPER": (2, 55, VERMELHO_CLARO, 11, 2),
    "DIVISOR": (2, 50, (255, 180, 90), 13, 2),
    "FANTASMA": (2, 60, (185, 205, 255), 15, 2),
    "IMÃ": (2, 55, (140, 190, 255), 16, 2),
    "ESCUDADO": (2, 55, (90, 210, 255), 18, 2),
    "SENTINELA": (2, 60, (255, 150, 90), 20, 2),
    "DESVIADOR": (2, 60, (180, 255, 130), 22, 2),
    "INVOCADOR": (3, 75, (220, 110, 255), 25, 2),
    "CAMALEÃO": (2, 65, (120, 250, 210), 28, 2),
    "EXPLOSIVO": (2, 65, (255, 110, 70), 30, 2),
}

SUBTIPOS_MINICHEFE = (
    "INTERCEPTOR",
    "GÁRGULA",
    "BASTIÃO",
    "VÓRTICE",
    "PULSAR",
    "MIRAGEM",
)

# (nome, cor_principal, cor_secundaria, vida_fase1, intervalo_tiro, estilo_tiro)
CHEFES = [
    ("VANGUARDA", ROSA, ROXO, 90, 1.05, "leque5"),
    ("GORGONA", VERDE, CIANO, 125, 0.94, "mirado_triplo"),
    ("TITÃ DE FERRO", LARANJA, AMARELO, 165, 0.88, "duplo_leque"),
    ("ESPECTRO", LILAS, ROXO, 210, 0.82, "leque7"),
    ("COLOSSO", AZUL, CIANO, 255, 0.76, "chuva_alternada"),
    ("HIDRA", VERDE, AMARELO, 310, 0.70, "espiral_dupla"),
    ("SOBRECARGA", AMARELO, ROSA, 370, 0.65, "duplo_leque"),
    ("LEVIATÃ", CIANO, AZUL, 435, 0.60, "leque7"),
    ("ARQUONTE", ROXO, LARANJA, 505, 0.55, "chuva_alternada"),
    ("SOBERANO DO VAZIO", ROSA, AMARELO, 600, 0.50, "soberano"),
]


class Inimigo(pygame.Rect):
    __eq__ = object.__eq__  # compara o inimigo, não a posição


estado = {}
escolha = [0]
escolha_sec = [0]
perfis_cache = {}
_perfis_carregados = False
_contador_minichefe = 0
_sons = {}
_rng_som = random.Random(42026)


def _sintetizar_som(duracao, freq_ini, freq_fim, ruido=0.0, forca=0.45, onda="seno"):
    init = pygame.mixer.get_init()
    if not init or init[1] != -16:
        return None
    taxa, _, canais = init
    amostras = array.array("h")
    fase_onda = 0.0
    n = max(1, int(taxa * duracao))
    for i in range(n):
        p = i / max(1, n)
        freq = freq_ini + (freq_fim - freq_ini) * p
        fase_onda += math.tau * freq / taxa
        if onda == "quadrada":
            base = 1.0 if math.sin(fase_onda) >= 0 else -1.0
        elif onda == "serra":
            base = 2.0 * ((fase_onda / math.tau) % 1.0) - 1.0
        else:
            base = math.sin(fase_onda)
        v = base * (1.0 - ruido) + _rng_som.uniform(-1.0, 1.0) * ruido
        ataque = min(1.0, i / max(1, min(220, n // 4)))
        decair = min(1.0, (n - i) / max(1, n * 0.65))
        amostra = int(max(-32767, min(32767, v * ataque * decair * forca * 32000)))
        amostras.extend([amostra] * canais)
    return pygame.mixer.Sound(buffer=amostras.tobytes())


def _criar_sons():
    if _sons or not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    receita = {
        "tiro_NORMAL": (0.08, 760, 240, 0.15, 0.32, "quadrada"),
        "tiro_RÁPIDO": (0.06, 980, 420, 0.10, 0.28, "quadrada"),
        "tiro_DUPLO": (0.09, 680, 290, 0.20, 0.34, "serra"),
        "tiro_TRIPLO": (0.11, 620, 220, 0.25, 0.36, "serra"),
        "tiro_DOZE": (0.17, 260, 65, 0.78, 0.45, "serra"),
        "tiro_CANHÃO": (0.20, 190, 48, 0.55, 0.48, "serra"),
        "tiro_ONDA": (0.13, 520, 880, 0.08, 0.34, "seno"),
        "tiro_drone": (0.05, 1120, 560, 0.05, 0.20, "quadrada"),
        "explosao_inimigo": (0.14, 240, 55, 0.75, 0.38, "serra"),
        "explosao_grande": (0.34, 150, 32, 0.90, 0.55, "serra"),
        "dano_jogador": (0.24, 185, 52, 0.45, 0.50, "serra"),
        "escudo_bloqueio": (0.12, 440, 720, 0.05, 0.36, "seno"),
        "item": (0.16, 460, 960, 0.0, 0.38, "seno"),
        "powerup": (0.24, 390, 920, 0.0, 0.42, "seno"),
        "laser": (0.38, 1200, 180, 0.25, 0.44, "serra"),
        "ricochete": (0.14, 840, 1240, 0.05, 0.32, "seno"),
        "bumerangue": (0.18, 540, 310, 0.15, 0.34, "seno"),
        "campo": (0.26, 320, 140, 0.10, 0.36, "seno"),
        "drones_hab": (0.20, 580, 860, 0.12, 0.34, "quadrada"),
        "buff": (0.22, 480, 1080, 0.05, 0.38, "seno"),
        "vitoria": (0.45, 440, 880, 0.0, 0.45, "seno"),
        "game_over": (0.50, 260, 55, 0.25, 0.48, "serra"),
    }
    for chave, args in receita.items():
        som = _sintetizar_som(*args)
        if som is not None:
            som.set_volume(0.55)
            _sons[chave] = som


def _tocar_som(chave, volume=0.55):
    if not _sons:
        _criar_sons()
    som = _sons.get(chave)
    if som is not None:
        som.set_volume(max(0.0, min(1.0, volume)))
        som.play()


def _nome_jogador_ativo():
    if carregar_nome_jogador is not None:
        try:
            nome = carregar_nome_jogador()
            if isinstance(nome, str) and nome.strip():
                return nome.strip().upper()
        except Exception:
            pass
    return "PILOTO_1"


def _normalizar_perfil(dados_perfil):
    if not isinstance(dados_perfil, dict):
        return {"fase_max": 1, "desbloqueadas": [0]}
    fase_max = dados_perfil.get("fase_max", 1)
    if not isinstance(fase_max, int) or fase_max < 1:
        fase_max = 1
    desb_raw = dados_perfil.get("desbloqueadas", [0])
    desb = {0}
    if isinstance(desb_raw, list):
        for item in desb_raw:
            if isinstance(item, int) and 0 <= item < len(NAVES):
                desb.add(item)
    for idx, (_, _, _, req_fase) in enumerate(NAVES):
        if fase_max >= req_fase:
            desb.add(idx)
    return {"fase_max": fase_max, "desbloqueadas": sorted(desb)}


def _carregar_perfis(forcar_disco=False):
    global perfis_cache, _perfis_carregados
    if _perfis_carregados and not forcar_disco:
        return perfis_cache
    try:
        if os.path.exists(ARQUIVO_PERFIS):
            with open(ARQUIVO_PERFIS, "r", encoding="utf-8") as arq:
                dados = json.load(arq)
                if isinstance(dados, dict):
                    perfis_cache = {
                        str(k): _normalizar_perfil(v)
                        for k, v in dados.items()
                    }
                    _perfis_carregados = True
                    return perfis_cache
    except (OSError, ValueError, TypeError):
        pass
    perfis_cache = {}
    _perfis_carregados = True
    return perfis_cache


def _salvar_perfis():
    try:
        os.makedirs(os.path.dirname(ARQUIVO_PERFIS), exist_ok=True)
        with open(ARQUIVO_PERFIS, "w", encoding="utf-8") as arq:
            json.dump(perfis_cache, arq, indent=2)
    except OSError:
        pass


def _perfil_atual():
    perfis = _carregar_perfis(forcar_disco=False)
    chave = _nome_jogador_ativo()
    if chave not in perfis:
        perfis[chave] = {"fase_max": 1, "desbloqueadas": [0]}
        _salvar_perfis()
    return perfis[chave]


def _sincronizar_desbloqueios_por_fase(fase_alcancada, forcar_disco=False):
    perfis = _carregar_perfis(forcar_disco=forcar_disco)
    chave = _nome_jogador_ativo()
    perfil_anterior = perfis.get(chave)
    perfil = _normalizar_perfil(perfil_anterior)
    fase_segura = max(1, int(fase_alcancada))
    nova_fase_max = max(perfil.get("fase_max", 1), fase_segura)
    desb = set(perfil.get("desbloqueadas", [0]))
    desb.add(0)
    for idx, (_, _, _, req_fase) in enumerate(NAVES):
        if nova_fase_max >= req_fase:
            desb.add(idx)
    novo_perfil = {"fase_max": nova_fase_max, "desbloqueadas": sorted(desb)}
    if perfil_anterior != novo_perfil:
        perfis[chave] = novo_perfil
        _salvar_perfis()


def _nave_desbloqueada(idx):
    return idx in _perfil_atual().get("desbloqueadas", [0])


def _habilidade_r_atual():
    return NAVES[escolha[0]][2]


def _habilidade_c_atual():
    return escolha_sec[0]


def _fator_dificuldade(fase=None):
    f = estado.get("onda", 1) if fase is None else fase
    if f < 10:
        return 0.90 + (f - 1) * 0.055
    if f < 50:
        return 1.55 + (f - 10) * 0.095
    return 5.45 + (f - 50) * 0.14


def _armas_desbloqueadas():
    """Fases 1-5: 1 bolha de tiro; +1 a cada 5 fases."""
    qtd = min(len(ORDEM_ARMAS), 1 + (estado.get("onda", 1) - 1) // 5)
    return ORDEM_ARMAS[:qtd]


def iniciar():
    """Abre a tela de configuração respeitando o perfil do nome do jogador."""
    _criar_sons()
    _sincronizar_desbloqueios_por_fase(1, forcar_disco=True)
    if not _nave_desbloqueada(escolha[0]):
        escolha[0] = 0
    estado.clear()
    estado.update(
        fase="config",
        pontos=0,
        salvo=True,
        relogio=pygame.time.get_ticks(),
    )


def _nova_partida():
    global _contador_minichefe
    _contador_minichefe = 0
    _sincronizar_desbloqueios_por_fase(1, forcar_disco=False)
    if not _nave_desbloqueada(escolha[0]):
        escolha[0] = 0
    estado.update(
        fase="jogo",
        pontos=0,
        vidas=4,
        onda=1,
        salvo=False,
        arma="NORMAL",
        tempo_arma=0.0,
        escudo_tempo=0.0,
        buff_tempo=0.0,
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
        energia_c=0.0,
        recarga_habilidade_r=0.0,
        recarga_habilidade_c=0.0,
        campo_tempo=0.0,
        drones_tempo=0.0,
        drones_ataque=[],
        campo_acertos=0,
        bombas=3,
        laser=0.0,
        tiros=[],
        ricochetes=[],
        granadas=[],
        clusters=[],
        bumerangues=[],
        tiros_inimigos=[],
        particulas=[],
        explosoes=[],
        relogio=pygame.time.get_ticks(),
    )
    _nova_formacao()


def _criar(tipo, x, y, w=34, h=24, sub=False, mini=False):
    global _contador_minichefe
    fase = estado["onda"]
    i = Inimigo(x, y, w, h)
    i.tipo = tipo
    i.mergulho = False
    i.imune = 0.0
    i.fx = float(i.centerx)
    i.fy = float(i.centery)
    i.vx = 0.0
    i.vy = 0.0
    i.escudo = (2 + (fase // 10)) if tipo == "ESCUDEIRO" else 0
    i.timer_tp = random.uniform(1.5, 3.1)
    i.timer_acao = random.uniform(1.0, 2.2)
    i.fase_zig = random.uniform(0.0, math.tau)
    i.inv_fase = 0
    i.rajada_restante = 0
    i.timer_rajada = 0.0
    i.timer_mini = random.uniform(1.0, 1.8)
    i.timer_tiro = random.uniform(0.25, 0.65)
    i.ataque_contador = 0
    i.camaleao_modo = 0
    i.fase_chefe = 1
    i.es_mini = mini
    i.subtipo_mini = SUBTIPOS_MINICHEFE[_contador_minichefe % len(SUBTIPOS_MINICHEFE)]

    if tipo == "CHEFE":
        idx_chefe = min(len(CHEFES) - 1, (fase // 10) - 1)
        i.chefe_idx = idx_chefe
        base_vida = CHEFES[idx_chefe][3]
        ciclo = max(0, (fase - 10) // 100)
        i.vida = int(base_vida * (1.10 + 0.35 * ciclo))
    elif tipo == "MINICHEFE":
        _contador_minichefe += 1
        extra_m = max(0, fase - 5) * 0.30 + max(0, fase - 50) * 0.18
        i.vida = max(8, int((9 + extra_m) * 0.62))
    elif sub:
        i.vida = 1
    else:
        bonus_vida = 0 if fase < 10 else int((fase - 6) // 9)
        i.vida = TIPOS[tipo][0] + bonus_vida

    i.maxima = i.vida
    return i


def _sortear_tipo():
    fase = estado["onda"]
    nomes = [n for n, d in TIPOS.items() if fase >= d[3]]
    pesos = []
    for n in nomes:
        base = TIPOS[n][4]
        if fase < 10 and n in ("CURANDEIRO", "ESCUDEIRO", "BOMBARDEIRO"):
            base = max(1, base // 2)
        elif fase >= 10:
            base += 1 + (fase - 10) // 18
            if fase >= 50 and n in ("SNIPER", "INVOCADOR", "CURANDEIRO", "ESCUDADO", "FANTASMA", "KAMIKAZE"):
                base += 2
        pesos.append(base)
    return random.choices(nomes, pesos)[0]


def _chance_bolha_arma():
    fase = estado["onda"]
    return min(0.075, 0.028 + (fase - 1) * 0.0005)


def _chance_bolha_vida():
    fase = estado["onda"]
    return min(0.026, 0.008 + (fase - 1) * 0.0002)


def _chance_bolha_escudo():
    fase = estado["onda"]
    return min(0.042, 0.014 + (fase - 1) * 0.0003)


def _preparar(modo):
    fase = estado.get("onda", 1)
    estado.update(
        modo=modo,
        inimigos=[],
        fila=0,
        mini_fila=0,
        tiros=[],
        tiros_inimigos=[],
        ricochetes=[],
        granadas=[],
        clusters=[],
        bumerangues=[],
        bolhas=[],
        laser=0.0,
        direcao=1,
        desloc_x=0.0,
        tiro_inimigo=2.0 if fase < 10 else (0.92 if fase < 50 else 0.56),
        mergulho=3.1 if fase < 10 else (1.55 if fase < 50 else 0.95),
        aviso=1.8,
        angulo=0.0,
        x=400.0,
        y=300.0 if modo == "especial" else 540.0,
    )


def _rodada_especial():
    _preparar("especial")
    fase = estado["onda"]
    estado["fila"] = min(42, 14 + fase // 2)
    estado["mini_fila"] = 3 if fase < 25 else (4 if fase < 60 else 6)
    estado["surgir"] = max(0.24, 1.10 - 0.01 * fase)


def _nova_formacao():
    fase = estado["onda"]
    _sincronizar_desbloqueios_por_fase(fase, forcar_disco=False)

    if fase % 10 == 0:
        _preparar("chefe")
        estado["inimigos"] = [_criar("CHEFE", 318, 75, 164, 92)]
        estado["total"] = 1
        return
    if fase % 5 == 0:
        _rodada_especial()
        return

    _preparar("normal")
    linhas = 3 if fase < 2 else (4 if fase < 5 else 5)
    desenho = random.choice(["bloco", "v", "losango", "colunas", "xadrez", "solto"])
    regras = {
        "bloco": lambda f, c: True,
        "v": lambda f, c: abs(c - 4) in (f, f + 1) or f == 0,
        "losango": lambda f, c: abs(c - 4) + abs(f - linhas // 2) <= 4,
        "colunas": lambda f, c: c % 3 != 2,
        "xadrez": lambda f, c: (f + c) % 2 == 0,
        "solto": lambda f, c: random.random() < 0.78,
    }
    inimigos = [
        _criar(_sortear_tipo(), 100 + c * 64, 65 + f * 38)
        for f in range(linhas)
        for c in range(9)
        if regras[desenho](f, c)
    ]

    if fase >= 50:
        qtd_minis = 3 + (fase - 50) // 10
        for idx_m in range(min(6, qtd_minis)):
            mx = 115 + idx_m * 120
            my = 62 + (idx_m % 2) * 34
            inimigos.append(_criar("MINICHEFE", mx, my, 48, 34, mini=True))

    estado["inimigos"] = inimigos
    estado["total"] = len(inimigos)


def _registrar_recorde_seguro(chave_jogo, pontos, nome_jogador):
    params = inspect.signature(registrar_pontuacao).parameters
    if len(params) >= 3:
        registrar_pontuacao(chave_jogo, pontos, nome_jogador)
    else:
        registrar_pontuacao(chave_jogo, pontos)


def _salvar():
    """Registra a partida no ranking central uma única vez."""
    if estado.get("salvo", True):
        return
    estado["salvo"] = True
    if estado.get("pontos", 0) > 0:
        try:
            _registrar_recorde_seguro("space_invaders", int(estado["pontos"]), _nome_jogador_ativo())
        except (OSError, ValueError, TypeError):
            pass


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
    fase_jogo = estado.get("fase")
    if fase_jogo == "jogo" and tecla == pygame.K_p:
        estado["fase"] = "pausa"
        return
    if fase_jogo == "pausa" and tecla == pygame.K_p:
        estado["relogio"] = pygame.time.get_ticks()
        estado["fase"] = "jogo"
        return
    if fase_jogo == "config":
        if tecla in (pygame.K_LEFT, pygame.K_a):
            escolha[0] = (escolha[0] - 1) % len(NAVES)
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            escolha[0] = (escolha[0] + 1) % len(NAVES)
        elif tecla == pygame.K_TAB:
            escolha_sec[0] = (escolha_sec[0] + 1) % len(SECUNDARIAS_C)
        elif tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if _nave_desbloqueada(escolha[0]):
                _nova_partida()
    elif fase_jogo == "powerup" and tecla in (pygame.K_1, pygame.K_2, pygame.K_3):
        _tocar_som("powerup", 0.50)
        if tecla == pygame.K_1:
            estado["dano"] += 1
        elif tecla == pygame.K_2:
            estado["dano_esp"] += 1
        else:
            estado["cadencia"] = max(0.30, estado["cadencia"] * 0.85)
        if estado["onda"] >= MAX_FASE:
            estado["fase"] = "vitoria"
            _tocar_som("vitoria", 0.55)
            _salvar()
        else:
            estado["fase"] = "jogo"
            estado["onda"] += 1
            _nova_formacao()
    elif fase_jogo == "jogo":
        if tecla == pygame.K_r:
            _usar_habilidade_r()
        elif tecla == pygame.K_c:
            _usar_habilidade_c()
    elif fase_jogo in ("fim", "vitoria") and tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
        iniciar()


def _girar(vx, vy):
    c, s = math.cos(estado["angulo"]), math.sin(estado["angulo"])
    return vx * c - vy * s, vx * s + vy * c


def _usar_habilidade_r():
    e = estado
    if e["recarga_habilidade_r"] > 0:
        return
    hab = _habilidade_r_atual()
    if hab == 4:
        if e["bombas"] > 0:
            e["bombas"] -= 1
            e["recarga_habilidade_r"] = TEMPO_RECARGA_HABILIDADE
            _tocar_som("bumerangue", 0.48)
            for ang in (-0.16, 0.0, 0.16):
                vx, vy = _girar(410 * math.sin(ang), -410 * math.cos(ang))
                e["granadas"].append([e["x"], e["y"], vx, vy, 0.72, True])
    elif hab == 2:
        e["recarga_habilidade_r"] = TEMPO_RECARGA_HABILIDADE
        _tocar_som("bumerangue", 0.48)
        vx, vy = _girar(0, -370)
        e["clusters"].append([e["x"], e["y"], vx, vy, 0.65])
    elif hab == 3:
        e["recarga_habilidade_r"] = TEMPO_RECARGA_HABILIDADE
        _tocar_som("bumerangue", 0.46)
        for lado, giro in ((-1, 1.0), (1, -1.0)):
            vx, vy = _girar(lado * 240, -360)
            e["bumerangues"].append([e["x"], e["y"], vx, vy, 2.4, 0.0, giro])
    else:
        e["recarga_habilidade_r"] = TEMPO_RECARGA_HABILIDADE
        if hab == 0:
            e["laser"], e["tick"] = 2.4, 0.0
            _tocar_som("laser", 0.52)
            if e["vidas"] < MAX_VIDAS:
                e["vidas"] += 1
                _tocar_som("item", 0.42)
                _particulas(e["x"], e["y"], VERDE, 20)
        else:
            _tocar_som("ricochete", 0.46)
            for vx in (-390, -195, 0, 195, 390):
                e["ricochetes"].append([e["x"], e["y"], *_girar(vx, -395), 6.8])


def _usar_habilidade_c():
    e = estado
    if e["recarga_habilidade_c"] > 0:
        return
    e["recarga_habilidade_c"] = TEMPO_RECARGA_HABILIDADE
    sec = _habilidade_c_atual()
    if sec == 0:
        e["campo_tempo"] = 10.0
        e["campo_acertos"] = 0
        _tocar_som("campo", 0.45)
        _particulas(e["x"], e["y"], CIANO, 24)
    elif sec == 1:
        e["drones_tempo"] = 6.0
        _tocar_som("drones_hab", 0.45)
        _particulas(e["x"], e["y"], AMARELO, 22)
    else:
        e["buff_tempo"] = DURACAO_BUFF
        if e["vidas"] < MAX_VIDAS:
            e["vidas"] += 1
        _tocar_som("buff", 0.48)
        _particulas(e["x"], e["y"], ROSA, 26)


def _particulas(x, y, cor, quantidade=10):
    particulas = estado["particulas"]
    espaco = MAX_PARTICULAS - len(particulas)
    if espaco <= 0:
        return
    for _ in range(min(quantidade, espaco)):
        particulas.append([
            x,
            y,
            random.uniform(-160, 160),
            random.uniform(-160, 160),
            random.uniform(0.2, 0.65),
            cor,
        ])


def _registrar_explosao(x, y, duracao, raio):
    explosoes = estado["explosoes"]
    if len(explosoes) >= MAX_EXPLOSOES:
        explosoes.pop(0)
    explosoes.append([x, y, duracao, raio])


def _sumonar_inimigos_chefe(chefe, fase):
    # Menos minions por invocação e distribuição realmente aleatória.
    qtd = min(18, 6 + (fase // 10))
    tipos_pool = [t for t in TIPOS if TIPOS[t][3] <= fase and t != "SOLDADO"] or ["SOLDADO"]
    novos = []
    margem_x = 58
    y_min = max(chefe.bottom + 42, 205)
    y_max = min(LINHA_INVASAO - 125, ALTURA - 125)
    largura, altura = 34, 24
    posicoes = []

    for _ in range(qtd):
        tipo_s = random.choice(tipos_pool)
        escolhido = None
        for _tentativa in range(60):
            sx = random.randint(margem_x, LARGURA - margem_x - largura)
            sy = random.randint(y_min, max(y_min, y_max - altura))
            candidato = pygame.Rect(sx, sy, largura, altura)
            # Evita nascerem em fila, sobrepostos ou em cima do próprio chefe.
            if candidato.colliderect(chefe.inflate(36, 30)):
                continue
            if all(math.dist(candidato.center, pos) >= 62 for pos in posicoes):
                escolhido = candidato
                break
        if escolhido is None:
            sx = random.randint(margem_x, LARGURA - margem_x - largura)
            sy = random.randint(y_min, max(y_min, y_max - altura))
            escolhido = pygame.Rect(sx, sy, largura, altura)
        posicoes.append(escolhido.center)
        sub = _criar(tipo_s, escolhido.x, escolhido.y, sub=True)
        # Movimento individual dos minions durante a luta contra o chefe.
        sub.vx = random.choice((-1, 1)) * random.uniform(45.0, 90.0)
        sub.fx, sub.fy = float(sub.centerx), float(sub.centery)
        novos.append(sub)
        _particulas(sub.centerx, sub.centery, TIPOS[tipo_s][2], 7)

    estado["inimigos"].extend(novos)


def _destruir(inimigo):
    e = estado
    if inimigo not in e["inimigos"]:
        return

    if inimigo.tipo == "CHEFE" and getattr(inimigo, "fase_chefe", 1) == 1:
        inimigo.fase_chefe = 2
        fase = e["onda"]
        base_vida = CHEFES[getattr(inimigo, "chefe_idx", 0)][3]
        ciclo = max(0, (fase - 10) // 100)
        inimigo.vida = int(base_vida * 1.25 * (1.0 + 0.35 * ciclo))
        inimigo.maxima = inimigo.vida
        _tocar_som("explosao_grande", 0.58)
        _particulas(*inimigo.center, AMARELO, 65)
        _sumonar_inimigos_chefe(inimigo, fase)
        return

    e["inimigos"].remove(inimigo)
    pts_base = 1200 if inimigo.tipo == "CHEFE" else (220 if inimigo.tipo == "MINICHEFE" else TIPOS[inimigo.tipo][1])
    e["pontos"] += pts_base * e["onda"]


    if _habilidade_r_atual() == 4 and random.random() < min(0.30, 0.12 + e["onda"] * 0.002):
        e["bombas"] = min(4, e["bombas"] + 1)

    if inimigo.tipo == "DIVISOR" and inimigo.w >= 26 and len(e["inimigos"]) < 76:
        for offset in (-18, 18):
            filho = _criar("DIVISOR", inimigo.centerx + offset - 11, inimigo.centery - 9, 22, 18, sub=True)
            filho.vx = offset * 4.2
            e["inimigos"].append(filho)

    if inimigo.tipo == "EXPLOSIVO":
        _registrar_explosao(inimigo.centerx, inimigo.centery, 0.28, 90)
        _tocar_som("explosao_grande", 0.52)
        for vx, vy in ((-185, -125), (185, -125), (-185, 150), (185, 150)):
            e["tiros_inimigos"].append([inimigo.centerx, inimigo.centery, vx, vy])

    chefe = inimigo.tipo in ("CHEFE", "MINICHEFE")
    _tocar_som("explosao_grande" if inimigo.tipo == "CHEFE" else "explosao_inimigo", 0.56 if chefe else 0.34)
    _particulas(
        *inimigo.center,
        AMARELO if chefe else TIPOS[inimigo.tipo][2],
        110 if inimigo.tipo == "CHEFE" else (36 if inimigo.tipo == "MINICHEFE" else 14),
    )

    if inimigo.tipo != "CHEFE":
        rolagem = random.random()
        p_vida = _chance_bolha_vida()
        p_escudo = _chance_bolha_escudo()
        p_arma = _chance_bolha_arma()
        if rolagem < p_vida:
            e["bolhas"].append([*inimigo.center, "VIDA"])
        elif rolagem < p_vida + p_escudo:
            e["bolhas"].append([*inimigo.center, "ESCUDO"])
        elif rolagem < p_vida + p_escudo + p_arma:
            armas_disp = _armas_desbloqueadas()
            e["bolhas"].append([*inimigo.center, random.choice(armas_disp)])


def _perder_vida():
    e = estado
    if e["escudo_tempo"] > 0:
        e["escudo_tempo"] = max(0.0, e["escudo_tempo"] - 1.0)
        e["invulneravel"] = 0.65
        _tocar_som("escudo_bloqueio", 0.48)
        _particulas(e["x"], e["y"], CIANO, 18)
        return
    if e.get("campo_tempo", 0.0) > 0:
        e["campo_acertos"] += 1
    e["vidas"] -= 1
    e["arma"] = "NORMAL"
    e["tempo_arma"] = 0.0
    e["invulneravel"] = 1.45 if e["onda"] >= 10 else 1.85
    _tocar_som("dano_jogador", 0.56)
    _particulas(e["x"], e["y"], AMARELO, 28)


def _dano(inimigo, valor, de_cima=False, de_lado=False):
    if estado.get("buff_tempo", 0.0) > 0:
        valor += 1
    if inimigo.tipo == "FANTASMA" and inimigo.inv_fase == 1:
        _particulas(*inimigo.center, BRANCO, 3)
        return
    if inimigo.tipo == "MINICHEFE":
        sub_m = getattr(inimigo, "subtipo_mini", "INTERCEPTOR")
        if sub_m == "MIRAGEM" and inimigo.inv_fase == 1:
            _particulas(*inimigo.center, LILAS, 4)
            return
        if sub_m == "BASTIÃO" and not inimigo.mergulho and (de_cima or de_lado):
            valor = max(1, valor // 2)
            _particulas(inimigo.centerx, inimigo.centery, CIANO, 4)
    if inimigo.tipo == "ESCUDEIRO" and inimigo.escudo > 0 and de_cima and not inimigo.mergulho:
        inimigo.escudo -= 1
        _tocar_som("escudo_bloqueio", 0.30)
        _particulas(inimigo.centerx, inimigo.top, CIANO, 6)
        return
    if inimigo.tipo == "ESCUDADO" and de_lado and not inimigo.mergulho:
        _tocar_som("escudo_bloqueio", 0.28)
        _particulas(*inimigo.center, AZUL, 5)
        return

    inimigo.vida -= valor
    if inimigo.vida <= 0:
        _destruir(inimigo)
    else:
        _particulas(*inimigo.center, BRANCO, 2)
        if inimigo.tipo == "DESVIADOR" and not inimigo.mergulho:
            salto = random.choice([-32, 32])
            inimigo.x = max(20, min(LARGURA - 20 - inimigo.w, inimigo.x + salto))
            _particulas(inimigo.centerx, inimigo.centery, VERDE, 6)


def _explodir(x, y, raio_base=110, extra_dano=0):
    _registrar_explosao(x, y, 0.35, raio_base)
    _tocar_som("explosao_grande", 0.52)
    for i in estado["inimigos"][:]:
        perto = (max(i.left, min(x, i.right)), max(i.top, min(y, i.bottom)))
        if math.dist((x, y), perto) <= raio_base:
            _dano(i, estado["dano_esp"] + extra_dano, de_cima=False, de_lado=False)


def _ativar_cluster(x, y):
    _explodir(x, y, raio_base=155, extra_dano=2)
    for ang in (-2.4, -1.7, -0.7, 0.0, 0.7, 1.7, 2.4):
        vel = 250
        estado["granadas"].append([
            x, y,
            math.cos(ang) * vel, math.sin(ang) * vel,
            0.34, False,
        ])


def _no_feixe(i):
    vx, vy = _girar(0, -1)
    dx, dy = i.centerx - estado["x"], i.centery - estado["y"]
    return dx * vx + dy * vy > 0 and abs(dx * vy - dy * vx) < 76 + i.w / 2


def _atualizar(dt):
    e = estado
    teclas = pygame.key.get_pressed()
    dx = teclas[pygame.K_d] - teclas[pygame.K_a]
    vel_nave = 415 if e["buff_tempo"] > 0 else 355
    if e["modo"] == "especial":
        e["angulo"] += dx * (4.5 if e["buff_tempo"] > 0 else 3.9) * dt
    else:
        dy = teclas[pygame.K_s] - teclas[pygame.K_w]
        e["x"] = max(24, min(LARGURA - 24, e["x"] + dx * vel_nave * dt))
        e["y"] = max(LINHA_INVASAO - 135, min(ALTURA - 24, e["y"] + dy * (vel_nave - 55) * dt))

    e["recarga"] = max(0.0, e["recarga"] - dt)
    e["recarga_habilidade_r"] = max(0.0, e["recarga_habilidade_r"] - dt)
    e["recarga_habilidade_c"] = max(0.0, e["recarga_habilidade_c"] - dt)
    e["invulneravel"] = max(0.0, e["invulneravel"] - dt)
    e["laser"] = max(0.0, e["laser"] - dt)
    e["escudo_tempo"] = max(0.0, e["escudo_tempo"] - dt)
    e["buff_tempo"] = max(0.0, e["buff_tempo"] - dt)
    campo_antes = e["campo_tempo"]
    e["campo_tempo"] = max(0.0, e["campo_tempo"] - dt)
    if campo_antes > 0 and e["campo_tempo"] <= 0 and e["campo_acertos"] <= 3:
        if e["vidas"] < MAX_VIDAS:
            e["vidas"] += 1
            _particulas(e["x"], e["y"], CIANO, 24)
            _tocar_som("item", 0.48)
    drones_antes = e["drones_tempo"]
    e["drones_tempo"] = max(0.0, e["drones_tempo"] - dt)
    if drones_antes > 0 and e["drones_tempo"] <= 0:
        for lado in (-1, 1):
            e["drones_ataque"].append([e["x"] + lado * 43, e["y"] + 8, lado * 75, -390, 0.0])

    if e["arma"] != "NORMAL":
        e["tempo_arma"] -= dt
        if e["tempo_arma"] <= 0:
            e["arma"] = "NORMAL"
            e["tempo_arma"] = 0.0

    intervalo, lados, aberturas, extra, cor, raio_t, padrao_arma = ARMAS[e["arma"]]
    vel_tiro = 650 if e["arma"] == "NORMAL" else 595
    if teclas[pygame.K_SPACE] and e["recarga"] <= 0:
        cad_buff = 0.75 if e["buff_tempo"] > 0 else 1.0
        e["recarga"] = intervalo * e["cadencia"] * cad_buff
        _tocar_som(f"tiro_{e['arma']}", 0.34)
        for idx_p, (lado, a) in enumerate(zip(lados, aberturas)):
            ox, oy = _girar(lado, -22)
            vx, vy = _girar(vel_tiro * math.sin(a), -vel_tiro * math.cos(a))
            e["tiros"].append([
                e["x"] + ox, e["y"] + oy, vx, vy,
                e["dano"] + extra, cor, raio_t, padrao_arma, idx_p * 1.4, vx,
            ])
        if e["drones_tempo"] > 0:
            _tocar_som("tiro_drone", 0.22)
            for d_x in (-38, 38):
                ox, oy = _girar(d_x, -14)
                vx, vy = _girar(0, -vel_tiro)
                e["tiros"].append([
                    e["x"] + ox, e["y"] + oy, vx, vy,
                    max(1, e["dano"]), AMARELO, 4, "reto", 0.0, vx,
                ])

    fator_inimigo = 0.48 if e["campo_tempo"] > 0 else 1.0
    _mover_inimigos(dt * fator_inimigo)
    tela = pygame.Rect(0, 0, LARGURA, ALTURA)
    tempo_s = pygame.time.get_ticks() * 0.001

    for tiro in e["tiros"][:]:
        if tiro[7] == "onda":
            tiro[2] = tiro[9] + math.cos(tempo_s * 14.0 + tiro[8]) * 185.0
        tiro[0] += tiro[2] * dt
        tiro[1] += tiro[3] * dt

        for im in e["inimigos"]:
            if im.tipo == "IMÃ":
                dx_m = im.centerx - tiro[0]
                dy_m = im.centery - tiro[1]
                dist_m = math.hypot(dx_m, dy_m)
                if 1.0 < dist_m < 145.0:
                    tiro[2] += (dx_m / dist_m) * 260.0 * dt
                    tiro[3] += (dy_m / dist_m) * 130.0 * dt
            elif im.tipo == "MINICHEFE" and getattr(im, "subtipo_mini", "") == "VÓRTICE":
                dx_v = im.centerx - tiro[0]
                dy_v = im.centery - tiro[1]
                dist_v = math.hypot(dx_v, dy_v)
                if 2.0 < dist_v < 155.0:
                    tiro[2] += (dx_v / dist_v) * 220.0 * dt
                    tiro[3] += (dy_v / dist_v) * 140.0 * dt

        r = tiro[6] + (2 if e["buff_tempo"] > 0 else 0)
        area = pygame.Rect(int(tiro[0]) - r, int(tiro[1]) - r, r * 2, r * 2)
        n = -1
        for indice, inimigo in enumerate(e["inimigos"]):
            hitbox = inimigo.inflate(112, 34) if inimigo.tipo == "CHEFE" else inimigo
            if area.colliderect(hitbox):
                n = indice
                break
        if n >= 0:
            alvo = e["inimigos"][n]
            if alvo.tipo == "CHEFE" and e["laser"] <= 0 and not e["ricochetes"]:
                e["acerto_chefe"] += 1
            de_cima = tiro[3] < 0 and area.bottom <= alvo.centery + 4
            de_lado = not de_cima and (area.right <= alvo.left + 6 or area.left >= alvo.right - 6)
            _dano(alvo, tiro[4], de_cima=de_cima, de_lado=de_lado)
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
                alvo.imune = 0.28
                _dano(alvo, e["dano_esp"], de_cima=False, de_lado=False)
        if bola[4] <= 0:
            e["ricochetes"].remove(bola)

    for b in e["granadas"][:]:
        b[0] += b[2] * dt
        b[1] += b[3] * dt
        b[4] -= dt
        eh_super = b[5] if len(b) > 5 else False
        area = pygame.Rect(int(b[0]) - 9, int(b[1]) - 9, 18, 18)
        if area.collidelist(e["inimigos"]) >= 0 or b[4] <= 0:
            e["granadas"].remove(b)
            _explodir(b[0], b[1], raio_base=130 if eh_super else 90, extra_dano=2 if eh_super else 0)

    for cl in e["clusters"][:]:
        cl[0] += cl[2] * dt
        cl[1] += cl[3] * dt
        cl[4] -= dt
        area = pygame.Rect(int(cl[0]) - 10, int(cl[1]) - 10, 20, 20)
        if area.collidelist(e["inimigos"]) >= 0 or cl[4] <= 0:
            e["clusters"].remove(cl)
            _ativar_cluster(cl[0], cl[1])

    for bm in e["bumerangues"][:]:
        bm[4] -= dt
        bm[5] += dt * 4.2
        if bm[4] > 1.2:
            bm[2] += bm[6] * 340 * dt
            bm[3] += 180 * dt
        else:
            dx_b = e["x"] - bm[0]
            dy_b = e["y"] - bm[1]
            dist_b = math.hypot(dx_b, dy_b) or 1
            bm[2] += (dx_b / dist_b) * 780 * dt
            bm[3] += (dy_b / dist_b) * 780 * dt
        bm[0] += bm[2] * dt
        bm[1] += bm[3] * dt
        area = pygame.Rect(int(bm[0]) - 9, int(bm[1]) - 9, 18, 18)
        for n in area.collidelistall(e["inimigos"])[::-1]:
            alvo = e["inimigos"][n]
            if alvo.imune <= 0:
                alvo.imune = 0.24
                _dano(alvo, e["dano_esp"] + 1, de_cima=False, de_lado=False)
        if bm[4] <= 0:
            e["bumerangues"].remove(bm)

    if e["laser"] > 0:
        e["tick"] -= dt
        if e["tick"] <= 0:
            e["tick"] = 0.26
            dano_laser = max(1, e["dano_esp"] - 1)
            for i in [i for i in e["inimigos"] if _no_feixe(i)]:
                _dano(i, dano_laser, de_cima=False, de_lado=False)

    raio_nave = 20 if e["buff_tempo"] > 0 else 16
    nave = pygame.Rect(int(e["x"]) - raio_nave, int(e["y"]) - raio_nave, raio_nave * 2, raio_nave * 2)
    for i in e["inimigos"][:]:
        toca = (i.mergulho or e["modo"] != "normal") and nave.colliderect(i)
        if toca:
            if i.tipo not in ("CHEFE", "MINICHEFE") and (e["invulneravel"] <= 0 or e["modo"] == "especial"):
                e["inimigos"].remove(i)
            if e["invulneravel"] <= 0:
                _perder_vida()

    fator_tiro_inimigo = 0.48 if e["campo_tempo"] > 0 else 1.0
    for tiro in e["tiros_inimigos"][:]:
        tiro[0] += tiro[2] * dt * fator_tiro_inimigo
        tiro[1] += tiro[3] * dt * fator_tiro_inimigo
        if nave.collidepoint(tiro[0], tiro[1]) and e["invulneravel"] <= 0:
            e["tiros_inimigos"].remove(tiro)
            _perder_vida()
        elif tiro[1] > ALTURA or tiro[1] < -20 or tiro[0] < -20 or tiro[0] > LARGURA + 20:
            e["tiros_inimigos"].remove(tiro)

    for drone in e["drones_ataque"][:]:
        drone[0] += drone[2] * dt
        drone[1] += drone[3] * dt
        drone[4] += dt
        area_drone = pygame.Rect(int(drone[0]) - 12, int(drone[1]) - 12, 24, 24)
        atingiu = any(area_drone.colliderect(im) for im in e["inimigos"])
        if atingiu or drone[1] < -20 or drone[4] > 2.4:
            _explodir(drone[0], drone[1], raio_base=105, extra_dano=2)
            e["drones_ataque"].remove(drone)

    for b in e["bolhas"][:]:
        if e["modo"] == "especial":
            d = math.dist(b[:2], (e["x"], e["y"])) or 1
            b[0] += (e["x"] - b[0]) / d * 95 * dt
            b[1] += (e["y"] - b[1]) / d * 95 * dt
        else:
            b[1] += 95 * dt
        for im in e["inimigos"]:
            if im.tipo == "IMÃ":
                dx_b = im.centerx - b[0]
                dy_b = im.centery - b[1]
                dist_b = math.hypot(dx_b, dy_b)
                if 1.0 < dist_b < 130.0:
                    b[0] += (dx_b / dist_b) * 85.0 * dt
                    b[1] += (dy_b / dist_b) * 85.0 * dt
            elif im.tipo == "MINICHEFE" and getattr(im, "subtipo_mini", "") == "VÓRTICE":
                dx_v = im.centerx - b[0]
                dy_v = im.centery - b[1]
                dist_v = math.hypot(dx_v, dy_v)
                if 2.0 < dist_v < 145.0:
                    b[0] += (dx_v / dist_v) * 75.0 * dt
                    b[1] += (dy_v / dist_v) * 75.0 * dt
        if math.dist(b[:2], (e["x"], e["y"])) < 36:
            _tocar_som("item", 0.44)
            if b[2] == "VIDA":
                e["vidas"] = min(MAX_VIDAS, e["vidas"] + 1)
                _particulas(e["x"], e["y"], VERDE, 16)
            elif b[2] == "ESCUDO":
                e["escudo_tempo"] = DURACAO_ESCUDO
                _particulas(e["x"], e["y"], AZUL, 18)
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
        _tocar_som("game_over", 0.52)
        _salvar()
    elif not e["inimigos"] and not e["fila"] and not e["mini_fila"] and not e["bolhas"]:
        if e["modo"] == "chefe":
            if e["onda"] >= MAX_FASE:
                e["fase"] = "vitoria"
                _tocar_som("vitoria", 0.55)
                _salvar()
            else:
                _rodada_especial()
        elif e["modo"] == "especial":
            e["fase"] = "powerup"
        else:
            if e["onda"] >= MAX_FASE:
                e["fase"] = "vitoria"
                _tocar_som("vitoria", 0.55)
                _salvar()
            else:
                e["onda"] += 1
                _nova_formacao()


def _perseguir(i, dt, velocidade):
    dx, dy = estado["x"] - i.fx, estado["y"] - i.fy
    d = math.hypot(dx, dy) or 1
    i.vx += (dx / d * velocidade - i.vx) * min(1, 2.3 * dt)
    i.vy += (dy / d * velocidade - i.vy) * min(1, 2.3 * dt)
    i.fx = max(15, min(LARGURA - 15, i.fx + i.vx * dt))
    i.fy = max(55, min(ALTURA - 15, i.fy + i.vy * dt))
    i.center = (round(i.fx), round(i.fy))


def _disparo_minichefe(mini, vy):
    sub_m = getattr(mini, "subtipo_mini", "INTERCEPTOR")
    cx, by = mini.centerx, mini.bottom
    vy *= 0.78
    if sub_m == "GÁRGULA":
        mini.mergulho = True
        mini.fx, mini.fy = float(mini.centerx), float(mini.centery)
        mini.vx, mini.vy = 0.0, 140.0
        for vx in (-90, 90):
            estado["tiros_inimigos"].append([cx, by, vx, vy * 0.95])
    elif sub_m == "BASTIÃO":
        for vx in (-85, 85):
            estado["tiros_inimigos"].append([cx, by, vx, vy * 0.95])
    elif sub_m == "VÓRTICE":
        for vx in (-95, 95):
            estado["tiros_inimigos"].append([cx, by, vx, vy * 0.9])
    elif sub_m == "PULSAR":
        vel_p = vy * 0.85
        for ang in (-0.85, -0.35, 0.35, 0.85):
            estado["tiros_inimigos"].append([
                cx, mini.centery,
                math.sin(ang) * vel_p,
                math.cos(ang) * vel_p,
            ])
    elif sub_m == "MIRAGEM":
        for ox, vx in ((-12, -85), (12, 85)):
            estado["tiros_inimigos"].append([cx + ox, by, vx, vy * 1.02])
    else:  # INTERCEPTOR
        for vx in (-110, 0, 110):
            estado["tiros_inimigos"].append([cx, by, vx, vy * 0.92])
        mir_m = max(-150, min(150, (estado["x"] - cx) * 0.5))
        estado["tiros_inimigos"].append([cx, by, mir_m, vy * 0.9])


def _disparo_chefe(chefe, fase):
    idx = getattr(chefe, "chefe_idx", 0)
    estilo = CHEFES[idx][5]
    escala = _fator_dificuldade(fase)
    vel = min(390, 185 * min(1.75, escala))
    cx, by = chefe.centerx, chefe.bottom
    fase2 = getattr(chefe, "fase_chefe", 1) == 2
    mult_f2 = 1.12 if fase2 else 1.0
    chefe.ataque_contador += 1
    assinatura = chefe.ataque_contador % 3 == 0
    tiros = estado["tiros_inimigos"]

    # Ataque assinatura: cada chefe tem uma geometria exclusiva e reconhecível.
    if assinatura:
        if idx == 0:  # VANGUARDA: duas lâminas diagonais que se abrem
            for vx in (-190, 190): tiros.append([cx, by, vx, vel * 0.95])
        elif idx == 1:  # GORGONA: exatamente quatro tiros em cruz aberta
            for vx in (-150, -50, 50, 150): tiros.append([cx, by, vx, vel * 1.08])
        elif idx == 2:  # TITÃ: martelo central pesado + laterais lentas
            tiros.append([cx, by, 0, vel * 1.28])
            for vx in (-95, 95): tiros.append([cx, by, vx, vel * 0.78])
        elif idx == 3:  # ESPECTRO: pares em diagonal alternada
            lado = -1 if chefe.ataque_contador % 2 else 1
            for vx in (lado * 125, lado * 205): tiros.append([cx, by, vx, vel * 0.92])
        elif idx == 4:  # COLOSSO: chuva vertical em cinco colunas
            for ox in (-62, -31, 0, 31, 62): tiros.append([cx + ox, by, 0, vel * 1.05])
        elif idx == 5:  # HIDRA: espiral dupla cruzada
            for vx in (-175, -85, 85, 175): tiros.append([cx, by, vx, vel * 0.9])
        elif idx == 6:  # SOBRECARGA: zigue-zague elétrico
            for vx in (-220, -110, 110, 220): tiros.append([cx, by, vx, vel * 1.12])
        elif idx == 7:  # LEVIATÃ: ondas laterais em três alturas
            for ox, vx in ((-48, -115), (0, 0), (48, 115)):
                tiros.append([cx + ox, by, vx, vel * 0.88])
        elif idx == 8:  # ARQUONTE: tiro mirado seguido de dois ecos
            mira = max(-220, min(220, (estado["x"] - cx) * 0.72))
            for dv in (-75, 0, 75): tiros.append([cx, by, mira + dv, vel * 1.02])
        else:  # SOBERANO: leque duplo largo com núcleo veloz
            for vx in (-250, -165, -80, 0, 80, 165, 250): tiros.append([cx, by, vx, vel * (1.22 if vx == 0 else 0.88)])
        return

    if estilo == "leque5":
        for vx in (-185, -92, 0, 92, 185): tiros.append([cx, by, vx, vel * mult_f2])
    elif estilo == "mirado_triplo":
        # GORGONA: quatro projéteis por salva normal.
        mira = max(-190, min(190, (estado["x"] - cx) * 0.62))
        for dv in (-105, -35, 35, 105): tiros.append([cx, by, mira + dv, vel * mult_f2])
    elif estilo == "duplo_leque":
        for ox in (-42, 42):
            for vx in (-125, 0, 125): tiros.append([cx + ox, by, vx, vel * mult_f2])
    elif estilo == "leque7":
        for vx in (-220, -145, -72, 0, 72, 145, 220): tiros.append([cx, by, vx, vel * 0.96 * mult_f2])
    elif estilo == "chuva_alternada":
        chefe.inv_fase = 1 - chefe.inv_fase
        padrao = (-190, -95, 0, 95, 190) if chefe.inv_fase == 0 else (-145, -48, 48, 145)
        for vx in padrao: tiros.append([cx, by, vx, vel * mult_f2])
    elif estilo == "espiral_dupla":
        chefe.inv_fase = (chefe.inv_fase + 1) % 6
        ang = -0.52 + chefe.inv_fase * 0.21
        for sinal in (-1, 1):
            a = ang * sinal
            tiros.append([cx, by, math.sin(a) * vel, math.cos(a) * vel * mult_f2])
    else:
        for vx in (-210, -125, -42, 42, 125, 210): tiros.append([cx, by, vx, vel * 0.95 * mult_f2])
        mira = max(-230, min(230, (estado["x"] - cx) * 0.78))
        tiros.append([cx, by, mira, vel * 1.08 * mult_f2])


def _mover_inimigos(dt):
    e = estado
    fase = e["onda"]
    e["aviso"] = max(0.0, e["aviso"] - dt)

    if e["modo"] == "especial":
        e["surgir"] -= dt
        if e["mini_fila"] > 0 and e["surgir"] <= 0:
            e["mini_fila"] -= 1
            e["surgir"] = 0.75
            a = random.uniform(0, math.tau)
            mc = _criar("MINICHEFE", 0, 0, 48, 34, mini=True)
            mc.center = (400 + round(450 * math.cos(a)), 300 + round(350 * math.sin(a)))
            mc.fx, mc.fy = mc.center
            e["inimigos"].append(mc)
        elif e["fila"] and e["surgir"] <= 0:
            e["fila"] -= 1
            e["surgir"] = max(0.24, 1.10 - 0.01 * fase)
            a = random.uniform(0, math.tau)
            i = _criar(_sortear_tipo(), 0, 0)
            i.center = (400 + round(480 * math.cos(a)), 300 + round(380 * math.sin(a)))
            i.fx, i.fy = i.center
            e["inimigos"].append(i)
        for i in e["inimigos"]:
            d = math.dist((i.fx, i.fy), (400, 300)) or 1
            v = min(195, (45 + 1.6 * fase) * (1.35 if i.tipo == "KAMIKAZE" else (0.58 if i.tipo == "MINICHEFE" else 1.0)))
            i.fx += (400 - i.fx) / d * v * dt
            i.fy += (300 - i.fy) / d * v * dt
            i.center = (round(i.fx), round(i.fy))
            if i.tipo == "MINICHEFE":
                i.timer_mini -= dt
                if i.timer_mini <= 0 and e["aviso"] <= 0:
                    _disparo_minichefe(i, min(350, 190 + fase * 1.1))
                    i.timer_mini = random.uniform(1.8, 2.5)
        return

    if e["modo"] == "chefe":
        agora_s = pygame.time.get_ticks() * 0.001
        chefes_ativos = [inimigo for inimigo in e["inimigos"] if inimigo.tipo == "CHEFE"]
        for c in chefes_ativos:
            idx = getattr(c, "chefe_idx", 0)
            fase2 = getattr(c, "fase_chefe", 1) == 2
            vel_chefe = (65 + 1.2 * fase) if fase < 10 else min(195, 88 + (fase - 10) * 1.1)
            if fase2:
                vel_chefe *= 1.25

            mult_x = 1.0
            amp_y = 0.0
            freq_y = 2.0
            if idx == 0:  # VANGUARDA: patrulha ágil com leve onda vertical
                mult_x = 1.15
                amp_y = 14.0
                freq_y = 2.4
            elif idx == 1:  # GORGONA: deslizamento serpentino
                mult_x = 1.05
                amp_y = 24.0
                freq_y = 3.2
            elif idx == 2:  # TITÃ DE FERRO: avanço pesado e cadenciado
                mult_x = 0.82
                amp_y = 8.0
                freq_y = 1.4
            elif idx == 3:  # ESPECTRO: flutuação etérea
                mult_x = 0.95
                amp_y = 22.0
                freq_y = 2.1
            elif idx == 4:  # COLOSSO: marcha firme
                mult_x = 0.85
                amp_y = 6.0
                freq_y = 1.6
            elif idx == 5:  # HIDRA: balanço alternado das cabeças
                mult_x = 1.08
                amp_y = 18.0
                freq_y = 2.8
            elif idx == 6:  # SOBRECARGA: vibração elétrica
                mult_x = 1.22
                amp_y = 12.0
                freq_y = 5.5
            elif idx == 7:  # LEVIATÃ: nado amplo em ondas longas
                mult_x = 1.02
                amp_y = 26.0
                freq_y = 1.8
            elif idx == 8:  # ARQUONTE: flutuação arcana
                mult_x = 0.96
                amp_y = 20.0
                freq_y = 2.3
            else:  # SOBERANO DO VAZIO: domínio imponente
                mult_x = 1.18
                amp_y = 22.0
                freq_y = 2.6

            c.x += e["direcao"] * round(vel_chefe * mult_x * dt)
            base_y = 75 + int(math.sin(agora_s * freq_y + idx) * amp_y)
            c.y = max(48, min(145, base_y))

            if c.right >= LARGURA - 15 or c.left <= 15:
                e["direcao"] = 1 if c.left <= 15 else -1
            c.timer_tiro -= dt
            if c.timer_tiro <= 0:
                intervalo_c = CHEFES[idx][4]
                if fase >= 10:
                    intervalo_c = max(0.36, intervalo_c - (fase - 10) * 0.0045)
                if fase2:
                    intervalo_c *= 0.82
                c.timer_tiro = intervalo_c
                _disparo_chefe(c, fase)
        # Minions não herdam a direção nem a posição vertical do chefe.
        for m in [inimigo for inimigo in e["inimigos"] if inimigo.tipo != "CHEFE"]:
            m.x += round(m.vx * dt)
            if m.left <= 24 or m.right >= LARGURA - 24:
                m.vx *= -1
                m.x = max(24, min(LARGURA - 24 - m.w, m.x))
            m.fx, m.fy = float(m.centerx), float(m.centery)
            if m.mergulho:
                _perseguir(m, dt, min(190, 105 + fase * 0.9))
        return

    for i in e["inimigos"]:
        if i.mergulho:
            _perseguir(i, dt, min(365, (170 + 4.5 * fase) * (1.25 if fase >= 10 else 1.0)))
        else:
            if i.rajada_restante > 0:
                i.timer_rajada -= dt
                if i.timer_rajada <= 0:
                    i.rajada_restante -= 1
                    i.timer_rajada = 0.15
                    vy_r = min(410, 220 + (fase - 10) * 1.8)
                    e["tiros_inimigos"].append([i.centerx, i.bottom, 0.0, vy_r])

            if i.tipo == "MINICHEFE" and getattr(i, "subtipo_mini", "") == "MIRAGEM" and e["aviso"] <= 0:
                i.timer_acao -= dt
                if i.timer_acao <= 0:
                    i.inv_fase = 1 - i.inv_fase
                    i.timer_acao = 0.95 if i.inv_fase == 1 else 1.9
            elif i.tipo == "TELEPORTE" and e["aviso"] <= 0:
                i.timer_tp -= dt
                if i.timer_tp <= 0:
                    i.timer_tp = random.uniform(1.6, 3.2) if fase >= 10 else random.uniform(2.6, 4.2)
                    _particulas(i.centerx, i.centery, TIPOS["TELEPORTE"][2], 10)
                    nx = max(35, min(LARGURA - 35, i.x + random.choice([-64, -32, 32, 64])))
                    ny = max(65, min(330, i.y + random.choice([-24, 0, 24])))
                    i.topleft = (nx, ny)
                    _particulas(i.centerx, i.centery, TIPOS["TELEPORTE"][2], 12)
            elif i.tipo == "CURANDEIRO" and e["aviso"] <= 0:
                i.timer_acao -= dt
                if i.timer_acao <= 0:
                    i.timer_acao = 2.8 if fase >= 10 else 4.2
                    for aliado in e["inimigos"]:
                        if aliado is not i and aliado.vida < aliado.maxima:
                            if math.dist(i.center, aliado.center) <= 145:
                                aliado.vida = min(aliado.maxima, aliado.vida + 1)
                                _particulas(aliado.centerx, aliado.centery, TIPOS["CURANDEIRO"][2], 5)
            elif i.tipo == "FANTASMA" and e["aviso"] <= 0:
                i.timer_acao -= dt
                if i.timer_acao <= 0:
                    i.inv_fase = 1 - i.inv_fase
                    i.timer_acao = 1.0 if i.inv_fase == 1 else 2.0
            elif i.tipo == "INVOCADOR" and e["aviso"] <= 0:
                i.timer_acao -= dt
                if i.timer_acao <= 0:
                    i.timer_acao = 4.8 if fase >= 25 else 7.0
                    if len(e["inimigos"]) < 68 and i.bottom < LINHA_INVASAO - 90:
                        drone = _criar("SOLDADO", i.x, min(i.bottom + 24, LINHA_INVASAO - 110), 26, 18, sub=True)
                        e["inimigos"].append(drone)
                        _particulas(drone.centerx, drone.centery, TIPOS["INVOCADOR"][2], 8)
            elif i.tipo == "CAMALEÃO" and e["aviso"] <= 0:
                i.timer_acao -= dt
                if i.timer_acao <= 0:
                    i.camaleao_modo = 1 - i.camaleao_modo
                    i.timer_acao = 2.2

    # Mini chefes têm rotina própria: não dependem do sorteio global de tiros.
    for mini in [i for i in e["inimigos"] if i.tipo == "MINICHEFE"]:
        mini.timer_mini -= dt
        if mini.timer_mini <= 0 and e["aviso"] <= 0:
            vy_mini = min(365, 205 + max(0, fase - 10) * 1.15)
            _disparo_minichefe(mini, vy_mini)
            mini.timer_mini = random.uniform(2.1, 2.8) if fase < 50 else random.uniform(1.8, 2.5)
        # Cada subtipo mantém uma ação própria visível.
        subtipo = getattr(mini, "subtipo_mini", "INTERCEPTOR")
        if subtipo == "GÁRGULA" and not mini.mergulho:
            mini.x += round(math.sin(pygame.time.get_ticks() * 0.002 + mini.y) * 42 * dt)
        elif subtipo == "VÓRTICE":
            mini.x += round(math.sin(pygame.time.get_ticks() * 0.003 + mini.y) * 58 * dt)
        elif subtipo == "PULSAR":
            mini.timer_acao -= dt
            if mini.timer_acao <= 0:
                mini.timer_acao = 2.8
                _particulas(mini.centerx, mini.centery, CIANO, 10)

    grupo = [i for i in e["inimigos"] if not i.mergulho]
    if not grupo:
        return

    if fase < 10:
        velocidade = min(145, 22 + 6.5 * fase + (e["total"] - len(grupo)) * 1.0)
        passo_y = min(14, 8 + fase * 0.4)
    elif fase < 50:
        velocidade = min(205, 92 + (fase - 10) * 1.05 + (e["total"] - len(grupo)) * 0.8)
        passo_y = min(14, 8 + (fase - 10) * 0.10)
    else:
        velocidade = min(245, 135 + (fase - 50) * 1.35 + (e["total"] - len(grupo)) * 0.9)
        passo_y = min(17, 12 + (fase - 50) * 0.10)

    e["desloc_x"] += velocidade * dt
    passo = int(e["desloc_x"])
    e["desloc_x"] -= passo
    agora = pygame.time.get_ticks() * 0.006
    for i in grupo:
        extra_zig = 0
        if i.tipo == "ZIGZAGUE":
            extra_zig = int(math.sin(agora + i.fase_zig) * 2)
        elif i.tipo == "CAMALEÃO" and i.camaleao_modo == 1:
            extra_zig = int(math.cos(agora * 1.3 + i.fase_zig) * 2)
        i.x += passo * e["direcao"] + extra_zig
        if i.tipo == "DIVISOR" and i.w < 26 and i.vx:
            i.x += int(i.vx * dt)
            i.vx *= 0.96

    if (max(i.right for i in grupo) >= LARGURA - 15 and e["direcao"] > 0) or (
        min(i.left for i in grupo) <= 15 and e["direcao"] < 0
    ):
        e["direcao"] *= -1
        for i in grupo:
            i.y += passo_y

    if e["aviso"] > 0:
        return

    e["mergulho"] -= dt
    kamikazes = [i for i in grupo if i.tipo == "KAMIKAZE"]
    if kamikazes and e["mergulho"] <= 0:
        k = random.choice(kamikazes)
        k.mergulho = True
        k.fx, k.fy = float(k.centerx), float(k.centery)
        k.vx, k.vy = 0.0, 125.0
        if fase < 10:
            e["mergulho"] = max(1.1, 3.8 - 0.18 * fase)
        elif fase < 50:
            e["mergulho"] = max(0.65, 1.75 - (fase - 10) * 0.02)
        else:
            e["mergulho"] = max(0.45, 1.05 - (fase - 50) * 0.01)

    e["tiro_inimigo"] -= dt
    if e["tiro_inimigo"] <= 0:
        pesos = [3 if i.tipo in ("ATIRADOR", "BOMBARDEIRO", "SNIPER", "SENTINELA") else (1 if i.tipo == "MINICHEFE" else 1) for i in grupo]
        a = random.choices(grupo, pesos)[0]
        if fase < 10:
            vy = min(390, 180 + 13 * fase)
        elif fase < 50:
            vy = min(440, 260 + (fase - 10) * 2.2)
        else:
            vy = min(490, 340 + (fase - 50) * 2.6)

        if a.tipo == "MINICHEFE":
            _disparo_minichefe(a, vy)
            e["tiro_inimigo"] = max(e["tiro_inimigo"], 1.35)
        elif a.tipo == "BOMBARDEIRO":
            for vx in (-135, -45, 45, 135):
                e["tiros_inimigos"].append([a.centerx, a.bottom, vx, vy * 0.86])
        elif a.tipo == "SNIPER":
            dx_n, dy_n = (e["x"] - a.centerx), max(40.0, e["y"] - a.bottom)
            dist_n = math.hypot(dx_n, dy_n) or 1
            vel_s = min(520, vy * 1.28)
            e["tiros_inimigos"].append([a.centerx, a.bottom, dx_n / dist_n * vel_s, dy_n / dist_n * vel_s])
        elif a.tipo == "SENTINELA":
            e["tiros_inimigos"].append([a.centerx, a.bottom, 0.0, vy])
            a.rajada_restante = 2 if fase >= 50 else 1
            a.timer_rajada = 0.15
        elif a.tipo == "CAMALEÃO" and a.camaleao_modo == 0:
            for vx in (-95, 0, 95):
                e["tiros_inimigos"].append([a.centerx, a.bottom, vx, vy * 0.9])
        else:
            vx = 0
            if a.tipo == "ATIRADOR":
                tempo = max(0.24, (e["y"] - a.bottom) / vy)
                vx = max(-195, min(195, (e["x"] - a.centerx) / tempo))
            e["tiros_inimigos"].append([a.centerx, a.bottom, vx, vy])

        if fase < 10:
            e["tiro_inimigo"] = max(0.45, 1.65 - 0.08 * fase)
        elif fase < 50:
            e["tiro_inimigo"] = max(0.20, 0.72 - (fase - 10) * 0.012)
        else:
            e["tiro_inimigo"] = max(0.14, 0.34 - (fase - 50) * 0.004)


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
    imagem = fonte.render(str(texto), True, cor)
    if imagem.get_width() > maximo:
        altura = imagem.get_height() * maximo // imagem.get_width()
        imagem = pygame.transform.smoothscale(imagem, (maximo, altura))
    sup.blit(imagem, imagem.get_rect(**{ancora: pos}))


def _bolha(sup, x, y, tipo_bolha, agora):
    if tipo_bolha == "VIDA":
        cor = VERDE
    elif tipo_bolha == "ESCUDO":
        cor = AZUL
    else:
        cor = ARMAS[tipo_bolha][4]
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

    if tipo_bolha == "VIDA":
        pygame.draw.rect(sup, BRANCO, (ix - 2, iy - 7, 4, 14))
        pygame.draw.rect(sup, BRANCO, (ix - 7, iy - 2, 14, 4))
    elif tipo_bolha == "ESCUDO":
        pygame.draw.circle(sup, CIANO, (ix, iy), 8, 2)
    else:
        _texto(sup, estado["_fonte_pequena"], tipo_bolha, BRANCO, (ix, iy), maximo=44)


def _nave(sup, modelo, x, y, angulo=0.0, silhueta=False, escala=1.0):
    cor = PRETO if silhueta else NAVES[modelo][1]
    escura = PRETO if silhueta else [c // 2 for c in cor]
    clara = (45, 45, 70) if silhueta else [min(255, c + 65) for c in cor]
    borda = (65, 65, 95) if silhueta else BRANCO

    img = pygame.Surface((64, 64), pygame.SRCALPHA)
    formas = [
        [(0, -25), (8, -4), (27, 15), (8, 10), (0, 17), (-8, 10), (-27, 15), (-8, -4)],
        [(0, -26), (6, -6), (26, -16), (16, 4), (22, 18), (0, 10), (-22, 18), (-16, 4), (-26, -16), (-6, -6)],
        [(0, -22), (12, -12), (12, -3), (28, 4), (28, 14), (10, 12), (8, 20), (-8, 20), (-10, 12), (-28, 14), (-28, 4), (-12, -3), (-12, -12)],
        [(0, -27), (9, -9), (29, -4), (13, 7), (19, 22), (0, 12), (-19, 22), (-13, 7), (-29, -4), (-9, -9)],
        [(0, -21), (11, -9), (26, -4), (29, 6), (17, 9), (12, 18), (-12, 18), (-17, 9), (-29, 6), (-26, -4), (-11, -9)],
    ]
    pontos = [(32 + a, 32 + b) for a, b in formas[modelo % len(formas)]]
    chama = 8 + pygame.time.get_ticks() // 60 % 3 * 3

    if not silhueta:
        for lado in (-7, 7):
            pygame.draw.polygon(img, AMARELO, [(28 + lado, 44), (36 + lado, 44), (32 + lado, 44 + chama)])
            pygame.draw.polygon(img, ROSA, [(30 + lado, 44), (34 + lado, 44), (32 + lado, 40 + chama)])

    pygame.draw.polygon(img, cor, pontos)
    pygame.draw.polygon(img, escura, [(32, 14), (39, 39), (32, 46), (25, 39)])
    if not silhueta:
        pygame.draw.line(img, clara, (32, 10), (32, 38), 2)
    pygame.draw.polygon(img, borda, pontos, 2)

    if not silhueta:
        if modelo == 4:
            pygame.draw.arc(img, BRANCO, (10, 22, 22, 12), 0.1, 3.0, 3)
            pygame.draw.arc(img, BRANCO, (32, 22, 22, 12), 0.1, 3.0, 3)
        pygame.draw.ellipse(img, AZUL, (28, 20, 8, 12))
        pygame.draw.ellipse(img, BRANCO, (30, 22, 3, 4))
        for lado in (13, 48):
            pygame.draw.rect(img, ROSA, (lado, 36, 4, 8))
            pygame.draw.rect(img, AMARELO, (lado + 1, 34, 2, 3))

    if escala != 1.0:
        novo_tam = int(64 * escala)
        img = pygame.transform.smoothscale(img, (novo_tam, novo_tam))
    img = pygame.transform.rotate(img, -math.degrees(angulo))
    sup.blit(img, img.get_rect(center=(int(x), int(y))))


def _desenhar_minichefe(sup, i):
    cx, cy = i.centerx, i.centery
    agora_ms = pygame.time.get_ticks()
    pulso = 0.85 + 0.15 * math.sin(agora_ms * 0.01)
    subtipo = getattr(i, "subtipo_mini", "INTERCEPTOR")
    cor_barra = ROSA

    if subtipo == "GÁRGULA":
        cor_barra = ROXO
        for lado in (-1, 1):
            pygame.draw.polygon(
                sup,
                (115, 35, 175),
                [
                    (cx + lado * 12, i.top + 6),
                    (cx + lado * 32, i.top - 7),
                    (cx + lado * 22, i.bottom - 2),
                ],
            )
            pygame.draw.polygon(
                sup,
                LILAS,
                [
                    (cx + lado * 12, i.top + 6),
                    (cx + lado * 32, i.top - 7),
                    (cx + lado * 22, i.bottom - 2),
                ],
                2,
            )
        corpo = [(cx, i.top + 1), (i.right - 3, cy), (cx + 12, i.bottom - 1), (cx - 12, i.bottom - 1), (i.left + 3, cy)]
        pygame.draw.polygon(sup, (55, 18, 85), corpo)
        pygame.draw.polygon(sup, ROXO, corpo, 3)
        pygame.draw.circle(sup, ROSA, (cx, cy), max(4, int(6 * pulso)))
        pygame.draw.circle(sup, BRANCO, (cx, cy - 1), 2)

    elif subtipo == "BASTIÃO":
        cor_barra = CIANO
        pygame.draw.rect(sup, (22, 55, 85), i.inflate(6, 2), border_radius=6)
        pygame.draw.rect(sup, CIANO, i.inflate(6, 2), 3, border_radius=6)
        pygame.draw.rect(sup, (45, 110, 155), i.inflate(-8, -8), border_radius=4)
        for ox in (-12, 0, 12):
            pygame.draw.rect(sup, AZUL, (cx + ox - 3, i.bottom - 2, 6, 6))
        pygame.draw.rect(sup, AMARELO, (cx - 8, cy - 4, 16, 8), border_radius=2)
        pygame.draw.rect(sup, BRANCO, (cx - 4, cy - 2, 8, 4))

    elif subtipo == "VÓRTICE":
        cor_barra = VERDE
        pygame.draw.circle(sup, (25, 70, 55), (cx, cy), 19)
        pygame.draw.circle(sup, VERDE, (cx, cy), 19, 3)
        ang = agora_ms * 0.006
        for k in range(4):
            a = ang + k * (math.tau / 4)
            px = cx + int(math.cos(a) * 12)
            py = cy + int(math.sin(a) * 10)
            pygame.draw.circle(sup, CIANO, (px, py), 4)
        pygame.draw.circle(sup, AMARELO, (cx, cy), max(4, int(6 * pulso)))

    elif subtipo == "PULSAR":
        cor_barra = AMARELO
        pygame.draw.circle(sup, (95, 25, 55), (cx, cy), 18)
        pygame.draw.circle(sup, ROSA, (cx, cy), 18, 3)
        pygame.draw.circle(sup, AMARELO, (cx, cy), max(5, int(10 * pulso)), 2)
        for dx_p, dy_p in ((-14, 0), (14, 0), (0, -12), (0, 12)):
            pygame.draw.rect(sup, AMARELO, (cx + dx_p - 2, cy + dy_p - 2, 4, 4))
        pygame.draw.circle(sup, BRANCO, (cx, cy), 4)

    elif subtipo == "MIRAGEM":
        cor_barra = LILAS
        alfa_m = 80 if getattr(i, "inv_fase", 0) == 1 else 235
        camada_m = pygame.Surface((i.w + 20, i.h + 16), pygame.SRCALPHA)
        mcx, mcy = (i.w + 20) // 2, (i.h + 16) // 2
        losango = [(mcx, 2), (i.w + 18, mcy), (mcx, i.h + 14), (2, mcy)]
        pygame.draw.polygon(camada_m, (95, 65, 195, alfa_m), losango)
        pygame.draw.polygon(camada_m, (*CIANO, alfa_m), losango, 3)
        pygame.draw.circle(camada_m, (*BRANCO, alfa_m), (mcx, mcy), 6)
        sup.blit(camada_m, (cx - mcx, cy - mcy))

    else:  # INTERCEPTOR
        cor_barra = LARANJA
        for lado in (-1, 1):
            pygame.draw.polygon(
                sup,
                (155, 45, 75),
                [
                    (cx + lado * 16, i.top + 8),
                    (cx + lado * 31, i.top - 4),
                    (cx + lado * 24, i.bottom - 5),
                ],
            )
            pygame.draw.polygon(
                sup,
                AMARELO,
                [
                    (cx + lado * 16, i.top + 8),
                    (cx + lado * 31, i.top - 4),
                    (cx + lado * 24, i.bottom - 5),
                ],
                2,
            )
        casco = [
            (cx - 16, i.top + 2),
            (cx + 16, i.top + 2),
            (i.right - 2, cy),
            (cx + 14, i.bottom - 2),
            (cx - 14, i.bottom - 2),
            (i.left + 2, cy),
        ]
        pygame.draw.polygon(sup, (65, 20, 55), casco)
        pygame.draw.polygon(sup, LARANJA, casco, 3)
        pygame.draw.rect(sup, ROXO, (cx - 12, i.top + 6, 24, 9), border_radius=3)
        for ox in (-9, 9):
            pygame.draw.rect(sup, CINZA, (cx + ox - 2, i.bottom - 3, 4, 7))
            pygame.draw.rect(sup, AMARELO, (cx + ox - 1, i.bottom + 1, 2, 3))
        raio_nucleo = max(4, int(7 * pulso))
        pygame.draw.circle(sup, ROSA, (cx, cy + 3), raio_nucleo + 2)
        pygame.draw.circle(sup, AMARELO, (cx, cy + 3), raio_nucleo)
        pygame.draw.circle(sup, BRANCO, (cx, cy + 2), max(2, raio_nucleo // 2))

    larg_barra = i.w
    bx = i.x
    by = i.y - 8
    pygame.draw.rect(sup, (25, 28, 52), (bx, by, larg_barra, 5), border_radius=2)
    frac = max(0.0, min(1.0, i.vida / max(1, i.maxima)))
    if frac > 0:
        pygame.draw.rect(sup, cor_barra, (bx, by, int(larg_barra * frac), 5), border_radius=2)
    pygame.draw.rect(sup, BRANCO, (bx, by, larg_barra, 5), 1, border_radius=2)


def _inimigo(sup, i):
    t = pygame.time.get_ticks() // 250 % 2
    if i.tipo == "CHEFE":
        _desenhar_chefe(sup, i, t)
        return

    if i.tipo == "MINICHEFE":
        _desenhar_minichefe(sup, i)
        return

    if i.tipo == "CAMALEÃO":
        cor = LARANJA if i.camaleao_modo == 0 else CIANO
    else:
        cor = TIPOS[i.tipo][2]
    escura = [c // 2 for c in cor]
    x, y, cx = i.x, i.y, i.centerx

    if i.tipo == "FANTASMA":
        corpo = pygame.Surface((i.w + 8, i.h + 8), pygame.SRCALPHA)
        alfa = 75 if i.inv_fase == 1 else 235
        pygame.draw.ellipse(corpo, (*cor, alfa), (4, 4, i.w, i.h))
        pygame.draw.ellipse(corpo, (*BRANCO, alfa), (4, 4, i.w, i.h), 2)
        sup.blit(corpo, (x - 4, y - 4))
        return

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
    elif i.tipo == "ESCUDADO":
        pygame.draw.rect(sup, escura, i, border_radius=4)
        pygame.draw.rect(sup, cor, i.inflate(-8, -6), border_radius=3)
        if not i.mergulho:
            pygame.draw.line(sup, BRANCO, (i.left - 2, y + 2), (i.left - 2, i.bottom - 2), 3)
            pygame.draw.line(sup, BRANCO, (i.right + 2, y + 2), (i.right + 2, i.bottom - 2), 3)
    elif i.tipo == "TELEPORTE":
        pygame.draw.polygon(sup, cor, [(cx, y), (i.right, i.centery), (cx, i.bottom), (i.left, i.centery)])
        pygame.draw.circle(sup, BRANCO, (cx, i.centery), 4)
    elif i.tipo == "BOMBARDEIRO":
        pygame.draw.rect(sup, escura, i, border_radius=6)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=4)
        pygame.draw.rect(sup, AMARELO, (cx - 6, i.bottom - 4, 12, 5))
    elif i.tipo == "CURANDEIRO":
        pygame.draw.rect(sup, escura, i, border_radius=6)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=4)
        pygame.draw.rect(sup, BRANCO, (cx - 2, y + 5, 4, 12))
        pygame.draw.rect(sup, BRANCO, (cx - 6, y + 9, 12, 4))
    elif i.tipo == "ZIGZAGUE":
        pygame.draw.polygon(sup, cor, [(cx, y), (i.right, i.bottom), (cx, i.centery), (i.left, i.bottom)])
        pygame.draw.polygon(sup, BRANCO, [(cx, y), (i.right, i.bottom), (cx, i.centery), (i.left, i.bottom)], 2)
    elif i.tipo == "SNIPER":
        pygame.draw.rect(sup, escura, i, border_radius=3)
        pygame.draw.rect(sup, cor, i.inflate(-8, -8), border_radius=2)
        pygame.draw.rect(sup, AMARELO, (cx - 1, i.bottom - 2, 2, 8))
    elif i.tipo == "DIVISOR":
        pygame.draw.rect(sup, escura, i, border_radius=4)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=3)
        pygame.draw.line(sup, BRANCO, (cx, y + 3), (cx, i.bottom - 3), 2)
    elif i.tipo == "IMÃ":
        pygame.draw.rect(sup, escura, i, border_radius=5)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=3)
        pygame.draw.circle(sup, BRANCO, (cx, i.centery), 5, 2)
    elif i.tipo == "SENTINELA":
        pygame.draw.polygon(sup, cor, [(cx, y), (i.right, i.centery), (cx, i.bottom), (i.left, i.centery)])
        pygame.draw.rect(sup, AMARELO, (cx - 3, i.bottom - 3, 6, 6))
    elif i.tipo == "DESVIADOR":
        pygame.draw.rect(sup, escura, i, border_radius=4)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=3)
        pygame.draw.line(sup, BRANCO, (x + 6, y + 6), (x + i.w - 6, y + i.h - 6), 2)
    elif i.tipo == "INVOCADOR":
        pygame.draw.rect(sup, escura, i, border_radius=6)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=4)
        pygame.draw.circle(sup, AMARELO, (cx, y + 6), 4)
    elif i.tipo == "CAMALEÃO":
        pygame.draw.ellipse(sup, escura, i)
        pygame.draw.ellipse(sup, cor, (x + 3, y + 2, i.w - 6, i.h - 4))
        pygame.draw.ellipse(sup, BRANCO, i, 2)
    elif i.tipo == "EXPLOSIVO":
        pygame.draw.rect(sup, escura, i, border_radius=5)
        pygame.draw.rect(sup, cor, i.inflate(-6, -6), border_radius=4)
        pygame.draw.circle(sup, AMARELO, (cx, i.centery), 5)
    else:
        pygame.draw.ellipse(sup, escura, i)
        pygame.draw.ellipse(sup, cor, (x + 4, y + 2, 26, 15))
        pygame.draw.ellipse(sup, BRANCO, i, 1)

    for olho in (cx - 8, cx + 3):
        pygame.draw.rect(sup, BRANCO, (olho, y + 7, 5, 5))
        pygame.draw.rect(sup, FUNDO, (olho + 1 + t, y + 9, 3, 3))

    for n in range(min(i.vida, 8) if i.maxima > 1 else 0):
        pygame.draw.rect(sup, VERDE, (x + n * 5, y - 8, 4, 3))


def _desenhar_chefe(sup, i, t):
    idx = getattr(i, "chefe_idx", 0)
    fase2 = getattr(i, "fase_chefe", 1) == 2
    nome_c, cor_c, cor_sec, _, _, _ = CHEFES[idx]
    cor_ativa = AMARELO if fase2 else cor_c
    cor_sec_ativa = ROSA if fase2 else cor_sec
    escura = [c // 2 for c in cor_ativa]
    cx, cy = i.centerx, i.centery

    if idx == 0:  # VANGUARDA: cruzador pontiagudo com asas em seta
        asas = [
            (cx, i.top - 8),
            (i.right + 16, cy - 6),
            (i.right - 10, i.bottom),
            (cx, cy + 12),
            (i.left + 10, i.bottom),
            (i.left - 16, cy - 6),
        ]
        pygame.draw.polygon(sup, escura, asas)
        pygame.draw.polygon(sup, cor_ativa, asas, 4)
        pygame.draw.polygon(sup, cor_sec_ativa, [(cx, i.top + 8), (cx + 28, cy + 4), (cx, i.bottom - 8), (cx - 28, cy + 4)])
        pygame.draw.circle(sup, BRANCO, (cx, cy), 9)
        pygame.draw.circle(sup, AMARELO if t else ROSA, (cx, cy), 4)

    elif idx == 1:  # GORGONA: chassi orgânico/serpentino com tentáculos laterais
        pygame.draw.ellipse(sup, escura, i)
        pygame.draw.ellipse(sup, cor_ativa, i, 4)
        for lado in (-1, 1):
            for k in range(3):
                ox = lado * (i.w // 2 + 6 + k * 8)
                oy = cy - 12 + k * 12 + (4 if (k + t) % 2 else -4)
                pygame.draw.circle(sup, cor_sec_ativa, (ox, oy), 7 - k)
                pygame.draw.circle(sup, BRANCO, (ox, oy), 7 - k, 1)
        pygame.draw.ellipse(sup, cor_sec_ativa, (cx - 32, i.top - 10, 64, 32))
        pygame.draw.circle(sup, AMARELO, (cx - 12, cy), 6)
        pygame.draw.circle(sup, AMARELO, (cx + 12, cy), 6)

    elif idx == 2:  # TITA DE FERRO: fortaleza retangular com placas e canhões
        corpo = i.inflate(10, -4)
        pygame.draw.rect(sup, (45, 35, 30), corpo, border_radius=6)
        pygame.draw.rect(sup, cor_ativa, corpo, 4, border_radius=6)
        pygame.draw.rect(sup, cor_sec_ativa, (corpo.x + 14, corpo.y + 10, corpo.w - 28, 18), border_radius=3)
        for ox in (-54, -22, 22, 54):
            pygame.draw.rect(sup, CINZA, (cx + ox - 5, corpo.bottom - 4, 10, 14))
            pygame.draw.rect(sup, AMARELO if t else LARANJA, (cx + ox - 3, corpo.bottom + 6, 6, 4))
        pygame.draw.rect(sup, BRANCO, (cx - 14, cy + 6, 28, 12), 2)

    elif idx == 3:  # ESPECTRO: manto fantasmagórico flutuante com núcleo etéreo
        alfa = 135 if t else 225
        camada = pygame.Surface((i.w + 36, i.h + 24), pygame.SRCALPHA)
        mcx, mcy = (i.w + 36) // 2, (i.h + 24) // 2
        manto = [
            (mcx, 4),
            (mcx + 76, mcy - 8),
            (mcx + 62, mcy + 36),
            (mcx + 30, mcy + 24),
            (mcx, mcy + 40),
            (mcx - 30, mcy + 24),
            (mcx - 62, mcy + 36),
            (mcx - 76, mcy - 8),
        ]
        pygame.draw.polygon(camada, (*cor_ativa, alfa), manto)
        pygame.draw.polygon(camada, (*BRANCO, alfa), manto, 3)
        pygame.draw.circle(camada, (*cor_sec_ativa, 240), (mcx, mcy), 14)
        pygame.draw.circle(camada, (*BRANCO, 255), (mcx, mcy), 6)
        sup.blit(camada, (cx - mcx, cy - mcy))

    elif idx == 4:  # COLOSSO: couraça dupla em degraus e reatores
        pygame.draw.rect(sup, escura, (i.x + 12, i.y - 10, i.w - 24, i.h + 14), border_radius=8)
        pygame.draw.rect(sup, cor_ativa, i, border_radius=8)
        pygame.draw.rect(sup, cor_sec_ativa, i, 4, border_radius=8)
        pygame.draw.rect(sup, cor_sec_ativa, (i.x + 18, cy - 8, i.w - 36, 16), border_radius=4)
        for lado in (-1, 1):
            pygame.draw.circle(sup, CIANO if t else AZUL, (cx + lado * 56, cy), 12)
            pygame.draw.circle(sup, BRANCO, (cx + lado * 56, cy), 12, 2)

    elif idx == 5:  # HIDRA: corpo central com três cabeças
        pygame.draw.ellipse(sup, escura, (cx - 46, cy - 8, 92, 46))
        pygame.draw.ellipse(sup, cor_ativa, (cx - 46, cy - 8, 92, 46), 3)
        for ox, oy, raio_cab in ((-56, i.top + 6, 16), (0, i.top - 8, 20), (56, i.top + 6, 16)):
            pygame.draw.line(sup, cor_sec_ativa, (cx, cy + 8), (cx + ox, oy + raio_cab), 6)
            pygame.draw.circle(sup, cor_ativa, (cx + ox, oy + raio_cab), raio_cab)
            pygame.draw.circle(sup, BRANCO, (cx + ox, oy + raio_cab), raio_cab, 2)
            pygame.draw.circle(sup, AMARELO, (cx + ox + (2 if t else -2), oy + raio_cab), 5)

    elif idx == 6:  # SOBRECARGA: bobina elétrica com arcos de energia
        pygame.draw.rect(sup, escura, i.inflate(-16, -6), border_radius=10)
        pygame.draw.rect(sup, cor_ativa, i.inflate(-16, -6), 4, border_radius=10)
        for r_anel, cor_anel in ((26, cor_sec_ativa), (38, AMARELO if t else ROSA)):
            pygame.draw.ellipse(sup, cor_anel, (cx - r_anel, cy - 18, r_anel * 2, 36), 3)
        pygame.draw.circle(sup, BRANCO, (cx, cy), 10)
        pygame.draw.circle(sup, ROSA, (cx, cy), 5)

    elif idx == 7:  # LEVIATA: casco longo abissal com barbatanas
        casco = [
            (cx, i.top - 10),
            (i.right + 18, cy - 10),
            (i.right + 6, i.bottom + 4),
            (cx + 26, i.bottom - 6),
            (cx, i.bottom + 10),
            (cx - 26, i.bottom - 6),
            (i.left - 6, i.bottom + 4),
            (i.left - 18, cy - 10),
        ]
        pygame.draw.polygon(sup, (15, 45, 70), casco)
        pygame.draw.polygon(sup, cor_ativa, casco, 4)
        pygame.draw.ellipse(sup, cor_sec_ativa, (cx - 38, cy - 14, 76, 28), 3)
        pygame.draw.circle(sup, CIANO, (cx, cy), 10)
        pygame.draw.circle(sup, BRANCO, (cx, cy), 4)

    elif idx == 8:  # ARQUONTE: coroa arcana com cristais flutuantes
        coroa = [
            (i.left + 8, i.bottom),
            (i.left - 6, i.top - 6),
            (cx - 36, cy - 6),
            (cx, i.top - 18),
            (cx + 36, cy - 6),
            (i.right + 6, i.top - 6),
            (i.right - 8, i.bottom),
        ]
        pygame.draw.polygon(sup, escura, coroa)
        pygame.draw.polygon(sup, cor_ativa, coroa, 4)
        for dx_c, dy_c in ((-62, -16), (62, -16), (0, -28)):
            osc = -3 if t else 3
            cristal = [
                (cx + dx_c, cy + dy_c - 8 + osc),
                (cx + dx_c + 8, cy + dy_c + osc),
                (cx + dx_c, cy + dy_c + 8 + osc),
                (cx + dx_c - 8, cy + dy_c + osc),
            ]
            pygame.draw.polygon(sup, cor_sec_ativa, cristal)
            pygame.draw.polygon(sup, BRANCO, cristal, 1)
        pygame.draw.circle(sup, AMARELO, (cx, cy + 4), 10)

    else:  # SOBERANO DO VAZIO: núcleo estelar com anéis duplos e garras
        for raio_o, cor_o in ((52, cor_sec_ativa), (38, cor_ativa), (22, AMARELO if t else ROSA)):
            pygame.draw.circle(sup, cor_o, (cx, cy), raio_o, 3)
        for lado in (-1, 1):
            garra = [
                (cx + lado * 42, cy - 14),
                (cx + lado * 86, i.top - 8),
                (cx + lado * 74, cy + 8),
                (cx + lado * 48, cy + 14),
            ]
            pygame.draw.polygon(sup, (55, 15, 45), garra)
            pygame.draw.polygon(sup, AMARELO, garra, 2)
        pygame.draw.circle(sup, (20, 8, 35), (cx, cy), 15)
        pygame.draw.circle(sup, BRANCO, (cx, cy), 7)

    # Barra de vida e nome no topo (mantidos para qualquer chefe)
    pygame.draw.rect(sup, CINZA, (200, 62, 400, 8))
    pygame.draw.rect(sup, cor_ativa, (200, 62, 400 * max(0, i.vida) // max(1, i.maxima), 8))
    rotulo_chefe = f"{nome_c} [FASE 2]" if fase2 else nome_c
    _texto(sup, estado["_fonte_pequena"], rotulo_chefe, BRANCO, (400, 52), maximo=420)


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
    nome_nave, cor_nave, hab_r_idx, req_fase = NAVES[escolha[0]]
    desbloqueada = _nave_desbloqueada(escolha[0])
    nome_hab_r = HABILIDADES_R[hab_r_idx]
    nome_hab_c = SECUNDARIAS_C[escolha_sec[0]]
    jogador = _nome_jogador_ativo()

    _texto(sup, ft, "SPACE INVADERS", VERDE, (400, 50))
    _texto(sup, fs, f"PERFIL: {jogador}", AZUL, (400, 92), maximo=560)

    pygame.draw.rect(sup, cor_nave if desbloqueada else CINZA, (110, 118, 580, 86), 3, border_radius=8)
    _texto(sup, fs, "ESCOLHA SUA NAVE", cor_nave if desbloqueada else CINZA, (400, 140))
    rotulo_nave = f"<  {nome_nave}  >" if desbloqueada else f"<  BLOQUEADA (FASE {req_fase})  >"
    _texto(sup, fp, rotulo_nave, BRANCO if desbloqueada else ROSA, (400, 178), maximo=550)

    _nave(sup, escolha[0], 400, 282, silhueta=not desbloqueada, escala=1.15)
    _texto(sup, fs, f"[R] PRINCIPAL: {nome_hab_r}", AMARELO, (400, 348), maximo=620)
    _texto(sup, fs, f"[C] SECUNDARIA (TAB): {nome_hab_c}", CIANO, (400, 378), maximo=620)
    _texto(sup, fs, f"FASE MAXIMA: {MAX_FASE}  |  BOLHAS SOBEM A CADA 5 FASES", CINZA, (400, 422))

    _texto(sup, fs, "A/D OU SETAS: NAVE   TAB: SECUNDARIA   ENTER: JOGAR", AZUL, (400, 492))
    _texto(sup, fs, "WASD: MOVER   ESPACO: ATIRAR   R / C: PODERES   P: PAUSA", CINZA, (400, 526))
    try:
        recorde = carregar_recorde("space_invaders")
    except (OSError, ValueError):
        recorde = None
    if isinstance(recorde, int):
        _texto(sup, fs, f"RECORDE: {recorde}", ROSA, (400, 566))


def _desenhar_jogo(sup, fs, agora):
    e = estado
    e["_fonte_pequena"] = fs
    if e["modo"] == "normal":
        _desenhar_linha_invasao(sup)

    if e["campo_tempo"] > 0:
        pygame.draw.rect(sup, (30, 120, 180), (0, 0, LARGURA, ALTURA), 5)

    if e["laser"] > 0:
        vx, vy = _girar(0, -1)
        fim = (e["x"] + vx * 900, e["y"] + vy * 900)
        for largura, cor in ((124, (70, 20, 120)), (78, ROXO), (30, BRANCO)):
            pygame.draw.line(sup, cor, (e["x"], e["y"]), fim, largura)

    for i in e["inimigos"]:
        _inimigo(sup, i)
    for t in e["tiros"]:
        pygame.draw.circle(sup, t[5], (int(t[0]), int(t[1])), t[6] + min(3, t[4] - 1))
    for x, y, tipo_bolha in e["bolhas"]:
        _bolha(sup, x, y, tipo_bolha, agora)
    for t in e["tiros_inimigos"]:
        pygame.draw.circle(sup, ROSA, (int(t[0]), int(t[1])), 5)
        pygame.draw.circle(sup, BRANCO, (int(t[0]), int(t[1])), 2)
    for b in e["ricochetes"]:
        pygame.draw.circle(sup, VERDE, (int(b[0]), int(b[1])), 7)
    for g in e["granadas"]:
        pygame.draw.circle(sup, AMARELO, (int(g[0]), int(g[1])), 9)
    for cl in e["clusters"]:
        pygame.draw.circle(sup, LARANJA, (int(cl[0]), int(cl[1])), 10)
        pygame.draw.circle(sup, AMARELO, (int(cl[0]), int(cl[1])), 5)
    for bm in e["bumerangues"]:
        pygame.draw.circle(sup, CIANO, (int(bm[0]), int(bm[1])), 9)
        pygame.draw.circle(sup, BRANCO, (int(bm[0]), int(bm[1])), 4)
    for item in e["explosoes"]:
        x, y, tempo = item[0], item[1], item[2]
        raio_max = item[3] if len(item) > 3 else 95
        raio = int(raio_max * (1 - tempo / 0.35)) + 6
        pygame.draw.circle(sup, AMARELO, (int(x), int(y)), raio, 4)
    for p in e["particulas"]:
        pygame.draw.rect(sup, p[5], (p[0], p[1], 4, 4))

    for drone in e.get("drones_ataque", []):
        _nave(sup, escolha[0], drone[0], drone[1], -0.25, escala=0.52)
        pygame.draw.circle(sup, AMARELO, (int(drone[0]), int(drone[1])), 17, 2)

    if e["drones_tempo"] > 0:
        pulso = math.sin(agora * 0.012) * 5
        for lado in (-1, 1):
            dx = lado * (43 + pulso)
            _nave(sup, escolha[0], e["x"] + dx, e["y"] + 8, e["angulo"], escala=0.58)

    if e["invulneravel"] <= 0 or int(e["invulneravel"] * 10) % 2:
        escala_n = 1.25 if e["buff_tempo"] > 0 else 1.0
        _nave(sup, escolha[0], e["x"], e["y"], e["angulo"], escala=escala_n)

    if e["escudo_tempo"] > 0:
        piscar_escudo = e["escudo_tempo"] > 1.2 or int(agora * 0.02) % 2 == 0
        if piscar_escudo:
            pygame.draw.circle(sup, AZUL, (int(e["x"]), int(e["y"])), 34, 3)
            pygame.draw.circle(sup, CIANO, (int(e["x"]), int(e["y"])), 37, 1)

    _texto(sup, fs, f"PONTOS {e['pontos']}", BRANCO, (15, 15), "topleft", 260)
    _texto(sup, fs, f"FASE {e['onda']}/{MAX_FASE}", AZUL, (400, 15), "midtop", 210)
    _texto(sup, fs, f"VIDAS {e['vidas']}/{MAX_VIDAS}", ROSA, (785, 15), "topright", 220)

    texto_arma = f"ARMA: {e['arma']}"
    if e["arma"] != "NORMAL":
        texto_arma += f" {max(0.0, e['tempo_arma']):.1f}S"
    if e["escudo_tempo"] > 0:
        texto_arma += f" | ESC {e['escudo_tempo']:.1f}S"
    _texto(sup, fs, texto_arma, ARMAS[e["arma"]][4], (785, 40), "topright", 340)

    rec_r = e["recarga_habilidade_r"]
    if _habilidade_r_atual() == 4:
        texto_r = f"[R] BOMBAS {e['bombas']}"
        if rec_r > 0:
            texto_r += f" | {rec_r:.1f}S"
        cor_r = AMARELO if rec_r <= 0 else ROXO
    else:
        texto_r = "R PRONTO" if rec_r <= 0 else f"R {rec_r:.1f}S"
        cor_r = VERDE if rec_r <= 0 else ROXO
    _texto(sup, fs, texto_r, cor_r, (15, 45), "topleft", 300)

    rec_c = e["recarga_habilidade_c"]
    texto_c = "C PRONTO" if rec_c <= 0 else f"C {rec_c:.1f}S"
    cor_c = CIANO if rec_c <= 0 else (100, 150, 190)
    _texto(sup, fs, texto_c, cor_c, (15, 62), "topleft", 200)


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
    if estado["fase"] == "pausa":
        dt = 0.0
    else:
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
            if modo == "chefe":
                idx_c = min(len(CHEFES) - 1, (fase // 10) - 1)
                aviso = f"CHEFÃO: {CHEFES[idx_c][0]}!"
            elif modo == "especial":
                aviso = "CERCO + MINICHEFE: A E D GIRAM"
            else:
                aviso = "SETOR CRITICO!" if fase >= 10 else "PREPARE-SE"
            _texto(sup, fonte_pequena, aviso, ROSA, (400, 360))
        if estado["fase"] == "pausa":
            pygame.draw.rect(sup, FUNDO, (150, 210, 500, 160), border_radius=8)
            pygame.draw.rect(sup, AMARELO, (150, 210, 500, 160), 4, border_radius=8)
            _texto(sup, fonte_titulo, "PAUSADO", AMARELO, (400, 260), maximo=440)
            _texto(sup, fonte_pequena, "P: CONTINUAR   ESC: MENU", BRANCO, (400, 325), maximo=440)
        if estado["fase"] == "powerup":
            _desenhar_powerup(sup, fonte_pixel, fonte_pequena)
        if estado["fase"] == "fim":
            pygame.draw.rect(sup, FUNDO, (120, 190, 560, 200))
            pygame.draw.rect(sup, ROSA, (120, 190, 560, 200), 4)
            _texto(sup, fonte_titulo, "GAME OVER", ROSA, (400, 240), maximo=520)
            _texto(sup, fonte_pixel, f"PONTOS: {estado['pontos']}", AMARELO, (400, 300), maximo=520)
            _texto(sup, fonte_pequena, "ENTER: NOVA PARTIDA   ESC: MENU", BRANCO, (400, 355), maximo=520)
        if estado["fase"] == "vitoria":
            pygame.draw.rect(sup, FUNDO, (100, 180, 600, 220))
            pygame.draw.rect(sup, VERDE, (100, 180, 600, 220), 4)
            _texto(sup, fonte_titulo, "VITORIA TOTAL!", VERDE, (400, 235), maximo=540)
            _texto(sup, fonte_pixel, f"PONTOS: {estado['pontos']}", AMARELO, (400, 298), maximo=540)
            _texto(sup, fonte_pequena, "ENTER: NOVA PARTIDA   ESC: MENU", BRANCO, (400, 358), maximo=540)

    largura, altura = tela.get_size()
    escala = min(largura / LARGURA, altura / ALTURA)
    tamanho = (int(LARGURA * escala), int(ALTURA * escala))
    tela.fill(FUNDO)
    tela.blit(
        pygame.transform.smoothscale(sup, tamanho),
        ((largura - tamanho[0]) // 2, (altura - tamanho[1]) // 2),
    )