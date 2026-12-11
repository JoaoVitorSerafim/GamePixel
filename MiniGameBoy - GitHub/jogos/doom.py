import array
import inspect
import math
import random
import time
import pygame

from sistemas.recordes import (
    registrar_pontuacao,
    carregar_recorde,
    carregar_dados,
    salvar_dados,
)

try:
    from sistemas.recordes import carregar_nome_jogador
except ImportError:
    carregar_nome_jogador = None

FOV = math.pi / 3
TEX = 64
NIVEIS = 12
TOTAL_FASES = 25

# nome, fase que libera, dano, intervalo, alcance, cone, atinge todos, munição_inicial, raio_som
ARMAS = [
    ("PISTOLA", 1, 16, 0.30, 12, 0.08, False, 60, 3.8),
    ("ESCOPETA", 4, 58, 0.85, 6.5, 0.22, True, 16, 6.8),
    ("METRALHADORA", 7, 12, 0.09, 11, 0.09, False, 120, 5.5),
    ("LANCA-CHAMAS", 10, 7, 0.07, 3.8, 0.35, True, 90, 4.2),
    ("PLASMA", 13, 92, 0.55, 14, 0.09, True, 24, 5.8),
]

RECARGA_ITEM = [24, 8, 45, 35, 10]

# vida, velocidade, dano, pontos, cor, tamanho, fase em que aparece, emboscada
TIPOS = {
    "ZUMBI": (32, 1.1, 9, 10, (95, 155, 85), 1.0, 1, False),
    "CORREDOR": (22, 1.95, 7, 15, (215, 85, 95), 0.86, 2, False),
    "ATIRADOR": (34, 0.9, 9, 25, (150, 95, 70), 1.0, 4, False),
    "TANQUE": (120, 0.72, 20, 50, (190, 80, 90), 1.28, 7, False),
    "FANTASMA": (48, 1.55, 14, 40, (135, 90, 205), 1.0, 10, True),
    "BOMBA": (30, 1.75, 30, 30, (230, 175, 40), 0.92, 13, True),
    "CHEFE": (440, 1.0, 22, 500, (205, 45, 55), 1.34, 99, True),
    "BESTA": (45, 1.6, 12, 25, (95, 155, 85), 0.95, 3, False),
    "SOLDADO": (55, 0.95, 11, 35, (215, 120, 40), 1.05, 5, False),
    "OLHO": (40, 1.0, 10, 30, (230, 90, 180), 0.85, 6, False),
    "DRONE": (50, 1.4, 12, 35, (120, 125, 145), 0.95, 8, False),
    "GARGULA": (65, 1.7, 15, 45, (130, 70, 170), 1.05, 9, True),
    "CEIFADOR": (80, 1.2, 24, 60, (90, 50, 130), 1.1, 11, True),
    "ESCUDEIRO": (180, 0.7, 18, 70, (110, 160, 60), 1.1, 12, False),
    "CEREBRO": (90, 1.3, 16, 60, (230, 130, 140), 0.95, 14, False),
    "JATO": (70, 1.9, 12, 65, (170, 175, 190), 0.9, 15, False),
    "MENTE": (160, 0.9, 20, 100, (150, 60, 200), 1.2, 17, False),
}

# força dos monstros, quantidade de itens, multiplicador de pontos
DIFICULDADES = {
    "FACIL": (0.7, 1.5, 1),
    "NORMAL": (1.0, 1.0, 1.5),
    "DIFICIL": (1.3, 0.7, 2),
    "PESADELO": (1.7, 0.45, 3),
}

# nome_base, estilo_mapa, tem_escadas, teto_aberto, cor_lampada
TEMAS = [
    ("FABRICA", "fabrica", True, False, (255, 208, 75)),
    ("ESGOTO", "esgoto", False, False, (125, 235, 120)),
    ("CAVERNA", "caverna", False, False, (255, 155, 65)),
    ("MANSAO", "mansao", True, False, (255, 195, 105)),
    ("INFERNO", "inferno", False, False, (255, 95, 45)),
]

OPCOES = [
    ("sens", "SENSIBILIDADE", range(1, 11)),
    ("efeitos", "VOL. EFEITOS", range(11)),
    ("ambiente", "VOL. AMBIENTE", range(11)),
    ("brilho", "BRILHO", range(1, 11)),
    ("luzes", "LUZES PISCANDO", (True, False)),
    ("mira", "MIRA ASSISTIDA", (True, False)),
    ("mapa", "MINIMAPA", (True, False)),
    ("sustos", "EMBOSCADA COSTAS", (True, False)),
    ("dificuldade", "DIFICULDADE", tuple(DIFICULDADES)),
]

PADRAO = dict(
    sens=5,
    efeitos=6,
    ambiente=4,
    brilho=6,
    luzes=True,
    mira=True,
    mapa=True,
    sustos=True,
    dificuldade="NORMAL",
)

PALETA_BASE = {
    "C": (230, 220, 190),
    "Y": (255, 230, 40),
    "K": (15, 10, 15),
    "W": (245, 245, 245),
    "G": (105, 110, 130),
    "L": (180, 190, 210),
    "D": (60, 62, 78),
    "S": (214, 160, 118),
    "s": (160, 108, 76),
    "R": (225, 40, 55),
    "O": (255, 125, 35),
    "A": (90, 225, 255),
    "B": (132, 82, 46),
    "b": (88, 52, 28),
    "M": (195, 155, 70),
    "V": (65, 150, 70),
}

SPRITES_ARMAS = [
    [
        ".......KK.......",
        "......KGGK......",
        "......KLGK......",
        "......KLGK......",
        ".....KKLGKK.....",
        ".....KLGGDK.....",
        "....KKLGGDKK....",
        "....KGGGGGDK....",
        "..SSKDDDDDDKSS..",
        ".SSSSKGGGDKSSSS.",
        ".SSsSKGGGDKSsSS.",
        "SSSsSSKDDKSSsSSS",
    ],
    [
        ".....KKKKKK.....",
        "....KGGGGGGK....",
        "....KLLLLLLK....",
        "....KDDDDDDK....",
        "...KKDDDDDDKK...",
        "..KSSKGGGGKSSK..",
        "..KSSKGGGGKSSK..",
        ".KSSSKDDDDKSSSK.",
        ".KSSsKDDDDKsSSK.",
        "KSSsSKDDDDKSsSSK",
        "KSSsSKDDDDKSsSSK",
        "KKKKKKKKKKKKKKKK",
    ],
    [
        "....KK....KK....",
        "....KGK..KGK....",
        "....KLGK.KLGK...",
        "....KGGK.KGGK...",
        "...KKGGGGGGKK...",
        "..KSSKDDDDKSSK..",
        "..KSSKGGGGKSSK..",
        ".KSSSKDDDDKSSSK.",
        ".KSSsKGGGGKsSSK.",
        "KSSsSKDDDDKSsSSK",
        "KSSsSKDDDDKSsSSK",
        "KKKKKKKKKKKKKKKK",
    ],
    [
        ".....KKKKKK.....",
        "....KROOOORK....",
        "....KRRRRRRK....",
        "....KDDDDDDK....",
        "...KKOORROOKK...",
        "..KSSKGGGGKSSK..",
        "..KSSKRRRRKSSK..",
        ".KSSSKDDDDKSSSK.",
        ".KSSsKGGGGKsSSK.",
        "KSSsSKDDDDKSsSSK",
        "KSSsSKDDDDKSsSSK",
        "KKKKKKKKKKKKKKKK",
    ],
    [
        ".....KKKKKK.....",
        "....KAWWWWAk....",
        "....KAAAAAK.....",
        "....KDDDDDDK....",
        "...KKAAAAAKK....",
        "..KSSKGGGGKSSK..",
        "..KSSKAAAAKSSK..",
        ".KSSSKDDDDKSSSK.",
        ".KSSsKGGGGKsSSK.",
        "KSSsSKDDDDKSsSSK",
        "KSSsSKDDDDKSsSSK",
        "KKKKKKKKKKKKKKKK",
    ],
]

SPRITES_PROPS = {
    "BARRIL_EXPLOSIVO": [
        "....KKKKKK....",
        "...KRRRRRRK...",
        "..KRRWWWWWRK..",
        "..KRRWYYWWRK..",
        "..KYYYYYYYYK..",
        "..KRRDDDDDRK..",
        "..KRRRRRRRRK..",
        "..KRRDDDDDRK..",
        "..KYYYYYYYYK..",
        "..KRRRRRRRRK..",
        "..KRRDDDDDRK..",
        "...KRRRRRRK...",
        "....KKKKKK....",
    ],
    "ESTANTE": [
        "..KKKKKKKKKK..",
        ".KBBBBBBBBBBK.",
        ".KBVMRBVRMBBK.",
        ".KbbbbbbbbbbK.",
        ".KBBBBBBBBBBK.",
        ".KBMRVBBMRVBK.",
        ".KbbbbbbbbbbK.",
        ".KBBBBBBBBBBK.",
        ".KBVRMBVMRBBK.",
        ".KbbbbbbbbbbK.",
        ".KBBBBBBBBBBK.",
        ".KbbbbbbbbbbK.",
        "..KKKKKKKKKK..",
    ],
    "MESA": [
        "..............",
        "..............",
        "..............",
        "..............",
        ".KKKKKKKKKKKK.",
        "KBBBBBBBBBBBBK",
        "KBMMbbbbbbMMBK",
        "KbbbbbbbbbbbbK",
        ".KKBbKKKKbBKK.",
        "...KbK..KbK...",
        "...KbK..KbK...",
        "...KbK..KbK...",
        "...KKK..KKK...",
    ],
    "ARMADURA": [
        ".....KKKK.....",
        "....KLLLLK....",
        "...KLLWWLLK...",
        "..KLLGGGGLLK..",
        ".KLLKLLLLKLLK.",
        ".KDK.KLLK.KDK.",
        ".....KDDK.....",
        "....KLLLLK....",
        "....KDDDDK....",
        "....KLLKLLK...",
        "....KDDKDDK...",
        "....KGGKGGK...",
        "....KKKKKKK...",
    ],
    "PILAR_OSSO": [
        "...KKKKKKKK...",
        "..KCCCCCCCCK..",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "...KCCssCCK...",
        "..KCCCCCCCCK..",
        "...KKKKKKKK...",
        "..............",
    ],
    "TOCHA": [
        "......KK......",
        ".....KYYK.....",
        "....KOOYYK....",
        "....KROOOK....",
        ".....KRRK.....",
        "......KK......",
        ".....KbbK.....",
        ".....KbbK.....",
        ".....KbbK.....",
        ".....KbbK.....",
        ".....KbbK.....",
        ".....KbbK.....",
        "......KK......",
    ],
    "DESTROCO": [
        "..............",
        "..............",
        "..............",
        "..............",
        "....KKKKKK....",
        "..KKGGGGGGKK..",
        ".KGGDDDDDDGGK.",
        "KGGDGGGGGGDGGK",
        "KGGDLLLLLLDGGK",
        "KDDDDDDDDDDDDK",
        "KKKKKKKKKKKKKK",
        "..............",
        "..............",
    ],
    "CANO_ESGOTO": [
        "..............",
        "..............",
        "..............",
        "....KKKKKKKK..",
        "...KGGGGGGGGK.",
        "..KGGLLLLLLGGK",
        "..KGGDVVVVVGGK",
        "..KGGDDDDDDGGK",
        "...KGGGGGGGGK.",
        "....KKKKKKKK..",
        ".....KDDKDDK..",
        ".....KKKKKKK..",
        "..............",
    ],
    "CRISTAL_CAVERNA": [
        "......KK......",
        ".....KAAK.....",
        "....KAWWAK....",
        "...KAAWWAAK...",
        "..KAAWWWWAAK..",
        "..KAAWAAWAAK..",
        "...KAAWWAAK...",
        "....KAAAAK....",
        ".....KAAK.....",
        "....KDDDDK....",
        "...KDDDDDDK...",
        "....KKKKKK....",
        "..............",
    ],
    "CAIXA_METAL": [
        "..............",
        "..............",
        "..............",
        "...KKKKKKKK...",
        "..KGGGGGGGGK..",
        "..KGLLLLLLGK..",
        "..KGLK..KLGK..",
        "..KGLKKKKLGK..",
        "..KGGDDDDGGK..",
        "..KGGGGGGGGK..",
        "...KKKKKKKK...",
        "..............",
        "..............",
    ],
}

cfg = dict(PADRAO)
j = {}
tela_jogo = "menu"
cursor = 0
voltar = "menu"
fase_inicial = 1

andares = []
andar_idx = 0
mapa = ["###", "#.#", "###"]
portas = {}       # (cx, cy): 0.0..1.0
escadas = {}      # (cx, cy): {"dir": "subir"|"descer", "dest_andar": int, "dest_pos": (nx, ny)}
lampadas = []
luz_celula = {}
props = []        # {"x", "y", "tipo", "solido", "raio", "explosivo", "vida", "ativo"}
x = y = 1.5
angulo = 0.0
lanterna_ligada = True
_graficos = {}
_sons = {}


def _nome_jogador_ativo():
    if carregar_nome_jogador is not None:
        try:
            nome = carregar_nome_jogador()
            if isinstance(nome, str) and nome.strip():
                return nome.strip().upper()
        except Exception:
            pass
    return None


def _info_fase(fase):
    idx_tema = min(len(TEMAS) - 1, (fase - 1) // 5)
    nome_base, estilo, tem_esc, teto_aberto, cor_lamp = TEMAS[idx_tema]
    return {
        "idx_tema": idx_tema,
        "nome": nome_base,
        "estilo": estilo,
        "tem_escadas": tem_esc,
        "teto_aberto": teto_aberto,
        "noite_rua": False,
        "cor_lamp": cor_lamp,
    }


def normalizar_angulo(ang):
    return (ang + math.pi) % (2 * math.pi) - math.pi


def _prop_img(tipo):
    """Objetos em 48x48 pixels, com volume, apoiados na base da imagem."""
    img = pygame.Surface((48, 48), pygame.SRCALPHA)
    R, E, L, P = pygame.draw.rect, pygame.draw.ellipse, pygame.draw.line, pygame.draw.polygon
    C = pygame.draw.circle
    s = random.Random(len(tipo) * 31)

    def cilindro(x0, y0, w, h, cor):
        for i in range(w):
            f = 0.45 + 0.85 * math.sin(math.pi * (i + 0.5) / w * 0.85)
            L(img, _limitar(cor, f), (x0 + i, y0), (x0 + i, y0 + h))
        E(img, _limitar(cor, 1.25), (x0, y0 - 4, w, 8))
        E(img, _limitar(cor, 0.6), (x0 + 3, y0 - 2, w - 6, 4))

    if tipo in ("BARRIL_EXPLOSIVO", "TAMBOR_TOXICO"):
        explode = tipo == "BARRIL_EXPLOSIVO"
        cilindro(9, 12, 30, 34, (185, 45, 35) if explode else (75, 125, 55))
        for b in (18, 40):
            R(img, (50, 50, 60), (9, b, 30, 3))
            L(img, (170, 175, 190), (14, b), (22, b))
        P(img, (245, 205, 40), [(24, 22), (33, 36), (15, 36)])
        R(img, (20, 15, 15), (23, 26, 3, 6))
        R(img, (20, 15, 15), (23, 33, 3, 2))
        if not explode:
            for a, b in ((12, 12), (13, 18), (31, 12), (22, 13)):
                C(img, (130, 235, 60), (a, b), 3)
    elif tipo == "CAIXA_METAL":
        R(img, (92, 102, 122), (7, 18, 34, 29))
        P(img, (140, 150, 170), [(7, 18), (13, 11), (46, 11), (41, 18)])
        P(img, (60, 66, 84), [(41, 18), (46, 11), (46, 40), (41, 47)])
        R(img, (45, 50, 66), (7, 18, 34, 29), 2)
        L(img, (150, 160, 180), (10, 21), (38, 44), 3)
        L(img, (150, 160, 180), (38, 21), (10, 44), 3)
        for a in (10, 36):
            for b in (21, 43):
                R(img, (225, 230, 240), (a, b, 2, 2))
    elif tipo == "ESTANTE":
        R(img, (105, 62, 34), (6, 2, 36, 45))
        R(img, (60, 34, 20), (9, 5, 30, 39))
        for b in (16, 29, 42):
            a = 10
            while a < 36:
                w, h = s.randint(2, 4), s.randint(7, 10)
                cor = s.choice(((150, 40, 40), (50, 90, 130), (60, 110, 60), (190, 155, 70)))
                R(img, cor, (a, b - h, w, h))
                L(img, (230, 215, 160), (a, b - h + 2), (a + w - 1, b - h + 2))
                a += w + 1
            R(img, (135, 84, 46), (7, b, 34, 3))
    elif tipo == "MESA":
        for a in (8, 36):
            R(img, (80, 46, 26), (a, 30, 5, 17))
        R(img, (140, 88, 48), (3, 25, 42, 7))
        L(img, (185, 130, 80), (3, 25), (44, 25), 2)
        R(img, (215, 215, 200), (9, 22, 11, 3))
        cilindro(31, 18, 6, 7, (70, 120, 90))
        R(img, (235, 225, 190), (23, 17, 3, 8))
        C(img, (255, 190, 50), (24, 14), 3)
    elif tipo == "ARMADURA":
        for a in (16, 26):
            cilindro(a, 32, 7, 14, (135, 145, 165))
        cilindro(14, 17, 21, 15, (150, 160, 180))
        for a in (8, 34):
            C(img, (165, 175, 195), (a + 3, 20), 6)
            cilindro(a, 22, 6, 13, (125, 135, 155))
        cilindro(18, 6, 13, 10, (170, 180, 200))
        R(img, (20, 15, 20), (19, 10, 11, 3))
        P(img, (180, 35, 45), [(24, 0), (31, 3), (24, 5)])
        L(img, (200, 205, 220), (43, 4), (43, 46), 2)
        P(img, (215, 220, 235), [(43, 2), (47, 10), (39, 10)])
    elif tipo in ("PILAR_OSSO", "OSSADA"):
        osso = (222, 210, 180)

        def caveira(a, b):
            C(img, osso, (a, b), 6)
            R(img, osso, (a - 3, b + 3, 7, 5))
            for lado in (-3, 2):
                R(img, (25, 10, 10), (a + lado, b - 1, 3, 3))
            L(img, (80, 60, 50), (a - 2, b + 6), (a + 2, b + 6))

        if tipo == "PILAR_OSSO":
            cilindro(18, 6, 12, 40, (170, 155, 130))
            for b in (9, 22, 35):
                caveira(24, b)
        else:
            for _ in range(14):
                a, b = s.randint(5, 32), s.randint(36, 45)
                fim = (a + s.randint(7, 12), b + s.randint(-5, 2))
                L(img, osso, (a, b), fim, 2)
                C(img, osso, (a, b), 2)
                C(img, osso, fim, 2)
            caveira(17, 37)
            caveira(31, 40)
    elif tipo in ("TOCHA", "CANDELABRO"):
        R(img, (90, 66, 40) if tipo == "TOCHA" else (190, 155, 60), (22, 22, 4, 24))
        R(img, (60, 60, 70), (16, 44, 16, 4))
        pontos = [(24, 20)] if tipo == "TOCHA" else [(13, 20), (24, 14), (35, 20)]
        if tipo == "CANDELABRO":
            pygame.draw.arc(img, (210, 175, 70), (12, 18, 25, 18), math.pi, math.tau, 3)
        for a, b in pontos:
            tam = 8 if tipo == "TOCHA" else 4
            E(img, (225, 80, 20), (a - tam, b - tam * 2, tam * 2, tam * 2 + 4))
            E(img, (255, 180, 40), (a - tam // 2 - 1, b - tam - 3, tam + 2, tam + 5))
            E(img, (255, 245, 190), (a - 1, b - 4, 3, 6))
    elif tipo == "DESTROCO":
        for _ in range(26):
            a, b = s.randint(2, 38), s.randint(33, 44)
            w, h = s.randint(4, 11), s.randint(3, 8)
            tom = s.randint(60, 130)
            pontos = [(a, b + h), (a + 2, b), (a + w, b + 2), (a + w - 1, b + h)]
            P(img, (tom, tom - 8, tom - 16), pontos)
            L(img, (tom + 40, tom + 30, tom + 20), (a + 2, b), (a + w, b + 2))
        L(img, (130, 75, 45), (10, 40), (34, 22), 3)
    elif tipo == "CANO_ESGOTO":
        cilindro(14, 8, 18, 38, (95, 115, 105))
        for b in (14, 36):
            R(img, (60, 70, 70), (11, b, 24, 5))
            for a in (13, 22, 31):
                R(img, (190, 200, 190), (a, b + 1, 2, 2))
        E(img, (20, 25, 18), (24, 20, 16, 12))
        E(img, (130, 150, 135), (24, 20, 16, 12), 2)
        L(img, (90, 200, 50), (32, 28), (33, 46), 3)
        E(img, (80, 170, 45), (24, 43, 20, 5))
    elif tipo == "CRISTAL_CAVERNA":
        for a, topo, w in ((6, 24, 10), (30, 20, 11), (16, 6, 15)):
            P(img, (60, 170, 210), [(a, 46), (a, topo + 8), (a + w // 2, topo), (a + w, topo + 8), (a + w, 46)])
            P(img, (150, 235, 255), [(a, topo + 8), (a + w // 2, topo), (a + w // 2, 46), (a, 46)])
            L(img, (240, 255, 255), (a + 2, topo + 10), (a + 2, 38))
        E(img, (70, 60, 55), (2, 41, 44, 7))
    elif tipo == "COGUMELOS":
        for a, topo, w in ((4, 32, 16), (27, 28, 18), (15, 16, 19)):
            cilindro(a + w // 2 - 3, topo + 8, 6, 46 - topo - 8, (200, 190, 160))
            E(img, (150, 50, 150), (a, topo, w, 13))
            E(img, (205, 90, 200), (a + 2, topo + 1, w - 6, 6))
            for _ in range(4):
                R(img, (230, 255, 200), (a + s.randint(3, w - 4), topo + s.randint(2, 8), 2, 2))
    else:  # TERMINAL
        R(img, (70, 78, 95), (8, 8, 32, 25))
        R(img, (15, 45, 30), (11, 11, 26, 18))
        for b in range(14, 28, 4):
            L(img, (80, 255, 130), (14, b), (14 + s.randint(8, 20), b))
        P(img, (100, 108, 126), [(5, 33), (43, 33), (46, 39), (2, 39)])
        R(img, (60, 66, 82), (12, 39, 24, 8))
        for a in range(9, 40, 4):
            R(img, (200, 205, 215), (a, 35, 2, 2))
        R(img, (255, 60, 60), (35, 30, 3, 2))

    sorte = random.Random(7)
    for _ in range(190):  # desgaste
        a, b = sorte.randrange(48), sorte.randrange(48)
        c = img.get_at((a, b))
        if c.a:
            img.set_at((a, b), _limitar(c[:3], sorte.choice((0.75, 1.2))))
    mascara = pygame.mask.from_surface(img).to_surface(setcolor=(8, 5, 10, 255), unsetcolor=(0, 0, 0, 0))
    final = pygame.Surface((48, 48), pygame.SRCALPHA)
    for d in ((-1, 0), (1, 0), (0, -1)):
        final.blit(mascara, d)
    final.blit(img, (0, 0))
    return final


def _colide_com_prop(px, py, raio_entidade):
    for p in props:
        if p.get("ativo", True) and p.get("solido", False):
            raio_p = p.get("raio", 0.16)
            if math.hypot(px - p["x"], py - p["y"]) < (raio_entidade + raio_p):
                return True
    return False


def _celula_estrutural_bloqueada(cx, cy):
    if cx < 0 or cy < 0 or cy >= len(mapa) or cx >= len(mapa[cy]):
        return True
    ch = mapa[cy][cx]
    if ch in ("#", "~"):
        return True
    if ch == "D":
        return portas.get((cx, cy), 0.0) < 0.72
    return False


def parede(px, py, raio=0.20):
    if _colide_com_prop(px, py, raio):
        return True
    for a in (-raio, raio):
        for b in (-raio, raio):
            if _celula_estrutural_bloqueada(int(px + a), int(py + b)):
                return True
    return False


def caminho_livre(px, py, raio=0.20):
    return not parede(px, py, raio)


def _celula_rota_bloqueada(cx, cy):
    if _celula_estrutural_bloqueada(cx, cy):
        return True
    if 0 <= cy < len(mapa) and 0 <= cx < len(mapa[cy]) and mapa[cy][cx] == "~":
        return True
    for p in props:
        if p.get("ativo", True) and p.get("solido", False) and p.get("raio", 0.24) >= 0.28:
            if int(p["x"]) == cx and int(p["y"]) == cy:
                return True
    return False


def lancar_raio(ang):
    """Algoritmo DDA com paredes, portas deslizantes e lances de escada."""
    dx, dy = math.cos(ang) or 1e-9, math.sin(ang) or 1e-9
    cx, cy = int(x), int(y)
    passo_x, passo_y = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    dist_x = ((cx + (dx > 0)) - x) / dx
    dist_y = ((cy + (dy > 0)) - y) / dy
    while True:
        if dist_x < dist_y:
            dist, lado = dist_x, 0
            cx += passo_x
            dist_x += abs(1 / dx)
        else:
            dist, lado = dist_y, 1
            cy += passo_y
            dist_y += abs(1 / dy)
        if cx < 0 or cy < 0 or cy >= len(mapa) or cx >= len(mapa[cy]):
            ponto = y + dy * dist if lado == 0 else x + dx * dist
            return dist, ponto % 1, lado, "parede", (cx, cy)
        ch = mapa[cy][cx]
        if ch == "#":
            ponto = y + dy * dist if lado == 0 else x + dx * dist
            return dist, ponto % 1, lado, "parede", (cx, cy)
        if ch == "D":
            abertura = portas.get((cx, cy), 0.0)
            ponto = (y + dy * dist if lado == 0 else x + dx * dist) % 1
            if ponto >= abertura:
                u_porta = (ponto - abertura) / max(0.05, 1.0 - abertura)
                return dist, min(0.999, u_porta), lado, "porta", (cx, cy)
        if ch == "S":
            ponto = y + dy * dist if lado == 0 else x + dx * dist
            return dist, ponto % 1, lado, "escada", (cx, cy)


def caminho_bloqueado(ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    passos = max(1, int(math.hypot(dx, dy) / 0.04))
    return any(
        _celula_estrutural_bloqueada(int(ax + dx * i / passos), int(ay + dy * i / passos))
        for i in range(1, passos)
    )


def _limitar(cor, f=1.0, r=0):
    return [max(0, min(255, int(c * f + r))) for c in cor]


def _pixel_art(linhas, paleta):
    img = pygame.Surface((len(linhas[0]), len(linhas)), pygame.SRCALPHA)
    for j_idx, linha in enumerate(linhas):
        for i_idx, letra in enumerate(linha):
            if letra in paleta:
                img.set_at((i_idx, j_idx), paleta[letra])
    return img


def _textura_cenario(estilo, fase):
    """Texturas distintas para Fábrica, Esgoto, Rua Apocalíptica, Mansão e Inferno."""
    sorte = random.Random(hash((estilo, fase // 5)))
    img = pygame.Surface((TEX, TEX))
    for b in range(TEX):
        for a in range(TEX):
            ruido = sorte.randint(-12, 12)
            if estilo == "fabrica":
                u, v = a % 32, b % 32
                cor = _limitar((108, 122, 142), 1.15 - v / 90)
                if u in (0, 31) or v in (0, 31):
                    cor = (36, 42, 54)
                elif u == 1 or v == 1:
                    cor = (178, 190, 208)
                elif u in (4, 27) and v in (4, 27):
                    cor = (218, 224, 234)
                elif 10 <= u <= 22 and 10 <= v <= 20 and v % 3 == 0:
                    cor = (24, 28, 38)
                if (a * 7) % 23 < 2 and v > 5 and sorte.random() < 0.55:
                    cor = (132, 76, 44)
                if 50 <= b <= 56:
                    cor = (220, 170, 30) if (a + b) // 6 % 2 else (30, 28, 28)
                ruido //= 2
            elif estilo == "esgoto":
                fila = b // 11
                u, v = (a + fila % 2 * 10) % 21, b % 11
                cor = _limitar((112, 112, 100), 0.85 + ((fila * 5 + (a + fila % 2 * 10) // 21) % 4) * 0.1)
                if u == 0 or v == 0:
                    cor = (40, 42, 38)
                elif u == 1 or v == 1:
                    cor = _limitar(cor, 1.3)
                elif u == 20 or v == 10:
                    cor = _limitar(cor, 0.65)
                if a in (17, 18) and b < 30 + (a - 17) * 7:
                    cor = (62, 104, 50)  # um único escorrido de limo
            elif estilo == "caverna":
                onda_r = math.sin(a * 0.22 + b * 0.14) * 10 + math.cos(a * 0.11 - b * 0.25) * 8
                cor = _limitar((84, 70, 58), 1.0 + onda_r / 90.0)
                if (a * 5 + b * 9) % 17 < 2:
                    cor = (42, 34, 30)
                elif (a * 3 + b * 7) % 19 == 0:
                    cor = (114, 96, 78)
                if (a * 13 + b * 5) % 37 < 2:
                    cor = (52, 84, 46)
            elif estilo == "mansao":
                u, v = a % 32, b % 32
                cor = (104, 58, 38)
                if a % 4 == 0:
                    cor = _limitar(cor, 0.86)
                if 5 <= u <= 26 and 5 <= v <= 26:
                    if u in (5, 26) or v in (5, 26):
                        cor = (186, 148, 66)
                    elif u in (7, 24) or v in (7, 24):
                        cor = (76, 42, 30)
            else:
                veio = (a + int(4 * math.sin(b / 3))) % 13 == 0
                cor = (240, 82, 22) if veio else (76, 32, 48)
            img.set_at((a, b), _limitar(cor, 1, ruido))
    return img


def _textura_porta():
    img = pygame.Surface((TEX, TEX))
    for j_idx in range(TEX):
        for i_idx in range(TEX):
            borda = i_idx < 4 or i_idx >= TEX - 4 or j_idx < 4 or j_idx >= TEX - 4
            fenda = abs(i_idx - TEX // 2) <= 1
            painel = (9 <= i_idx <= 27 or 36 <= i_idx <= 54) and (9 <= j_idx <= 53)
            faixa = j_idx >= TEX - 8 and ((i_idx + j_idx) // 4) % 2 == 0
            if faixa:
                cor = (225, 175, 35) if (i_idx // 4) % 2 == 0 else (28, 28, 34)
            elif borda or fenda:
                cor = (38, 42, 52)
            elif painel:
                cor = (132, 140, 156)
            else:
                cor = (86, 94, 110)
            if 28 <= i_idx <= 35 and 28 <= j_idx <= 35:
                cor = (225, 45, 45)
            img.set_at((i_idx, j_idx), cor)
    return img


def _textura_escada():
    img = pygame.Surface((TEX, TEX))
    for j_idx in range(TEX):
        for i_idx in range(TEX):
            corrimao = i_idx < 6 or i_idx >= TEX - 6
            degrau_idx = j_idx // 8
            borda_degrau = j_idx % 8 == 0
            luz_degrau = j_idx % 8 == 1
            if corrimao:
                cor = (210, 175, 65) if i_idx in (2, TEX - 3) else (52, 56, 66)
            elif borda_degrau:
                cor = (32, 32, 38)
            elif luz_degrau:
                cor = (205, 195, 165)
            else:
                tom = 90 + degrau_idx * 10
                cor = (tom, tom - 8, tom - 16)
            img.set_at((i_idx, j_idx), cor)
    return img


def _sombras(img):
    niveis = []
    for n in range(NIVEIS):
        copia = img.copy()
        v = max(16, 255 - n * 21)
        copia.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
        niveis.append(copia)
    return niveis


def _piso_grade(info, comp_corredor):
    """Gera grade 32x32 do piso com canal único de esgoto fundo e rua única estreita."""
    estilo = info["estilo"]
    noite = info["noite_rua"]
    sorte = random.Random(hash((estilo, noite)))
    base = {
        "fabrica": (78, 86, 98),
        "esgoto": (96, 102, 92),
        "caverna": (68, 56, 48),
        "mansao": (94, 54, 40),
        "inferno": (86, 32, 26),
    }[estilo]
    grade = []
    for b in range(32):
        for a in range(32):
            f = 0.92 + sorte.uniform(-0.08, 0.08)
            cor = _limitar(base, f)
            if estilo == "esgoto":
                if a % 16 == 0 or b % 16 == 0:
                    cor = [54, 58, 52]
                elif (a * 11 + b * 7) % 29 == 0:
                    cor = [66, 72, 62]
            elif estilo == "caverna":
                cascalho = int(math.sin(a * 0.6) * 8 + math.cos(b * 0.5) * 8)
                cor = [max(25, min(140, 74 + cascalho)), max(20, min(125, 62 + cascalho)), max(18, min(110, 52 + cascalho))]
                if (a * 7 + b * 11) % 19 < 2:
                    cor = [44, 36, 32]
                elif (a * 3 + b * 13) % 29 == 0:
                    cor = [98, 84, 68]
            elif estilo == "mansao":
                if 8 <= a <= 23 and 8 <= b <= 23:
                    cor = [138, 34, 48] if (a in (8, 23) or b in (8, 23)) else [110, 26, 38]
            elif estilo == "inferno":
                if (a + b) % 11 == 0:
                    cor = [235, 95, 25]
            grade.append(cor)
    return grade


def _fundo(info, largura, altura, comp_corredor):
    meio = max(1, altura // 2)
    sorte = random.Random(hash(info["nome"]))
    teto = pygame.Surface((largura, meio))
    if info["teto_aberto"]:
        c_topo = (18, 12, 16) if info["noite_rua"] else (62, 42, 36)
        c_base = (58, 26, 22) if info["noite_rua"] else (138, 76, 48)
        for y in range(meio):
            t = y / max(1, meio - 1)
            cor = (
                int(c_topo[0] + (c_base[0] - c_topo[0]) * t),
                int(c_topo[1] + (c_base[1] - c_topo[1]) * t),
                int(c_topo[2] + (c_base[2] - c_topo[2]) * t),
            )
            teto.fill(cor, (0, y, largura, 1))
        for n in range(18):
            nx = (n * 97) % largura
            ny = (n * 29) % max(1, meio - 14)
            teto.fill((28, 20, 22), (nx, ny, 72, 8))
    else:
        base = {
            "fabrica": (26, 32, 42),
            "esgoto": (22, 28, 24),
            "mansao": (34, 24, 22),
            "caverna": (28, 22, 20),
            "inferno": (48, 16, 16),
        }[info["estilo"]]
        for b in range(0, meio, 8):
            for a in range(0, largura, 8):
                f = 0.35 + 0.8 * (1 - b / max(1, meio)) + sorte.uniform(-0.1, 0.1)
                if a % 160 < 16:
                    f *= 0.45
                teto.fill(_limitar(base, f), (a, b, 8, 8))

    chao = pygame.Surface((largura, max(1, altura - meio)))
    chao.fill((40, 40, 48))
    return teto, chao, _piso_grade(info, comp_corredor)


def _poca(wx, wy, r, g, b):
    """Poças arredondadas e irregulares sorteadas por casa do mapa."""
    cx, cy = int(wx), int(wy)
    sorte = (cx * 73856093 ^ cy * 19349663) & 1023
    if sorte % 5 > 1:
        return r, g, b
    dx = wx - cx - 0.35 - (sorte % 7) * 0.05
    dy = wy - cy - 0.35 - (sorte // 7 % 7) * 0.05
    raio = 0.24 + (sorte // 49 % 5) * 0.04
    d = math.hypot(dx, dy * 1.25) + 0.05 * math.sin(dx * 19 + sorte) * math.sin(dy * 17)
    if d > raio:
        return r, g, b
    if d > raio - 0.06:
        return 92, 112, 42  # borda de lodo
    if -0.1 < dx + dy < -0.04 and d < raio * 0.7:
        return 170, 220, 110  # reflexo
    return 48, 128 + int(d * 60), 40


def _render_chao_perspectiva(chao, piso_grade, largura, altura_chao, horizonte, info, comp_corredor):
    """Perspectiva de chão com corredor único estreito/comprido e canal de esgoto fundo."""
    if altura_chao < 4:
        return
    w = max(48, largura // 10)
    h = max(28, altura_chao // 8)
    raios = []
    for c in range(w):
        desvio = FOV * (c + 0.5) / w - FOV / 2
        k = 1.0 / max(0.35, math.cos(desvio))
        raios.append((math.cos(angulo + desvio) * k, math.sin(angulo + desvio) * k))

    buf = bytearray()
    alt_total = max(1, (horizonte + altura_chao))
    estilo = info["estilo"]
    larg_corredor = len(mapa[0]) if mapa else 7

    for linha in range(h):
        py_local = linha * 8 + 4
        dist_base = min(22.0, alt_total / (2.0 * max(4, py_local)))
        for cx, cy in raios:
            wx = x + cx * dist_base
            wy = y + cy * dist_base
            dist_uso = dist_base
            if estilo == "caverna":
                # Mapeia a largura real do corredor estreito (ex.: 7 colunas) para uma única faixa central
                rel_x = (wx - larg_corredor / 2.0) / max(1.0, larg_corredor / 2.0)
                gx = max(0, min(31, int(16.0 + rel_x * 15.0)))
                gy = int(wy * 4.0) & 31
                if estilo == "esgoto" and 13 <= gx <= 18:
                    dist_uso = min(22.0, dist_base * 1.38 + 1.4)
                    wx = x + cx * dist_uso
                    wy = y + cy * dist_uso
                    rel_x = (wx - larg_corredor / 2.0) / max(1.0, larg_corredor / 2.0)
                    gx = max(0, min(31, int(16.0 + rel_x * 15.0)))
                    gy = int(wy * 4.0) & 31
            else:
                gx = int(wx * 32) & 31
                gy = int(wy * 32) & 31

            neblina = max(0.28, min(1.0, 1.45 - dist_uso * 0.085))
            r, g, b = piso_grade[gy * 32 + gx]
            if estilo == "esgoto":
                r, g, b = _poca(wx, wy, r, g, b)
            buf += bytes((
                min(255, int(r * neblina)),
                min(255, int(g * neblina)),
                min(255, int(b * neblina)),
            ))
    img = pygame.image.frombuffer(bytes(buf), (w, h), "RGB")
    chao.blit(pygame.transform.scale(img, (largura, altura_chao)), (0, 0))


def escrever_central(tela, texto, fonte, cor, cx, cy):
    sombra = fonte.render(texto, False, (0, 0, 0))
    tela.blit(sombra, sombra.get_rect(center=(cx + 2, cy + 2)))
    imagem = fonte.render(texto, False, cor)
    tela.blit(imagem, imagem.get_rect(center=(cx, cy)))


# ---------------- SOM ----------------
def _som(duracao, freq, fim, ruido, forca=0.5):
    taxa, _, canais = pygame.mixer.get_init()
    amostras = array.array("h")
    fase_onda, n = 0.0, int(taxa * duracao)
    for i in range(n):
        p = i / max(1, n)
        fase_onda += math.tau * (freq + (fim - freq) * p) / taxa
        v = math.sin(fase_onda) * (1 - ruido) + random.uniform(-1, 1) * ruido
        envelope = min(1, i / 200, (n - i) / max(1, n * 0.6))
        amostras.extend([int(v * envelope * forca * 32000)] * canais)
    return pygame.mixer.Sound(buffer=amostras.tobytes())


def _criar_sons():
    if _sons or not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    dados = {
        0: (0.15, 400, 90, 0.6),
        1: (0.35, 130, 40, 0.8),
        2: (0.07, 300, 120, 0.7),
        3: (0.12, 90, 70, 0.95, 0.25),
        4: (0.3, 900, 120, 0.1),
        "dano": (0.25, 160, 60, 0.3),
        "morte": (0.4, 300, 40, 0.35),
        "item": (0.18, 500, 1100, 0),
        "coracao": (0.16, 70, 40, 0, 0.9),
        "rugido": (0.9, 110, 55, 0.45),
        "ambiente": (3.0, 48, 52, 0.08, 0.42),
        "grito": (0.55, 850, 320, 0.35, 0.75),
        "porta": (0.45, 95, 150, 0.45, 0.55),
        "soco": (0.14, 190, 65, 0.55, 0.75),
        "escada": (0.35, 140, 260, 0.2, 0.5),
        "estouro": (0.28, 620, 55, 0.9, 0.85),
    }
    for nome, valores in dados.items():
        _sons[nome] = _som(*valores)


def _tocar(nome):
    if nome in _sons:
        _sons[nome].set_volume(cfg["efeitos"] / 10)
        _sons[nome].play()


def _ambiente(ligar):
    if "ambiente" in _sons:
        _sons["ambiente"].stop()
        if ligar:
            _sons["ambiente"].set_volume(cfg["ambiente"] / 10)
            _sons["ambiente"].play(loops=-1)


# ---------------- GERAÇÃO DE FASE E ANDARES ----------------
def _gerar_andar_unico(fase, info, idx_andar, total_andares):
    estilo = info["estilo"]
    cor_lamp = info["cor_lamp"]

    lista_lampadas = []
    mapa_luz = {}
    novas_portas = {}
    salas = []

    def criar_lampada(lx, ly, raio, pisca=False):
        idx = len(lista_lampadas)
        pode_estourar = (estilo != "caverna") and (random.random() < 0.22)
        lista_lampadas.append({
            "x": lx,
            "y": ly,
            "raio": raio,
            "cor": cor_lamp,
            "pisca": pisca and not info["teto_aberto"],
            "estourada": False,
            "pode_estourar": pode_estourar,
            "vida_lamp": random.uniform(65.0, 140.0) if pode_estourar else 999999.0,
            "fase_luz": random.uniform(0, 12.0),
            "estouro_flash": 0.0,
        })
        return idx

    # 1) ESGOTO: formato labirinto com salas, corredores, portas e lâmpadas
    if estilo == "esgoto":
        lado = min(31, 21 + (fase - 6))
        if lado % 2 == 0:
            lado += 1
        grade = [["#"] * lado for _ in range(lado)]

        def cabe_esgoto(sx, sy, sw, sh, folga=1):
            if sx < 1 or sy < 1 or sx + sw >= lado - 1 or sy + sh >= lado - 1:
                return False
            for ry in range(max(0, sy - folga), min(lado, sy + sh + folga)):
                for rx in range(max(0, sx - folga), min(lado, sx + sw + folga)):
                    if grade[ry][rx] != "#":
                        return False
            return True

        def sala_esgoto(sx, sy, sw, sh, raio_l, pisca):
            for ry in range(sy, sy + sh):
                for rx in range(sx, sx + sw):
                    grade[ry][rx] = "."
            idx = criar_lampada(sx + sw / 2.0, sy + sh / 2.0, raio_l, pisca)
            for ry in range(sy, sy + sh):
                for rx in range(sx, sx + sw):
                    mapa_luz[(rx, ry)] = idx
            salas.append((sx, sy, sw, sh, idx))

        sala_esgoto(1, 1, 5, 5, 5.4, False)
        for _ in range(52 + fase * 2):
            sw, sh = random.choice(((5, 5), (6, 4), (4, 6), (5, 6)))
            sx = random.randint(1, lado - sw - 2)
            sy = random.randint(1, lado - sh - 2)
            if cabe_esgoto(sx, sy, sw, sh, folga=1):
                sala_esgoto(sx, sy, sw, sh, random.uniform(4.2, 5.8), random.random() < 0.25)

        centros = [(sx + sw // 2, sy + sh // 2, idx) for sx, sy, sw, sh, idx in salas]
        conectadas = {0}
        pendentes = set(range(1, len(salas)))

        def ligar_esgoto(ax, ay, bx, by):
            cx, cy = ax, ay
            passos_c = []
            ordem = [(0, 1), (1, 0)] if random.random() < 0.5 else [(1, 0), (0, 1)]
            for eixo, _ in ordem:
                if eixo == 0:
                    while cx != bx:
                        cx += 1 if bx > cx else -1
                        if grade[cy][cx] == "#":
                            grade[cy][cx] = "."
                            passos_c.append((cx, cy))
                else:
                    while cy != by:
                        cy += 1 if by > cy else -1
                        if grade[cy][cx] == "#":
                            grade[cy][cx] = "."
                            passos_c.append((cx, cy))
            if passos_c:
                mx, my = passos_c[len(passos_c) // 2]
                idx_c = criar_lampada(mx + 0.5, my + 0.5, 4.4, random.random() < 0.20)
                for px, py in passos_c:
                    if (px, py) not in mapa_luz:
                        mapa_luz[(px, py)] = idx_c

        while pendentes:
            melhor_par = None
            melhor_d = 9999
            for i in conectadas:
                for k in pendentes:
                    d = math.dist(centros[i][:2], centros[k][:2])
                    if d < melhor_d:
                        melhor_d = d
                        melhor_par = (i, k)
            i, k = melhor_par
            ligar_esgoto(centros[i][0], centros[i][1], centros[k][0], centros[k][1])
            conectadas.add(k)
            pendentes.remove(k)

        for ry in range(1, lado - 1):
            for rx in range(1, lado - 1):
                if len(novas_portas) >= 3:
                    break
                if grade[ry][rx] != "." or (rx <= 5 and ry <= 5):
                    continue
                h_pared = grade[ry][rx - 1] == "#" and grade[ry][rx + 1] == "#"
                v_pared = grade[ry - 1][rx] == "#" and grade[ry + 1][rx] == "#"
                h_pass = grade[ry][rx - 1] == "." and grade[ry][rx + 1] == "."
                v_pass = grade[ry - 1][rx] == "." and grade[ry + 1][rx] == "."
                viz_p = any(grade[ry + dy][rx + dx] == "D" for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if not viz_p and ((h_pared and v_pass) or (v_pared and h_pass)) and random.random() < 0.25:
                    grade[ry][rx] = "D"
                    novas_portas[(rx, ry)] = 0.0

        return grade, salas, novas_portas, lista_lampadas, mapa_luz

    # 2) CAVERNA: gruta orgânica com túneis sinuosos, clareiras irregulares e tochas nas paredes
    if estilo == "caverna":
        lado = min(35, 23 + (fase - 11))
        if lado % 2 == 0:
            lado += 1
        grade = [["#"] * lado for _ in range(lado)]

        def abrir_bolsao(bx, by, raio_b):
            r2 = raio_b * raio_b
            for ry in range(max(1, int(by - raio_b - 1)), min(lado - 1, int(by + raio_b + 2))):
                for rx in range(max(1, int(bx - raio_b - 1)), min(lado - 1, int(bx + raio_b + 2))):
                    if (rx - bx) ** 2 + (ry - by) ** 2 <= r2:
                        grade[ry][rx] = "."

        def escavar_tunel_sinuoso(ax, ay, bx, by):
            cx, cy = float(ax), float(ay)
            passos_t = []
            ang_atual = math.atan2(by - ay, bx - ax)
            for _ in range(lado * lado):
                ix, iy = int(round(cx)), int(round(cy))
                if 1 <= ix < lado - 1 and 1 <= iy < lado - 1:
                    if grade[iy][ix] == "#":
                        grade[iy][ix] = "."
                        passos_t.append((ix, iy))
                    # Pequena largura irregular em trechos para parecer rocha escavada
                    if random.random() < 0.35:
                        lx = max(1, min(lado - 2, ix + random.choice((-1, 0, 1))))
                        ly = max(1, min(lado - 2, iy + random.choice((-1, 0, 1))))
                        if grade[ly][lx] == "#":
                            grade[ly][lx] = "."
                            passos_t.append((lx, ly))
                dist_alvo = math.hypot(bx - cx, by - cy)
                if dist_alvo < 1.2:
                    break
                ang_meta = math.atan2(by - cy, bx - cx)
                desvio = math.sin(len(passos_t) * 0.45) * 0.55 + random.uniform(-0.45, 0.45)
                ang_atual = normalizar_angulo(ang_meta + desvio * min(1.0, dist_alvo / 6.0))
                cx = max(1.0, min(lado - 2.0, cx + math.cos(ang_atual) * 0.75))
                cy = max(1.0, min(lado - 2.0, cy + math.sin(ang_atual) * 0.75))
            return passos_t

        # Área inicial segura em (1..5, 1..5) e clareiras naturais espalhadas
        abrir_bolsao(3.0, 3.0, 2.2)
        idx_ini = criar_lampada(3.0, 3.0, 5.2, False)
        for ry in range(1, 6):
            for rx in range(1, 6):
                if grade[ry][rx] == ".":
                    mapa_luz[(rx, ry)] = idx_ini
        salas.append((1, 1, 5, 5, idx_ini))

        for _ in range(10 + fase // 2):
            bx = random.uniform(4.0, lado - 5.0)
            by = random.uniform(4.0, lado - 5.0)
            raio_b = random.uniform(1.8, 3.1)
            abrir_bolsao(bx, by, raio_b)
            idx_b = criar_lampada(bx, by, 5.0, False)
            sx0 = max(1, int(bx - raio_b))
            sy0 = max(1, int(by - raio_b))
            sw0 = max(2, min(lado - 1 - sx0, int(raio_b * 2)))
            sh0 = max(2, min(lado - 1 - sy0, int(raio_b * 2)))
            for ry in range(sy0, min(lado - 1, sy0 + sh0 + 1)):
                for rx in range(sx0, min(lado - 1, sx0 + sw0 + 1)):
                    if grade[ry][rx] == ".":
                        mapa_luz[(rx, ry)] = idx_b
            salas.append((sx0, sy0, sw0, sh0, idx_b))

        centros = [(sx + sw // 2, sy + sh // 2, idx) for sx, sy, sw, sh, idx in salas]
        conectadas = {0}
        pendentes = set(range(1, len(salas)))

        while pendentes:
            melhor_par = None
            melhor_d = 9999
            for i in conectadas:
                for k in pendentes:
                    d = math.dist(centros[i][:2], centros[k][:2])
                    if d < melhor_d:
                        melhor_d = d
                        melhor_par = (i, k)
            i, k = melhor_par
            passos_t = escavar_tunel_sinuoso(centros[i][0], centros[i][1], centros[k][0], centros[k][1])
            if passos_t:
                mx, my = passos_t[len(passos_t) // 2]
                idx_t = criar_lampada(mx + 0.5, my + 0.5, 4.4, False)
                for px, py in passos_t:
                    if (px, py) not in mapa_luz:
                        mapa_luz[(px, py)] = idx_t
            conectadas.add(k)
            pendentes.remove(k)

        # Deixa alguns "pilares de rocha" internos isolados para quebra visual natural
        for ry in range(3, lado - 3):
            for rx in range(3, lado - 3):
                if grade[ry][rx] == "." and math.hypot(rx + 0.5 - 3.0, ry + 0.5 - 3.0) > 4.0:
                    abertos_adj = sum(
                        1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if grade[ry + dy][rx + dx] == "."
                    )
                    if abertos_adj == 4 and random.random() < 0.14:
                        grade[ry][rx] = "#"

        return grade, salas, {}, lista_lampadas, mapa_luz

    # 3) DEMAIS TEMAS (FÁBRICA, MANSÃO, INFERNO)
    lado = min(33, 19 + (fase - 1))
    if lado % 2 == 0:
        lado += 1

    grade = [["#"] * lado for _ in range(lado)]

    def cabe_sala(sx, sy, sw, sh, folga=1):
        if sx < 1 or sy < 1 or sx + sw >= lado - 1 or sy + sh >= lado - 1:
            return False
        for ry in range(max(0, sy - folga), min(lado, sy + sh + folga)):
            for rx in range(max(0, sx - folga), min(lado, sx + sw + folga)):
                if grade[ry][rx] != "#":
                    return False
        return True

    def escavar_sala(sx, sy, sw, sh, raio_lamp, pisca):
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                grade[ry][rx] = "."
        idx = criar_lampada(sx + sw / 2.0, sy + sh / 2.0, raio_lamp, pisca)
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                mapa_luz[(rx, ry)] = idx
        salas.append((sx, sy, sw, sh, idx))

    escavar_sala(1, 1, 5, 5, 5.2, False)
    if fase % 5 == 0 and idx_andar == total_andares - 1:
        escavar_sala(lado - 8, lado - 8, 7, 7, 6.2, True)

    if estilo == "mansao":
        tamanhos = ((6, 6), (7, 5), (5, 7))
        tentativas = 45 + fase * 2
    elif estilo == "inferno":
        tamanhos = ((4, 6), (6, 4), (5, 5), (3, 5))
        tentativas = 55 + fase * 3
    else:
        tamanhos = ((5, 5), (6, 5), (5, 6), (4, 6))
        tentativas = 50 + fase * 3

    for _ in range(tentativas):
        sw, sh = random.choice(tamanhos)
        sx = random.randint(1, lado - sw - 2)
        sy = random.randint(1, lado - sh - 2)
        if cabe_sala(sx, sy, sw, sh, folga=1):
            escavar_sala(sx, sy, sw, sh, random.uniform(3.8, 5.4), random.random() < 0.42)

    centros = [(sx + sw // 2, sy + sh // 2, idx) for sx, sy, sw, sh, idx in salas]
    conectadas = {0}
    pendentes = set(range(1, len(salas)))

    def cavar_corredor(ax, ay, bx, by):
        cx, cy = ax, ay
        passos_corr = []
        ordem = [(0, 1), (1, 0)] if random.random() < 0.5 else [(1, 0), (0, 1)]
        for eixo, _ in ordem:
            if eixo == 0:
                while cx != bx:
                    cx += 1 if bx > cx else -1
                    if grade[cy][cx] == "#":
                        grade[cy][cx] = "."
                        passos_corr.append((cx, cy))
            else:
                while cy != by:
                    cy += 1 if by > cy else -1
                    if grade[cy][cx] == "#":
                        grade[cy][cx] = "."
                        passos_corr.append((cx, cy))
        if passos_corr:
            mx, my = passos_corr[len(passos_corr) // 2]
            idx_c = criar_lampada(mx + 0.5, my + 0.5, 3.6, random.random() < 0.35)
            for px, py in passos_corr:
                if (px, py) not in mapa_luz:
                    mapa_luz[(px, py)] = idx_c

    while pendentes:
        melhor_par = None
        melhor_d = 9999
        for i in conectadas:
            for k in pendentes:
                d = math.dist(centros[i][:2], centros[k][:2])
                if d < melhor_d:
                    melhor_d = d
                    melhor_par = (i, k)
        i, k = melhor_par
        cavar_corredor(centros[i][0], centros[i][1], centros[k][0], centros[k][1])
        conectadas.add(k)
        pendentes.remove(k)

    max_portas = 2 if estilo == "mansao" else 1
    for ry in range(1, lado - 1):
        for rx in range(1, lado - 1):
            if len(novas_portas) >= max_portas:
                break
            if grade[ry][rx] != "." or (rx <= 5 and ry <= 5):
                continue
            h_pared = grade[ry][rx - 1] == "#" and grade[ry][rx + 1] == "#"
            v_pared = grade[ry - 1][rx] == "#" and grade[ry + 1][rx] == "#"
            h_passagem = grade[ry][rx - 1] == "." and grade[ry][rx + 1] == "."
            v_passagem = grade[ry - 1][rx] == "." and grade[ry + 1][rx] == "."
            viz_porta = any(
                grade[ry + dy][rx + dx] == "D"
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            )
            if not viz_porta and ((h_pared and v_passagem) or (v_pared and h_passagem)):
                if random.random() < 0.25:
                    grade[ry][rx] = "D"
                    novas_portas[(rx, ry)] = 0.0

    return grade, salas, novas_portas, lista_lampadas, mapa_luz


def _gerar_props_andar(grade, estilo, rng):
    """Cria objetos em pixel art com colisão circular justa."""
    altura_m = len(grade)
    largura_m = len(grade[0])
    livres = [
        (rx + 0.5, ry + 0.5)
        for ry in range(1, altura_m - 1)
        for rx in range(1, largura_m - 1)
        if grade[ry][rx] in (".", "C") and math.hypot(rx + 0.5 - 2.5, ry + 0.5 - 2.5) > 3.5
    ]
    rng.shuffle(livres)
    lista_props = []

    def pode_colocar(px, py):
        cx, cy = int(px), int(py)
        if grade[cy][cx] not in (".", "C"):
            return False
        if any(math.hypot(p["x"] - px, p["y"] - py) < 1.1 for p in lista_props):
            return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= cx + dx < largura_m and 0 <= cy + dy < altura_m:
                if grade[cy + dy][cx + dx] in ("D", "S", "=", "~"):
                    return False
        return True

    if estilo == "caverna":
        for ry in range(1, altura_m - 1):
            for rx in range(1, largura_m - 1):
                if grade[ry][rx] == ".":
                    paredes_adj = [
                        (dx, dy)
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= rx + dx < largura_m and 0 <= ry + dy < altura_m and grade[ry + dy][rx + dx] == "#"
                    ]
                    if paredes_adj and rng.random() < 0.14:
                        pdx, pdy = rng.choice(paredes_adj)
                        tx = rx + 0.5 + pdx * 0.36
                        ty = ry + 0.5 + pdy * 0.36
                        if not any(math.hypot(p["x"] - tx, p["y"] - ty) < 1.8 for p in lista_props):
                            lista_props.append({
                                "x": tx,
                                "y": ty,
                                "tipo": "TOCHA",
                                "solido": False,
                                "raio": 0.0,
                                "explosivo": False,
                                "vida": 20,
                                "tam": 0.82,
                                "ativo": True,
                            })

    specs = {
        "fabrica": [
            ("BARRIL_EXPLOSIVO", True, 0.07, True, 15, 0.62),
            ("CAIXA_METAL", True, 0.16, False, 25, 0.74),
            ("MESA", False, 0.0, False, 20, 0.72),
            ("TERMINAL", False, 0.0, False, 20, 0.70),
            ("TAMBOR_TOXICO", False, 0.0, False, 20, 0.70),
            ("DESTROCO", False, 0.0, False, 20, 0.68),
        ],
        "esgoto": [
            ("CANO_ESGOTO", False, 0.0, False, 22, 0.74),
            ("TAMBOR_TOXICO", False, 0.0, False, 20, 0.70),
            ("OSSADA", False, 0.0, False, 20, 0.70),
            ("COGUMELOS", False, 0.0, False, 20, 0.70),
            ("DESTROCO", False, 0.0, False, 20, 0.68),
            ("CAIXA_METAL", False, 0.0, False, 24, 0.70),
            ("BARRIL_EXPLOSIVO", True, 0.07, True, 15, 0.62),
        ],
        "caverna": [
            ("CRISTAL_CAVERNA", False, 0.0, False, 22, 0.78),
            ("COGUMELOS", False, 0.0, False, 20, 0.70),
            ("OSSADA", False, 0.0, False, 20, 0.70),
            ("TOCHA", False, 0.0, False, 15, 0.80),
            ("DESTROCO", False, 0.0, False, 25, 0.74),
            ("BARRIL_EXPLOSIVO", True, 0.07, True, 15, 0.62),
        ],
        "mansao": [
            ("ESTANTE", True, 0.18, False, 35, 0.85),
            ("MESA", True, 0.16, False, 30, 0.75),
            ("CANDELABRO", False, 0.0, False, 20, 0.70),
            ("ARMADURA", True, 0.16, False, 40, 0.88),
            ("CAIXA_METAL", False, 0.0, False, 22, 0.70),
        ],
        "inferno": [
            ("PILAR_OSSO", True, 0.16, False, 45, 0.88),
            ("OSSADA", False, 0.0, False, 20, 0.70),
            ("TOCHA", False, 0.0, False, 15, 0.78),
            ("CRISTAL_CAVERNA", False, 0.0, False, 24, 0.76),
            ("BARRIL_EXPLOSIVO", True, 0.07, True, 15, 0.64),
        ],
    }[estilo]

    qtd_props = min(len(livres) // 3, 28)
    for px, py in livres[:qtd_props]:
        if not pode_colocar(px, py):
            continue
        tipo, solido, raio, explosivo, vida, tam = rng.choice(specs)
        # só bloqueia o caminho em área aberta, nunca em corredor
        solido = solido and all(
            grade[int(py) + dy][int(px) + dx] in (".", "C")
            for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        lista_props.append({
            "x": px,
            "y": py,
            "tipo": tipo,
            "solido": solido,
            "raio": raio,
            "explosivo": explosivo,
            "vida": vida,
            "tam": tam,
            "ativo": True,
        })

    return lista_props


def _conectar_escadas_andares(lista_andares):
    """Cria escadas reais entre 2 andares na Fábrica e na Mansão."""
    if len(lista_andares) < 2:
        return
    a0, a1 = lista_andares[0], lista_andares[1]
    lado0, lado1 = len(a0["grade"]), len(a1["grade"])
    candidatos0 = [
        (rx, ry)
        for ry in range(2, lado0 - 2)
        for rx in range(2, lado0 - 2)
        if a0["grade"][ry][rx] == "." and math.hypot(rx + 0.5 - 2.5, ry + 0.5 - 2.5) > 4.0
    ]
    candidatos1 = [
        (rx, ry)
        for ry in range(2, lado1 - 2)
        for rx in range(2, lado1 - 2)
        if a1["grade"][ry][rx] == "."
    ]
    if not candidatos0 or not candidatos1:
        return

    ex0, ey0 = random.choice(candidatos0)
    ex1, ey1 = (ex0, ey0) if (ex0, ey0) in candidatos1 else random.choice(candidatos1)

    a0["grade"][ey0][ex0] = "S"
    a1["grade"][ey1][ex1] = "S"

    def vizinho_livre(grade, sx, sy):
        for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            nx, ny = sx + dx, sy + dy
            if 0 <= nx < len(grade[0]) and 0 <= ny < len(grade) and grade[ny][nx] == ".":
                return nx + 0.5, ny + 0.5
        return sx + 0.5, sy + 0.5

    saida1 = vizinho_livre(a1["grade"], ex1, ey1)
    saida0 = vizinho_livre(a0["grade"], ex0, ey0)

    a0["escadas"][(ex0, ey0)] = {
        "dir": "subir",
        "dest_andar": 1,
        "dest_pos": saida1,
    }
    a1["escadas"][(ex1, ey1)] = {
        "dir": "descer",
        "dest_andar": 0,
        "dest_pos": saida0,
    }


def _carregar_andar(idx):
    global andar_idx, mapa, portas, escadas, lampadas, luz_celula, props
    andar_idx = idx
    a = andares[andar_idx]
    mapa = a["mapa"]
    portas = a["portas"]
    escadas = a["escadas"]
    lampadas = a["lampadas"]
    luz_celula = a["luz_celula"]
    props = a["props"]


def _sincronizar_andar_atual():
    if andares and 0 <= andar_idx < len(andares):
        andares[andar_idx]["mapa"] = mapa
        andares[andar_idx]["portas"] = portas
        andares[andar_idx]["escadas"] = escadas
        andares[andar_idx]["lampadas"] = lampadas
        andares[andar_idx]["luz_celula"] = luz_celula
        andares[andar_idx]["props"] = props


def _total_monstros_fase():
    _sincronizar_andar_atual()
    return sum(len(a["monstros"]) for a in andares)


def _nova_fase():
    global x, y, angulo, lanterna_ligada, andares
    fase = j["fase"]
    info = _info_fase(fase)
    forca, itens, _ = DIFICULDADES[j["dificuldade"]]
    rng = random.Random(fase * 997 + hash(info["nome"]))

    qtd_andares = 2 if info["tem_escadas"] else 1
    andares = []
    for idx_a in range(qtd_andares):
        grade, salas, novas_portas, lista_lampadas, mapa_luz = _gerar_andar_unico(
            fase, info, idx_a, qtd_andares
        )
        props_a = _gerar_props_andar(grade, info["estilo"], rng)
        andares.append({
            "grade": grade,
            "mapa": ["".join(linha) for linha in grade],
            "salas": salas,
            "portas": novas_portas,
            "escadas": {},
            "lampadas": lista_lampadas,
            "luz_celula": mapa_luz,
            "props": props_a,
            "monstros": [],
            "itens": [],
            "tiros": [],
            "mortos": [],
            "portas_abrindo": set(),
            "rotas": {},
            "celula": None,
        })

    if qtd_andares >= 2:
        _conectar_escadas_andares(andares)
        for a in andares:
            a["mapa"] = ["".join(linha) for linha in a["grade"]]

    if info["estilo"] == "esgoto":
        x, y = 2.0, 2.5
    elif info["estilo"] == "rua":
        x, y = 3.5, 2.5
    else:
        x, y = 3.0, 3.0
    angulo = math.pi / 2 if info["estilo"] in ("esgoto", "rua") else 0.0
    lanterna_ligada = True if info["noite_rua"] else (False if info["estilo"] == "rua" else True)

    nomes = [n for n, t in TIPOS.items() if fase >= t[6] and n != "CHEFE"]
    qtd_total = max(5, int((5 + fase * 1.2) * (0.6 + forca * 0.45)))

    for idx_a, a in enumerate(andares):
        m_atual = a["mapa"]
        livres = [
            (i_c + 0.5, k_c + 0.5)
            for k_c, linha in enumerate(m_atual)
            for i_c, c in enumerate(linha)
            if c in (".", "C", "=") and not (idx_a == 0 and math.hypot(i_c + 0.5 - x, k_c + 0.5 - y) <= 4.0)
        ]
        if not livres:
            livres = [
                (i_c + 0.5, k_c + 0.5)
                for k_c, linha in enumerate(m_atual)
                for i_c, c in enumerate(linha)
                if c in (".", "C", "=")
            ]

        qtd_aqui = qtd_total // qtd_andares + (1 if idx_a < qtd_total % qtd_andares else 0)
        livres_ordenados = sorted(livres, key=lambda pt: pt[1])
        espaco = max(1, len(livres_ordenados) // max(1, qtd_aqui))
        for idx_m in range(qtd_aqui):
            if not livres_ordenados:
                break
            base_idx = min(len(livres_ordenados) - 1, idx_m * espaco + random.randint(0, max(0, espaco - 1)))
            tipo = random.choice(nomes)
            vida, vel, dano, _pts, cor, tam, _f, _emb = TIPOS[tipo]
            px, py = livres_ordenados[base_idx]
            a["monstros"].append(dict(
                tipo=tipo,
                x=px,
                y=py,
                vida=vida * forca * (1 + 0.1 * (fase - 1)),
                vel=vel * (0.82 + forca * 0.14) * (1 + 0.02 * (fase - 1)),
                dano=dano * forca * (1 + 0.05 * (fase - 1)),
                cor=cor,
                tam=tam * random.uniform(0.94, 1.12),
                espera=random.uniform(0.5, 1.4),
                flash=0,
                fogo=0,
                estado="dormindo",
                patrulha_ang=random.uniform(-math.pi, math.pi),
                patrulha_t=random.uniform(1.0, 2.5),
            ))

        for _ in range(max(2, int((4 + fase // 3) * itens / qtd_andares))):
            if not livres:
                break
            ix, iy = random.choice(livres)
            if random.random() < 0.42:
                a["itens"].append([ix, iy, "vida", 25])
            else:
                idx_arma = random.choice([i_w for i_w, ar in enumerate(ARMAS) if fase >= ar[1]])
                a["itens"].append([ix, iy, "municao", (idx_arma, RECARGA_ITEM[idx_arma])])

    if fase % 5 == 0:
        ultimo = andares[-1]
        m_u = ultimo["mapa"]
        livres_u = [
            (ic + 0.5, kc + 0.5)
            for kc, linha in enumerate(m_u)
            for ic, c in enumerate(linha)
            if c in (".", "C", "=") and kc > len(m_u) // 2
        ]
        cx_c, cy_c = livres_u[-1] if livres_u else (len(m_u[0]) - 2.5, len(m_u) - 3.5)
        vida_c = TIPOS["CHEFE"][0] * forca * (fase // 5)
        ultimo["monstros"].append(dict(
            tipo="CHEFE",
            x=cx_c,
            y=cy_c,
            vida=vida_c,
            maxima=vida_c,
            vel=0.95 + fase * 0.03,
            dano=22 * forca,
            cor=TIPOS["CHEFE"][4],
            tam=1.34,
            espera=2.0,
            poder=4.0,
            flash=0,
            fogo=0,
            estado="emboscada",
            patrulha_ang=0.0,
            patrulha_t=1.0,
        ))

    for i_w, arma in enumerate(ARMAS):
        if fase >= arma[1]:
            j["municao"][i_w] = max(j["municao"][i_w], int(arma[7] * (0.65 + itens * 0.35)))
        if arma[1] == fase:
            j["arma"] = i_w

    _carregar_andar(0)
    j.update(
        susto_monstro=None,
        susto_tempo=0.0,
        prox_emboscada=8.0,
        soco_tempo=0.0,
        esgoto_tick=0.0,
        msg_acao="",
        msg_tempo=0.0,
        aviso=2.5,
        tempo=0.0,
        tiro=0.0,
        dano=0.0,
        batida=0.0,
        giro=0.0,
        olhar=0,
    )


def _registrar_recorde_seguro(chave_jogo, pontos):
    nome_jog = _nome_jogador_ativo()
    params = inspect.signature(registrar_pontuacao).parameters
    if len(params) >= 3 and nome_jog:
        registrar_pontuacao(chave_jogo, pontos, nome_jog)
    else:
        registrar_pontuacao(chave_jogo, pontos)


def _salvar():
    if j and not j.get("salvo", False):
        j["salvo"] = True
        if j.get("pontos", 0) > 0 and not j.get("demo", False):
            _registrar_recorde_seguro("doom", int(j["pontos"]))


def _pontuar(valor):
    j["pontos"] += int(valor * DIFICULDADES[j["dificuldade"]][2])


def _acordar_monstro(m, rugir=True):
    if m["estado"] != "alerta":
        m["estado"] = "alerta"
        m["espera"] = min(m["espera"], 0.65)
        if rugir and random.random() < 0.35:
            _tocar("rugido")


def _alertar_por_som(raio):
    for m in andares[andar_idx]["monstros"]:
        if m["estado"] == "dormindo":
            d = math.hypot(m["x"] - x, m["y"] - y)
            if d <= raio and not caminho_bloqueado(x, y, m["x"], m["y"]):
                _acordar_monstro(m, rugir=True)


def _detonar_prop(prop):
    if not prop.get("ativo", True):
        return
    prop["ativo"] = False
    _tocar("estouro")
    px, py = prop["x"], prop["y"]
    for m in list(andares[andar_idx]["monstros"]):
        if math.hypot(m["x"] - px, m["y"] - py) < 1.85:
            _ferir(m, 75)
    for outro in props:
        if outro is not prop and outro.get("ativo", True) and outro.get("explosivo", False):
            if math.hypot(outro["x"] - px, outro["y"] - py) < 1.75:
                _detonar_prop(outro)


def _interagir_proximo():
    global x, y
    a_atual = andares[andar_idx]
    for dist in (0.7, 1.25, 1.85):
        px = int(x + math.cos(angulo) * dist)
        py = int(y + math.sin(angulo) * dist)
        if (px, py) in portas and portas[(px, py)] < 0.95:
            a_atual["portas_abrindo"].add((px, py))
            _tocar("porta")
            for m in a_atual["monstros"]:
                if math.hypot(m["x"] - (px + 0.5), m["y"] - (py + 0.5)) < 4.5:
                    _acordar_monstro(m, rugir=True)
            return True
        if (px, py) in escadas:
            info_esc = escadas[(px, py)]
            dest_a = info_esc["dest_andar"]
            nx, ny = info_esc["dest_pos"]
            direcao = info_esc["dir"].upper()
            _tocar("escada")
            _pontuar(25)
            _sincronizar_andar_atual()
            _carregar_andar(dest_a)
            x, y = nx, ny
            andares[andar_idx]["celula"] = None
            j["msg_acao"] = f"ESCADA ({direcao} -> ANDAR {andar_idx + 1}) +25 PTS"
            j["msg_tempo"] = 1.6
            return True
    return False


def _ferir(m, dano):
    m_lista = andares[andar_idx]["monstros"]
    m["vida"] -= dano
    m["flash"] = 0.1
    if m["vida"] > 0:
        _acordar_monstro(m, rugir=False)
    elif m in m_lista:
        m_lista.remove(m)
        andares[andar_idx]["mortos"].append([m, 0.5])
        j["kills"] += 1
        _pontuar(TIPOS[m["tipo"]][3])
        _tocar("morte")


def ataque_corpo_a_corpo():
    if j["soco_tempo"] > 0 or j["tiro"] > 0:
        return
    j["soco_tempo"] = 0.26
    j["tiro"] = 0.34
    _tocar("soco")
    _alertar_por_som(2.2)

    for prop in list(props):
        if prop.get("ativo", True):
            d_p = math.hypot(prop["x"] - x, prop["y"] - y)
            dif_p = abs(normalizar_angulo(math.atan2(prop["y"] - y, prop["x"] - x) - angulo))
            if d_p < 1.8 and dif_p < 0.55 and not caminho_bloqueado(x, y, prop["x"], prop["y"]):
                prop["vida"] -= 24
                if prop["vida"] <= 0:
                    if prop.get("explosivo", False):
                        _detonar_prop(prop)
                    else:
                        prop["ativo"] = False

    for m in list(andares[andar_idx]["monstros"]):
        d = math.hypot(m["x"] - x, m["y"] - y)
        dif = abs(normalizar_angulo(math.atan2(m["y"] - y, m["x"] - x) - angulo))
        if d < 1.85 and dif < 0.45 and not caminho_bloqueado(x, y, m["x"], m["y"]):
            empurrao_x = m["x"] + math.cos(angulo) * 0.25
            empurrao_y = m["y"] + math.sin(angulo) * 0.25
            if caminho_livre(empurrao_x, m["y"], 0.18):
                m["x"] = empurrao_x
            if caminho_livre(m["x"], empurrao_y, 0.18):
                m["y"] = empurrao_y
            _ferir(m, 24)


def _estourar_lampada(lamp):
    if lamp["estourada"] or not lamp.get("pode_estourar", False):
        return
    lamp["estourada"] = True
    lamp["estouro_flash"] = 0.25
    _tocar("estouro")


def disparar():
    n = j["arma"]
    _, _, dano, intervalo, alcance, cone, todos, _, raio_som = ARMAS[n]
    if j["tiro"] > 0:
        return
    if j["municao"][n] <= 0:
        ataque_corpo_a_corpo()
        j["msg_acao"] = "SEM BALAS - CORPO A CORPO!"
        j["msg_tempo"] = 1.0
        return
    j["tiro"] = intervalo
    j["municao"][n] -= 1
    _tocar(n)
    _alertar_por_som(raio_som)

    for lamp in lampadas:
        if lamp["estourada"]:
            continue
        d_l = math.hypot(lamp["x"] - x, lamp["y"] - y)
        dif_l = abs(normalizar_angulo(math.atan2(lamp["y"] - y, lamp["x"] - x) - angulo))
        if d_l < alcance and dif_l < cone + 0.16 and not caminho_bloqueado(x, y, lamp["x"], lamp["y"]):
            if lamp.get("pode_estourar", False) and random.random() < (0.20 if todos else 0.10):
                _estourar_lampada(lamp)

    for prop in list(props):
        if prop.get("ativo", True):
            d_p = math.hypot(prop["x"] - x, prop["y"] - y)
            dif_p = abs(normalizar_angulo(math.atan2(prop["y"] - y, prop["x"] - x) - angulo))
            # acerta só se a mira estiver sobre o desenho do objeto
            largura_alvo = min(0.18, 0.09 / max(0.4, d_p)) + (cone * 0.25 if todos else 0)
            if d_p < alcance and dif_p < largura_alvo and not caminho_bloqueado(x, y, prop["x"], prop["y"]):
                prop["vida"] -= dano
                if prop["vida"] <= 0:
                    if prop.get("explosivo", False):
                        _detonar_prop(prop)
                    else:
                        prop["ativo"] = False

    alvos = []
    for m in andares[andar_idx]["monstros"]:
        d = math.hypot(m["x"] - x, m["y"] - y)
        dif = abs(normalizar_angulo(math.atan2(m["y"] - y, m["x"] - x) - angulo))
        folga = (0.25 if cfg["mira"] else 0.12) * m["tam"] / max(d, 0.5)
        if d < alcance and dif < cone + folga and not caminho_bloqueado(x, y, m["x"], m["y"]):
            alvos.append((d, id(m), m))
    alvos.sort()
    for d, _, m in alvos if todos else alvos[:1]:
        if n == 3:
            m["fogo"] = 2.0
        _ferir(m, dano * (1 - 0.55 * d / alcance) if n == 1 else dano)


def _rotas():
    a_atual = andares[andar_idx]
    inicio = (int(x), int(y))
    if inicio == a_atual["celula"]:
        return
    a_atual["celula"], dist, fila = inicio, {inicio: 0}, [inicio]
    for cx, cy in fila:
        for p in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if p not in dist and not _celula_rota_bloqueada(*p) and dist[(cx, cy)] < 26:
                dist[p] = dist[(cx, cy)] + 1
                fila.append(p)
    a_atual["rotas"] = dist


def _levar_dano(valor):
    j["vida"] -= valor
    j["dano"] = 0.3
    _tocar("dano")


def _poder_chefe(m, d, dt):
    m["poder"] -= dt
    if m["poder"] > 0:
        return
    m["poder"] = 4.0
    nivel = j["fase"] // 5
    _tocar("rugido")
    m_lista = andares[andar_idx]["monstros"]
    if nivel in (1, 4) and len(m_lista) < 14:
        for _ in range(2):
            m_lista.append(dict(
                tipo="ZUMBI",
                x=m["x"],
                y=m["y"],
                vida=30 + j["fase"] * 3,
                vel=1.5,
                dano=m["dano"] / 2,
                cor=TIPOS["ZUMBI"][4],
                tam=0.8,
                espera=1.0,
                flash=0,
                fogo=0,
                estado="alerta",
                patrulha_ang=0.0,
                patrulha_t=1.0,
            ))
    if nivel in (2, 4):
        centro = math.atan2(y - m["y"], x - m["x"])
        for a in (-0.35, 0, 0.35):
            andares[andar_idx]["tiros"].append([
                m["x"],
                m["y"],
                math.cos(centro + a) * 3.5,
                math.sin(centro + a) * 3.5,
                m["dano"] * 0.7,
            ])
    if nivel >= 3:
        m["vel"] = 2.6 if m["vel"] < 2 else 1.4


def atualizar(dt):
    global x, y, angulo, tela_jogo
    for chave in ("tiro", "dano", "batida", "aviso", "prox_emboscada", "soco_tempo", "msg_tempo", "esgoto_tick"):
        j[chave] -= dt
    if j["aviso"] > 0:
        return

    a_atual = andares[andar_idx]

    for lamp in lampadas:
        if lamp["estouro_flash"] > 0:
            lamp["estouro_flash"] -= dt
        if lamp["estourada"]:
            continue
        lamp["vida_lamp"] -= dt * (1.8 if lamp["pisca"] else 0.45)
        if lamp["vida_lamp"] <= 0:
            _estourar_lampada(lamp)

    for pos in list(a_atual["portas_abrindo"]):
        portas[pos] = min(1.0, portas[pos] + dt * 1.9)
        if portas[pos] >= 1.0:
            a_atual["portas_abrindo"].remove(pos)
            a_atual["celula"] = None

    if j["susto_tempo"] > 0:
        j["susto_tempo"] -= dt
        if j["susto_tempo"] <= 0:
            j["susto_monstro"] = None

    j["tempo"] += dt
    t = pygame.key.get_pressed()
    giro = t[pygame.K_RIGHT] - t[pygame.K_LEFT]
    j["giro"] = min(1, j["giro"] + dt * 3) if giro else 0.3
    angulo = normalizar_angulo(angulo + giro * j["giro"] * (1.2 + cfg["sens"] * 0.35) * dt)
    j["olhar"] = max(-160, min(160, j["olhar"] + (t[pygame.K_UP] - t[pygame.K_DOWN]) * 420 * dt))
    frente, lado = t[pygame.K_w] - t[pygame.K_s], t[pygame.K_d] - t[pygame.K_a]
    passo = 3.2 * dt / (1.41 if frente and lado else 1)
    dx = (math.cos(angulo) * frente - math.sin(angulo) * lado) * passo
    dy = (math.sin(angulo) * frente + math.cos(angulo) * lado) * passo
    if caminho_livre(x + dx, y, 0.18):
        x += dx
    if caminho_livre(x, y + dy, 0.18):
        y += dy

    cx_p, cy_p = int(x), int(y)
    if 0 <= cy_p < len(mapa) and 0 <= cx_p < len(mapa[cy_p]) and mapa[cy_p][cx_p] == "~":
        if j["esgoto_tick"] <= 0:
            j["esgoto_tick"] = 0.65
            _levar_dano(8)
            j["msg_acao"] = "NO ESGOTO! USE AS PONTES!"
            j["msg_tempo"] = 0.8

    if t[pygame.K_SPACE]:
        disparar()
    _rotas()

    perto = 99
    for m in list(a_atual["monstros"]):
        d = math.hypot(x - m["x"], y - m["y"])
        m["espera"] -= dt
        m["flash"] -= dt
        if m["fogo"] > 0:
            m["fogo"] -= dt
            _ferir(m, 14 * dt)
            if m not in a_atual["monstros"]:
                continue

        ve = d < 6.2 and not caminho_bloqueado(m["x"], m["y"], x, y)
        if m["estado"] in ("emboscada", "dormindo") and ve and d < 4.6:
            _acordar_monstro(m, rugir=True)

        if m["estado"] != "alerta":
            if m["estado"] == "dormindo":
                m["patrulha_t"] -= dt
                if m["patrulha_t"] <= 0:
                    m["patrulha_t"] = random.uniform(1.4, 3.0)
                    m["patrulha_ang"] = random.uniform(-math.pi, math.pi)
                nx = m["x"] + math.cos(m["patrulha_ang"]) * m["vel"] * 0.18 * dt
                ny = m["y"] + math.sin(m["patrulha_ang"]) * m["vel"] * 0.18 * dt
                if caminho_livre(nx, m["y"], 0.18):
                    m["x"] = nx
                else:
                    m["patrulha_ang"] = normalizar_angulo(m["patrulha_ang"] + math.pi / 2)
                if caminho_livre(m["x"], ny, 0.18):
                    m["y"] = ny
                else:
                    m["patrulha_ang"] = normalizar_angulo(m["patrulha_ang"] - math.pi / 2)
            continue

        perto = min(perto, d)

        ang_monstro = math.atan2(m["y"] - y, m["x"] - x)
        fora_visao = abs(normalizar_angulo(ang_monstro - angulo)) > FOV * 0.68
        if cfg["sustos"] and fora_visao and d < 1.15 and j["prox_emboscada"] <= 0 and ve:
            j["susto_monstro"] = m["tipo"]
            j["susto_tempo"] = 0.45
            j["prox_emboscada"] = 22.0
            m["espera"] = max(m["espera"], 0.55)
            _tocar("grito")

        alvo = (x, y)
        if not ve:
            cel = (int(m["x"]), int(m["y"]))
            vizinhas = [
                p for p in (cel, (cel[0] + 1, cel[1]), (cel[0] - 1, cel[1]),
                            (cel[0], cel[1] + 1), (cel[0], cel[1] - 1))
                if p in a_atual["rotas"]
            ]
            if not vizinhas:
                continue
            melhor = min(vizinhas, key=a_atual["rotas"].get)
            alvo = (melhor[0] + 0.5, melhor[1] + 0.5)
        if m["tipo"] == "CHEFE" and ve:
            _poder_chefe(m, d, dt)
        atira = m["tipo"] in ("ATIRADOR", "SOLDADO", "OLHO", "DRONE", "JATO", "MENTE") and ve
        if d > (4 if atira else 0.5):
            ax, ay = alvo[0] - m["x"], alvo[1] - m["y"]
            norma = math.hypot(ax, ay) or 1
            nx = m["x"] + ax / norma * m["vel"] * dt
            ny = m["y"] + ay / norma * m["vel"] * dt
            if caminho_livre(nx, m["y"], 0.18):
                m["x"] = nx
            if caminho_livre(m["x"], ny, 0.18):
                m["y"] = ny
        if atira and m["espera"] <= 0:
            m["espera"] = 2.0
            a_atual["tiros"].append([m["x"], m["y"], (x - m["x"]) / d * 4, (y - m["y"]) / d * 4, m["dano"]])
        elif d < 0.65 and m["espera"] <= 0:
            m["espera"] = 0.9
            _levar_dano(m["dano"])
            if m["tipo"] == "BOMBA":
                a_atual["monstros"].remove(m)

    for tiro in list(a_atual["tiros"]):
        tiro[0] += tiro[2] * dt
        tiro[1] += tiro[3] * dt
        acertou = math.hypot(tiro[0] - x, tiro[1] - y) < 0.35
        if acertou:
            _levar_dano(tiro[4])
        if acertou or _celula_estrutural_bloqueada(int(tiro[0]), int(tiro[1])):
            a_atual["tiros"].remove(tiro)

    for item in list(a_atual["itens"]):
        if math.hypot(item[0] - x, item[1] - y) < 0.55:
            if item[2] == "vida":
                j["vida"] = min(100, j["vida"] + item[3])
                j["msg_acao"] = f"+{item[3]} VIDA"
            else:
                idx_a, qtd = item[3]
                j["municao"][idx_a] = min(ARMAS[idx_a][7] * 2, j["municao"][idx_a] + qtd)
                j["msg_acao"] = f"+{qtd} BALAS ({ARMAS[idx_a][0]})"
            j["msg_tempo"] = 1.3
            a_atual["itens"].remove(item)
            _tocar("item")

    if perto < 4.5 and j["batida"] <= 0:
        _tocar("coracao")
        j["batida"] = 0.35 + perto * 0.16
    if random.random() < dt / 15:
        _tocar("rugido")

    if j["vida"] <= 0:
        j["vida"], tela_jogo = 0, "morte"
    elif _total_monstros_fase() == 0:
        _pontuar(100 * j["fase"] + j["vida"] + max(0, 120 - j["tempo"]))
        if j["fase"] >= TOTAL_FASES:
            tela_jogo = "vitoria"
        else:
            j["fase"] += 1
            j["vida"] = min(100, j["vida"] + 30)
            _nova_fase()

    if tela_jogo != "jogo":
        _salvar()
        _ambiente(False)


# ---------------- CONTROLES ----------------
def tratar_evento(evento):
    global tela_jogo, cursor, voltar, fase_inicial, lanterna_ligada
    if evento.type == pygame.QUIT:
        _salvar()
        _ambiente(False)
        return
    if evento.type != pygame.KEYDOWN:
        return
    k = evento.key
    enter = k in (pygame.K_RETURN, pygame.K_KP_ENTER)
    sobe_desce = (k in (pygame.K_DOWN, pygame.K_s)) - (k in (pygame.K_UP, pygame.K_w))
    lados = (k in (pygame.K_RIGHT, pygame.K_d)) - (k in (pygame.K_LEFT, pygame.K_a))
    if k == pygame.K_ESCAPE:
        if tela_jogo == "jogo":
            tela_jogo, cursor = "pausa", 0
            _ambiente(False)
        elif tela_jogo == "pausa":
            _salvar()
            _ambiente(False)
            tela_jogo, cursor = "menu", 0
        elif tela_jogo == "opcoes":
            tela_jogo, cursor = voltar, 0
        else:
            _salvar()
            _ambiente(False)
            tela_jogo, cursor = "menu", 0
    elif tela_jogo in ("menu", "pausa"):
        cursor = (cursor + sobe_desce) % (3 if tela_jogo == "menu" else 2)
        if tela_jogo == "menu" and cursor == 2:
            fase_inicial = (fase_inicial - 1 + lados) % TOTAL_FASES + 1
        if k == pygame.K_p and tela_jogo == "pausa":
            tela_jogo = "jogo"
            _ambiente(True)
        elif enter and cursor == 1:
            voltar, tela_jogo, cursor = tela_jogo, "opcoes", 0
        elif enter and tela_jogo == "pausa":
            tela_jogo = "jogo"
            _ambiente(True)
        elif enter:
            _nova_partida()
    elif tela_jogo == "opcoes":
        total = len(OPCOES) - (voltar == "pausa")
        cursor = (cursor + sobe_desce) % total
        if lados:
            chave, _, valores = OPCOES[cursor]
            lista = list(valores)
            cfg[chave] = lista[(lista.index(cfg[chave]) + lados) % len(lista)]
        if enter or k == pygame.K_BACKSPACE:
            dados = carregar_dados()
            dados.setdefault("configuracoes", {})["doom"] = cfg
            salvar_dados(dados)
            tela_jogo, cursor = voltar, 0
    elif tela_jogo == "jogo":
        if k == pygame.K_p:
            tela_jogo, cursor = "pausa", 0
            _ambiente(False)
        elif k == pygame.K_e:
            _interagir_proximo()
        elif k in (pygame.K_f, pygame.K_v):
            ataque_corpo_a_corpo()
        elif k == pygame.K_l:
            lanterna_ligada = not lanterna_ligada
            j["msg_acao"] = "LANTERNA LIGADA" if lanterna_ligada else "LANTERNA DESLIGADA"
            j["msg_tempo"] = 0.9
        elif k == pygame.K_r:
            _salvar()
            _nova_partida()
        elif pygame.K_1 <= k <= pygame.K_5 and j["fase"] >= ARMAS[k - pygame.K_1][1]:
            j["arma"] = k - pygame.K_1
        elif k == pygame.K_SPACE and j["aviso"] <= 0:
            disparar()
    elif k == pygame.K_r or enter:
        iniciar()


def _nova_partida():
    global tela_jogo
    j.update(
        vida=100.0,
        kills=0,
        pontos=0,
        arma=0,
        fase=fase_inicial,
        salvo=False,
        demo=fase_inicial > 1,
        recorde=carregar_recorde("doom"),
        municao=[a[7] for a in ARMAS],
        dificuldade=cfg["dificuldade"],
    )
    tela_jogo = "jogo"
    _ambiente(True)
    _nova_fase()


def iniciar():
    global tela_jogo, cursor
    salvo = carregar_dados().get("configuracoes", {}).get("doom", {})
    cfg.update(PADRAO)
    cfg.update(salvo)
    _criar_sons()
    _ambiente(False)
    j.clear()
    tela_jogo, cursor = "menu", 0


# ---------------- SPRITES E DESENHO ----------------
ORDEM_SPRITES = [
    "OLHO", "BESTA", "TANQUE", "ZUMBI", "BOMBA", "CEIFADOR",
    "SOLDADO", "ESCUDEIRO", "DRONE", "CEREBRO", "GARGULA",
    "ATIRADOR", "FANTASMA", "CORREDOR", "CHEFE", "JATO", "MENTE",
]
VOADORES = ("OLHO", "BOMBA", "FANTASMA", "JATO")


def _sprites_imagem(tipo):
    try:
        caminho = __file__.replace("\\", "/").rsplit("/", 2)[0]
        folha = pygame.image.load(caminho + "/assets/imagens/monstros.png").convert_alpha()
        parado = folha.subsurface((ORDEM_SPRITES.index(tipo) * 128, 0, 128, 128)).copy()
        passo = pygame.Surface((128, 128), pygame.SRCALPHA)
        passo.blit(parado, (0, -3))
        return [parado, passo]
    except Exception:
        cor = TIPOS.get(tipo, (180, 60, 60))[4]
        parado = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.rect(parado, cor, (12, 10, 40, 44), border_radius=6)
        passo = parado.copy()
        return [parado, passo]


def _mascara_lanterna(largura, altura, ativa, info):
    """Máscara de visão com lâmpadas e lanterna."""
    if info["estilo"] == "rua" and not info["noite_rua"] and not lanterna_ligada:
        return pygame.Surface((largura, altura), pygame.SRCALPHA)
    img = pygame.Surface((100, 70), pygame.SRCALPHA)
    if info["noite_rua"]:
        raio = 0.25 if ativa else 0.05
        centro = 0 if ativa else 155
        borda = 242 if ativa else 252
    elif info["estilo"] == "rua" and not info["noite_rua"]:
        raio = 0.58
        centro = 0
        borda = 45
    else:
        raio = 0.36 if ativa else 0.08
        centro = 0 if ativa else 135
        borda = 228 if ativa else 248

    for a in range(100):
        for b in range(70):
            d = math.hypot((a - 50) / 50, (b - 35) / 35)
            p = max(0.0, min(1.0, (d - raio) * 1.7))
            img.set_at((a, b), (0, 0, 0, int(centro + (borda - centro) * p)))
    return pygame.transform.smoothscale(img, (largura, altura))


def _preparar(largura, altura):
    info = _info_fase(j["fase"])
    comp_corredor = len(mapa)
    chave = (info["nome"], largura, altura, lanterna_ligada, comp_corredor)
    if _graficos.get("chave") != chave:
        parede_img = _textura_cenario(info["estilo"], j["fase"])
        sprites = {}
        for tipo in TIPOS:
            sprites[tipo] = _sprites_imagem(tipo)
            if tipo == "FANTASMA":
                for img in sprites[tipo]:
                    img.fill((255, 255, 255, 135), special_flags=pygame.BLEND_RGBA_MULT)

        novos = ("TAMBOR_TOXICO", "OSSADA", "COGUMELOS", "CANDELABRO", "TERMINAL")
        props_imgs = {nome_p: _prop_img(nome_p) for nome_p in (*SPRITES_PROPS, *novos)}
        teto, chao, piso_grade = _fundo(info, largura, altura * 2, comp_corredor)
        armas_imgs = [
            pygame.transform.scale(_pixel_art(grade_a, PALETA_BASE), (176, 132))
            for grade_a in SPRITES_ARMAS
        ]

        _graficos.update(
            chave=chave,
            info=info,
            comp_corredor=comp_corredor,
            parede=_sombras(parede_img),
            porta=_sombras(_textura_porta()),
            escada=_sombras(_textura_escada()),
            sprites=sprites,
            props_imgs=props_imgs,
            teto=teto,
            chao=chao,
            piso_grade=piso_grade,
            lanterna=_mascara_lanterna(largura, altura, lanterna_ligada, info),
            armas=armas_imgs,
        )
    return _graficos


def _estado_lampada(lamp, agora):
    if lamp["estourada"]:
        return False, 0.0
    if lamp["pisca"] and cfg["luzes"]:
        onda = math.sin(agora * 21.0 + lamp["fase_luz"]) * math.cos(agora * 8.1 + lamp["fase_luz"])
        if onda > 0.35:
            return False, 0.0
        return True, 0.72
    return True, 1.0


def _iluminacao_em(wx, wy, cel, agora, info):
    if info["estilo"] == "rua" and not info["noite_rua"]:
        return 0, (255, 255, 255), True
    idx = luz_celula.get(cel)
    cor_base = info["cor_lamp"]
    if idx is None or idx >= len(lampadas):
        return (6 if info["noite_rua"] else 4), cor_base, False
    lamp = lampadas[idx]
    ligada, brilho = _estado_lampada(lamp, agora)
    if not ligada:
        return 8, (75, 70, 75), False
    dist_lamp = math.hypot(wx - lamp["x"], wy - lamp["y"])
    rel = dist_lamp / max(1.0, lamp["raio"])
    sombra_extra = max(0, min(8, int((rel - 0.28) * 4.2 + (1.0 - brilho) * 4)))
    cor_luz = (
        min(255, int(cor_base[0] * (0.50 + 0.50 * brilho))),
        min(255, int(cor_base[1] * (0.50 + 0.50 * brilho))),
        min(255, int(cor_base[2] * (0.50 + 0.50 * brilho))),
    )
    return sombra_extra, cor_luz, True


def _animar(img, tipo, dado, w, h, agora):
    if tipo not in ("monstro", "morto"):
        return pygame.transform.scale(img, (w, h))
    if tipo == "morto":
        m, resta = dado
        p = 1 - max(0.0, resta) * 2
        sprite = pygame.transform.scale(img, (max(2, int(w * (1 + p))), max(2, h)))
        s = random.Random(id(m))
        for _ in range(25):
            sprite.fill(
                (170, 20, 30, 255),
                (s.randrange(sprite.get_width()), int(s.random() * h * (1 - p / 2)), 5, 5),
            )
        return sprite
    m = dado
    fase_a = agora * 9 + m["tam"] * 40
    alerta = m.get("estado") == "alerta"
    fx, fy, giro = 1.0, 1.0, 0.0
    if alerta:
        giro = math.sin(fase_a) * 5
        fy += abs(math.cos(fase_a)) * 0.05
    else:
        fy += math.sin(fase_a / 4) * 0.025
    if m["flash"] > 0:
        giro, fy = random.uniform(-9, 9), 0.92
    sprite = pygame.transform.scale(img, (max(2, int(w * fx)), max(2, int(h * fy))))
    if giro:
        sprite = pygame.transform.rotate(sprite, giro)
    if m["tipo"] == "FANTASMA":
        sprite.set_alpha(int(150 + 90 * math.sin(agora * 2)))
    return sprite


def _desenhar_prop_3d(tela, g, prop, z, horizonte, largura, altura, agora, info):
    dx, dy = prop["x"] - x, prop["y"] - y
    dist = max(0.35, math.hypot(dx, dy))
    dif = normalizar_angulo(math.atan2(dy, dx) - angulo)
    if abs(dif) > FOV / 2 + 0.25 or caminho_bloqueado(x, y, prop["x"], prop["y"]):
        return
    base_img = g["props_imgs"].get(prop["tipo"])
    if base_img is None:
        return
    base_h = altura / dist
    escala = prop["tam"] * (0.95 if prop["tipo"] in ("ARMADURA", "PILAR_OSSO", "ESTANTE") else 0.72)
    h = max(8, min(950, int(base_h * escala)))
    w = max(8, min(950, int(h * base_img.get_width() / max(1, base_img.get_height()))))
    sprite = pygame.transform.scale(base_img, (w, h))

    sombra_sala, cor_sala, lamp_on = _iluminacao_em(prop["x"], prop["y"], (int(prop["x"]), int(prop["y"])), agora, info)
    mult = max(55, 255 - sombra_sala * 20)
    if lamp_on:
        mult_rgb = tuple(max(55, min(255, int(mult * (0.55 + 0.45 * c / 255)))) for c in cor_sala)
    else:
        mult_rgb = (mult, mult, mult)
    sprite.fill(mult_rgb, special_flags=pygame.BLEND_RGB_MULT)

    esq = int(largura / 2 + dif / FOV * largura) - w // 2
    topo = horizonte + int(base_h / 2) - h
    for i_c in range(0, w, 3):
        c = (esq + i_c) // 3
        if 0 <= c < len(z) and dist < z[c]:
            tela.blit(sprite, (esq + i_c, topo), (i_c, 0, min(3, w - i_c), h))


def _mundo(tela, g, largura, altura, agora):
    info = g["info"]
    comp_corredor = g["comp_corredor"]
    horizonte = max(60, min(altura - 60, altura // 2 + int(j["olhar"])))
    teto, chao = g["teto"], g["chao"]
    giro = int(angulo / FOV * largura) % largura
    for desloc in (-giro, largura - giro):
        tela.blit(teto, (desloc, horizonte - altura))
    alt_chao = max(1, altura - horizonte)
    _render_chao_perspectiva(chao, g["piso_grade"], largura, alt_chao, horizonte, info, comp_corredor)
    tela.blit(chao, (0, horizonte))

    z = []
    for coluna in range(0, largura, 3):
        ang = angulo - FOV / 2 + FOV * coluna / largura
        dist, u, lado, tipo_hit, cel = lancar_raio(ang)
        dist_corr = max(0.05, dist * math.cos(ang - angulo))
        z.append(dist_corr)
        h = int(altura / dist_corr)
        corte = max(0, int((h - 2 * altura) / 2 * TEX / h))
        linhas = max(1, TEX - 2 * corte)
        destino = max(1, linhas * h // TEX)

        hit_x = x + math.cos(ang) * dist
        hit_y = y + math.sin(ang) * dist
        sombra_sala, cor_sala, lamp_on = _iluminacao_em(hit_x, hit_y, cel, agora, info)
        idx_sombra = min(NIVEIS - 1, int(dist_corr * 0.72) + lado + sombra_sala)

        if tipo_hit == "porta":
            banco = g["porta"]
        elif tipo_hit == "escada":
            banco = g["escada"]
        else:
            banco = g["parede"]

        u_idx = max(0, min(TEX - 1, int(u * TEX)))
        faixa = banco[idx_sombra].subsurface((u_idx, corte, 1, linhas)).copy()
        if lamp_on:
            tinta_l = tuple(min(255, int(65 + c * 0.65)) for c in cor_sala)
            faixa.fill(tinta_l, special_flags=pygame.BLEND_RGB_MULT)
        tela.blit(pygame.transform.scale(faixa, (3, destino)), (coluna, horizonte - destino // 2))

    for prop in props:
        if prop.get("ativo", True):
            _desenhar_prop_3d(tela, g, prop, z, horizonte, largura, altura, agora, info)

    a_atual = andares[andar_idx]
    objetos = [(m["x"], m["y"], "monstro", m) for m in a_atual["monstros"]]
    objetos += [(m["x"], m["y"], "morto", (m, t)) for m, t in a_atual["mortos"]]
    objetos += [(i[0], i[1], "item", i) for i in a_atual["itens"]]
    objetos += [(t[0], t[1], "bola", None) for t in a_atual["tiros"]]
    objetos.sort(key=lambda o: -math.dist(o[:2], (x, y)))

    for ox, oy, tipo, dado in objetos:
        dist = max(0.3, math.hypot(ox - x, oy - y))
        dif = normalizar_angulo(math.atan2(oy - y, ox - x) - angulo)
        if abs(dif) > FOV / 2 + 0.3:
            continue
        base = altura / dist
        if tipo in ("monstro", "morto"):
            m = dado if tipo == "monstro" else dado[0]
            queda = 1 if tipo == "monstro" else max(0.1, dado[1] * 2)
            w, h = int(base * 0.9 * m["tam"]), int(base * 0.9 * m["tam"] * queda)
            passo_anim = int(agora * (7 if m["estado"] == "alerta" else 3) + m["tam"] * 50) % 2
            img = g["sprites"][m["tipo"]][passo_anim]
        elif tipo == "item":
            _, _, cat, info_item = dado
            w = h = int(base * (0.24 if cat == "vida" else 0.28))
            img = pygame.Surface((12, 12), pygame.SRCALPHA)
            if cat == "vida":
                img.fill((240, 240, 245))
                img.fill((225, 35, 55), (5, 2, 2, 8))
                img.fill((225, 35, 55), (2, 5, 8, 2))
            else:
                idx_a, _ = info_item
                cor_cx = [(230, 185, 55), (210, 65, 55), (90, 165, 235), (235, 115, 40), (95, 230, 245)][idx_a]
                img.fill((45, 50, 62))
                img.fill(cor_cx, (2, 3, 8, 6))
                img.fill((250, 240, 180), (4, 5, 4, 2))
        else:
            w = h = int(base * 0.13)
            img = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(img, (255, 155, 35), (4, 4), 4)

        w, h = min(w, 1200), min(h, 1600)
        if w < 2 or h < 2:
            continue
        sprite = _animar(img, tipo, dado, w, h, agora)
        w, h = sprite.get_size()

        esq = int(largura / 2 + dif / FOV * largura) - w // 2
        topo = horizonte - h // 2 if tipo == "bola" else horizonte + int(base / 2) - h
        if tipo == "monstro" and m["tipo"] in VOADORES:
            topo -= int(base * (0.1 + 0.03 * math.sin(agora * 4)))
        for i_c in range(0, w, 3):
            c = (esq + i_c) // 3
            if 0 <= c < len(z) and dist < z[c]:
                tela.blit(sprite, (esq + i_c, topo), (i_c, 0, 3, h))


def _interacao_na_frente():
    for dist in (0.7, 1.25, 1.85):
        px = int(x + math.cos(angulo) * dist)
        py = int(y + math.sin(angulo) * dist)
        if (px, py) in portas and portas[(px, py)] < 0.72:
            return "APERTE [E] PARA ABRIR PORTA"
        if (px, py) in escadas:
            info_esc = escadas[(px, py)]
            direcao = info_esc["dir"].upper()
            dest = info_esc["dest_andar"] + 1
            return f"APERTE [E] PARA {direcao} (ANDAR {dest})"
    return ""


def _hud(tela, g, fontes, largura, altura, agora):
    _, _, pequena = fontes
    cx, base, n = largura // 2, altura - 34, j["arma"]

    if j["soco_tempo"] > 0:
        punho_x = cx + int(math.sin(j["soco_tempo"] * 25) * 18)
        punho_y = base - 155 - int((0.26 - j["soco_tempo"]) * 240)
        pygame.draw.rect(tela, (214, 160, 118), (punho_x - 34, punho_y, 68, 64), border_radius=8)
        pygame.draw.rect(tela, (40, 22, 16), (punho_x - 34, punho_y, 68, 64), 3, border_radius=8)
    else:
        atirando = j["tiro"] > ARMAS[n][3] - 0.07
        if atirando:
            cor = [(255, 220, 60), (255, 160, 40), (255, 240, 150), (255, 100, 20), (80, 230, 255)][n]
            for r in ((90 if n == 3 else 36), 18):
                pygame.draw.circle(tela, cor if r > 18 else (255, 255, 230), (cx, base - 140), r)
        topo = base - 132 + (12 if atirando else 0)
        tela.blit(g["armas"][n], (cx - 88, topo))

    aviso_interacao = _interacao_na_frente()
    if aviso_interacao:
        escrever_central(tela, aviso_interacao, pequena, (255, 220, 80), cx, altura // 2 + 42)
    elif j["msg_tempo"] > 0 and j["msg_acao"]:
        escrever_central(tela, j["msg_acao"], pequena, (255, 215, 85), cx, altura // 2 + 68)

    tela.fill((8, 9, 25), (0, 0, largura, 35))
    tela.fill((8, 9, 25), (0, base, largura, 34))
    vida = int(j["vida"])
    cor = (70, 230, 90) if vida > 60 else (255, 200, 40) if vida > 30 else (255, 55, 65)
    for painel in (pygame.Rect(cx + 110, base - 64, 232, 56), pygame.Rect(cx - 342, base - 64, 232, 56)):
        tela.fill((12, 12, 28), painel)
        pygame.draw.rect(tela, cor, painel, 3)
    escrever_central(tela, f"VIDA {vida}", pequena, (255, 255, 255), cx + 226, base - 46)
    for i in range(10):
        tela.fill(cor if vida > i * 10 else (55, 55, 70), (cx + 120 + i * 21, base - 30, 18, 12))

    balas = j["municao"][n]
    cor_balas = (255, 220, 80) if balas > 10 else (255, 85, 85)
    escrever_central(tela, f"{n + 1} {ARMAS[n][0]}", pequena, (40, 220, 255), cx - 226, base - 46)
    escrever_central(tela, f"BALAS {balas}", pequena, cor_balas, cx - 226, base - 22)

    m_andar = len(andares[andar_idx]["monstros"])
    m_total = _total_monstros_fase()
    info_andar = f"A{andar_idx + 1}/{len(andares)}" if len(andares) > 1 else "A1/1"
    escrever_central(
        tela,
        f"FASE {j['fase']}/{TOTAL_FASES} ({info_andar})  PONTOS {j['pontos']}  MONSTROS {m_andar}/{m_total}"
        + ("  DEMO" if j["demo"] else ""),
        pequena,
        (40, 220, 255),
        cx,
        18,
    )
    escrever_central(
        tela,
        "WASD: ANDAR  SETAS: CAMERA  ESPACO: TIRO  F: SOCO  E: USAR  L: LANTERNA  1-5: ARMA  P: PAUSA",
        pequena,
        (180, 190, 210),
        cx,
        altura - 17,
    )

    if cfg["mapa"] and j["dificuldade"] != "PESADELO":
        for k, linha in enumerate(mapa):
            for i, c in enumerate(linha):
                if math.hypot(i - x, k - y) < 8:
                    if c in (".", "C"):
                        tela.fill((120, 125, 150), (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "~":
                        tela.fill((55, 155, 65), (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "=":
                        tela.fill((175, 130, 75), (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "D":
                        cor_p = (80, 200, 120) if portas.get((i, k), 0) >= 0.72 else (230, 175, 45)
                        tela.fill(cor_p, (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "S":
                        tela.fill((120, 210, 255), (12 + i * 5, 45 + k * 5, 4, 4))
        for m in andares[andar_idx]["monstros"]:
            if math.hypot(m["x"] - x, m["y"] - y) < 8 and m["estado"] == "alerta":
                tela.fill((255, 40, 40), (11 + int(m["x"] * 5), 44 + int(m["y"] * 5), 4, 4))
        tela.fill((40, 220, 255), (10 + int(x * 5), 43 + int(y * 5), 6, 6))


def _lista(tela, fontes, titulo, linhas, rodape):
    titulo_f, pixel, pequena = fontes
    cx = tela.get_width() // 2
    escrever_central(tela, titulo, titulo_f, (255, 55, 65), cx, 90)
    for i, texto in enumerate(linhas):
        cor = (255, 220, 80) if i == cursor else (240, 245, 255)
        escrever_central(tela, texto, pixel, cor, cx, 180 + i * 50)
    escrever_central(tela, rodape, pequena, (40, 220, 255), cx, tela.get_height() - 50)


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    if not j and tela_jogo == "jogo":
        iniciar()
    fontes = (fonte_titulo, fonte_pixel, fonte_pequena)
    largura, altura = tela.get_size()
    cx, cy = largura // 2, altura // 2
    agora = time.time()
    dt = min(0.05, agora - j.get("relogio", agora))
    if j:
        j["relogio"] = agora

    if tela_jogo == "jogo":
        atualizar(dt)
        if andares and 0 <= andar_idx < len(andares):
            for morto in list(andares[andar_idx]["mortos"]):
                morto[1] -= dt
                if morto[1] <= 0:
                    andares[andar_idx]["mortos"].remove(morto)

    if tela_jogo == "jogo":
        g = _preparar(largura, altura)
        _mundo(tela, g, largura, altura, agora)
        escuro = g["lanterna"]
        if not (g["info"]["estilo"] == "rua" and not g["info"]["noite_rua"] and not lanterna_ligada):
            escuro.set_alpha(int(255 * (1.15 - cfg["brilho"] / 11)) if cfg["brilho"] > 1 else 255)
            tela.blit(escuro, (0, 0))

        for a_m, b_m, w_m, h_m in ((-12, -1, 8, 3), (5, -1, 8, 3), (-1, -12, 3, 8), (-1, 5, 3, 8)):
            tela.fill((255, 255, 255), (cx + a_m, cy + b_m, w_m, h_m))

        for m in andares[andar_idx]["monstros"]:
            if m["tipo"] == "CHEFE" and m["estado"] == "alerta":
                tela.fill((60, 60, 75), (cx - 200, 48, 400, 10))
                tela.fill((230, 30, 50), (cx - 200, 48, int(400 * m["vida"] / m["maxima"]), 10))

        if j["dano"] > 0:
            pygame.draw.rect(tela, (220, 0, 20), (0, 0, largura, altura), 28)

        if j["susto_monstro"]:
            spr = g["sprites"][j["susto_monstro"]][int(agora * 12) % 2]
            lado_spr = int(altura * 0.72)
            tremor_x = random.randint(-10, 10)
            tremor_y = random.randint(-6, 6)
            img_susto = pygame.transform.scale(spr, (lado_spr, lado_spr))
            tela.blit(img_susto, (cx - lado_spr // 2 + tremor_x, cy - lado_spr // 2 + tremor_y))
            pygame.draw.rect(tela, (180, 15, 25), (0, 0, largura, altura), 18)

        _hud(tela, g, fontes, largura, altura, agora)
        if j["aviso"] > 0:
            tela.fill((12, 8, 25), (cx - 320, cy - 100, 640, 200))
            nome_cen = _info_fase(j["fase"])["nome"]
            novas = [a[0] for a in ARMAS if a[1] == j["fase"] and a[1] > 1]
            topo = f"FASE {j['fase'] - 1} CONCLUIDA!" if j["fase"] > fase_inicial else "PREPARE-SE!"
            escrever_central(tela, topo, fonte_pixel, (90, 255, 130), cx, cy - 60)
            escrever_central(tela, f"FASE {j['fase']} - {nome_cen}", fonte_pixel, (255, 220, 80), cx, cy)
            if novas:
                escrever_central(tela, f"NOVA ARMA: {novas[0]}", fonte_pequena, (40, 220, 255), cx, cy + 55)
        return

    tela.fill((10, 4, 14))
    if tela_jogo == "menu":
        _lista(
            tela,
            fontes,
            "DOOM",
            ["JOGAR", "OPCOES", f"< FASE INICIAL {fase_inicial} >"],
            "ENTER: CONFIRMAR   ESC: VOLTAR",
        )
        escrever_central(
            tela,
            "FASE INICIAL ACIMA DE 1 = DEMONSTRACAO (SEM RANKING)",
            fonte_pequena,
            (130, 140, 170),
            cx,
            360,
        )
        escrever_central(tela, f"RECORDE: {carregar_recorde('doom')}", fonte_pequena, (255, 220, 80), cx, 420)
        escrever_central(tela, "AVISO: SONS ALTOS E LUZES PISCANDO", fonte_pequena, (255, 55, 65), cx, 470)
    elif tela_jogo == "pausa":
        _lista(tela, fontes, "PAUSA", ["CONTINUAR", "OPCOES"], "ENTER: CONFIRMAR   ESC: SAIR")
    elif tela_jogo == "opcoes":
        nomes = {True: "SIM", False: "NAO"}
        _lista(
            tela,
            fontes,
            "OPCOES",
            [
                f"{rotulo}: < {nomes[cfg[c]] if isinstance(cfg[c], bool) else cfg[c]} >"
                for c, rotulo, _ in OPCOES[: len(OPCOES) - (voltar == "pausa")]
            ],
            "SETAS: AJUSTAR   ENTER: SALVAR E VOLTAR",
        )
    else:
        titulo = "VOCE ZEROU!" if tela_jogo == "vitoria" else "GAME OVER"
        escrever_central(tela, titulo, fonte_titulo, (255, 55, 65), cx, cy - 100)
        escrever_central(
            tela,
            f"PONTOS: {j.get('pontos', 0)}   KILLS: {j.get('kills', 0)}",
            fonte_pixel,
            (255, 255, 255),
            cx,
            cy,
        )
        if j.get("pontos", 0) > j.get("recorde", 0) and not j.get("demo", False):
            escrever_central(tela, "NOVO RECORDE!", fonte_pixel, (255, 220, 80), cx, cy + 60)
        escrever_central(tela, "ENTER: MENU DO JOGO   ESC: VOLTAR", fonte_pequena, (40, 220, 255), cx, cy + 130)