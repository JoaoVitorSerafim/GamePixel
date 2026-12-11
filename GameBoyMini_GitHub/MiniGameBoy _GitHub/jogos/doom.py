import array
import math
import random
import time
import pygame

from sistemas.recordes import (registrar_pontuacao, carregar_recorde,
                               carregar_dados, salvar_dados)

FOV = math.pi / 3
TEX = 64
NIVEIS = 12
TOTAL_FASES = 20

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
}

# força dos monstros, quantidade de itens, multiplicador de pontos
DIFICULDADES = {"FACIL": (0.7, 1.5, 1), "NORMAL": (1.0, 1.0, 1.5),
                "DIFICIL": (1.3, 0.7, 2), "PESADELO": (1.7, 0.45, 3)}
# nome, textura, tinta da parede
CENARIOS = [("FABRICA", 2, (255, 255, 255)), ("ESGOTO", 1, (110, 230, 120)),
            ("CATACUMBAS", 1, (165, 150, 220)), ("INFERNO", 3, (255, 255, 255))]
OPCOES = [("sens", "SENSIBILIDADE", range(1, 11)), ("efeitos", "VOL. EFEITOS", range(11)),
          ("ambiente", "VOL. AMBIENTE", range(11)), ("brilho", "BRILHO", range(1, 11)),
          ("luzes", "LUZES PISCANDO", (True, False)), ("mira", "MIRA ASSISTIDA", (True, False)),
          ("mapa", "MINIMAPA", (True, False)), ("sustos", "EMBOSCADA COSTAS", (True, False)),
          ("dificuldade", "DIFICULDADE", tuple(DIFICULDADES))]
PADRAO = dict(sens=5, efeitos=6, ambiente=4, brilho=6, luzes=True, mira=True,
              mapa=True, sustos=True, dificuldade="NORMAL")

ARMA = [
    ".......KK.......", "......KGGK......", "......KLGK......", "......KLGK......",
    ".....KKLGKK.....", ".....KLGGDK.....", "....KKLGGDKK....", "....KGGGGGDK....",
    "..SSKDDDDDDKSS..", ".SSSSKGGGDKSSSS.", ".SSsSKGGGDKSsSS.", "SSSsSSKDDKSSsSSS",
]
PALETA = {"C": (230, 220, 190), "Y": (255, 230, 40), "K": (15, 10, 15),
          "W": (245, 245, 245), "G": (105, 110, 130), "L": (180, 190, 210),
          "D": (60, 62, 78), "S": (214, 160, 118), "s": (160, 108, 76),
          "R": (225, 40, 55)}

cfg = dict(PADRAO)
j = {}
tela_jogo = "menu"
cursor = 0
voltar = "menu"
fase_inicial = 1
mapa = ["###", "#.#", "###"]
portas = {}       # (cx, cy): 0.0 (fechada) .. 1.0 (aberta)
escadas = {}      # (cx, cy): "subir" | "descer"
lampadas = []     # {"x", "y", "raio", "cor", "pisca", "estourada", "vida_lamp", "fase_luz"}
luz_celula = {}   # (cx, cy): índice da lâmpada do cômodo
x = y = 1.5
angulo = 0.0
_graficos = {}
_sons = {}


# ---------------- FUNÇÕES BASE ----------------
def normalizar_angulo(ang):
    return (ang + math.pi) % (2 * math.pi) - math.pi


def celula_bloqueada(cx, cy):
    if cx < 0 or cy < 0 or cy >= len(mapa) or cx >= len(mapa[cy]):
        return True
    ch = mapa[cy][cx]
    if ch == "#":
        return True
    if ch == "D":
        return portas.get((cx, cy), 0.0) < 0.72
    return False


def parede(px, py):
    return celula_bloqueada(int(px), int(py))


def caminho_livre(px, py, raio=0.20):
    return not any(parede(px + a, py + b) for a in (-raio, raio) for b in (-raio, raio))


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
    return any(parede(ax + dx * i / passos, ay + dy * i / passos)
               for i in range(1, passos))


def _pixel_art(linhas, paleta):
    img = pygame.Surface((len(linhas[0]), len(linhas)), pygame.SRCALPHA)
    for j_idx, linha in enumerate(linhas):
        for i_idx, letra in enumerate(linha):
            if letra in paleta:
                img.set_at((i_idx, j_idx), paleta[letra])
    return img


def _textura(numero):
    """Tijolos (1), metal industrial (2) e pedra infernal (3) com detalhes de desgaste."""
    sorte = random.Random(numero)
    img = pygame.Surface((TEX, TEX))
    for j_idx in range(TEX):
        for i_idx in range(TEX):
            ruido = sorte.randint(-18, 18)
            if numero == 1:
                junta = j_idx % 8 == 0 or (i_idx + (j_idx // 8 % 2) * 8) % 16 == 0
                cor = (68, 56, 56) if junta else (165, 65, 45)
            elif numero == 2:
                borda = i_idx % 16 in (0, 15) or j_idx % 16 in (0, 15)
                rebite = i_idx % 16 in (3, 12) and j_idx % 16 in (3, 12)
                grade_f = (i_idx % 16 in (7, 8)) and (6 <= j_idx % 16 <= 10)
                cor = (205, 212, 220) if rebite else (45, 54, 68) if borda or grade_f else (100, 118, 140)
                ruido //= 2
            else:
                veio = (i_idx + int(4 * math.sin(j_idx / 3))) % 13 == 0
                cor = (235, 85, 25) if veio else (75, 34, 54)
            img.set_at((i_idx, j_idx), [max(0, min(255, c + ruido)) for c in cor])
    return img


def _textura_porta():
    """Textura de porta blindada com painéis e faixa de alerta."""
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
    """Textura de lance de escada com degraus e corrimão lateral."""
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
        v = max(12, 255 - n * 22)
        copia.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
        niveis.append(copia)
    return niveis


def _fundo(numero, largura, altura):
    """Teto e chão detalhados com quadriculado e rachaduras discretas."""
    sorte = random.Random(numero * 7)
    meio, p = altura // 2, 6
    teto_base = {1: (18, 20, 28), 2: (15, 22, 28), 3: (36, 12, 16)}[numero]
    chao_base = {1: (58, 50, 44), 2: (44, 52, 58), 3: (68, 30, 24)}[numero]
    ceu = pygame.Surface((largura, meio))
    chao = pygame.Surface((largura, altura - meio))
    for j_idx in range(0, meio, p):
        for i_idx in range(0, largura, p):
            claro = 0.24 + 0.45 * j_idx / meio + sorte.uniform(-0.04, 0.04)
            cor = [max(0, min(255, int(c * claro))) for c in teto_base]
            if (i_idx // 24 + j_idx // 24) % 5 == 0 and j_idx < meio // 2:
                cor = [min(255, c + 12) for c in cor]
            ceu.fill(cor, (i_idx, j_idx, p, p))
    for j_idx in range(0, altura - meio, p):
        for i_idx in range(0, largura, p):
            claro = 0.18 + 0.95 * j_idx / (altura - meio) + sorte.uniform(-0.08, 0.08)
            junta_piso = (i_idx // 36 + j_idx // 36) % 2 == 0
            fator_j = 0.82 if junta_piso else 1.0
            chao.fill([max(0, min(255, int(c * claro * fator_j))) for c in chao_base], (i_idx, j_idx, p, p))
    return ceu, chao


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
        p = i / n
        fase_onda += math.tau * (freq + (fim - freq) * p) / taxa
        v = math.sin(fase_onda) * (1 - ruido) + random.uniform(-1, 1) * ruido
        envelope = min(1, i / 200, (n - i) / (n * 0.6))
        amostras.extend([int(v * envelope * forca * 32000)] * canais)
    return pygame.mixer.Sound(buffer=amostras.tobytes())


def _criar_sons():
    if _sons or not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    dados = {0: (0.15, 400, 90, 0.6), 1: (0.35, 130, 40, 0.8), 2: (0.07, 300, 120, 0.7),
             3: (0.12, 90, 70, 0.95, 0.25), 4: (0.3, 900, 120, 0.1), "dano": (0.25, 160, 60, 0.3),
             "morte": (0.4, 300, 40, 0.35), "item": (0.18, 500, 1100, 0),
             "coracao": (0.16, 70, 40, 0, 0.9), "rugido": (0.9, 110, 55, 0.45),
             "ambiente": (3.0, 48, 52, 0.08, 0.42), "grito": (0.55, 850, 320, 0.35, 0.75),
             "porta": (0.45, 95, 150, 0.45, 0.55), "soco": (0.14, 190, 65, 0.55, 0.75),
             "escada": (0.35, 140, 260, 0.2, 0.5), "estouro": (0.28, 620, 55, 0.9, 0.85)}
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


# ---------------- PARTIDA ----------------
def iniciar():
    global tela_jogo, cursor
    salvo = carregar_dados().get("configuracoes", {}).get("doom", {})
    cfg.update(PADRAO)
    cfg.update(salvo)
    _criar_sons()
    _ambiente(False)
    j.clear()
    tela_jogo, cursor = "menu", 0


def _nova_partida():
    global tela_jogo
    j.update(vida=100.0, kills=0, pontos=0, arma=0, fase=fase_inicial, salvo=False,
             demo=fase_inicial > 1, recorde=carregar_recorde("doom"),
             municao=[a[7] for a in ARMAS], dificuldade=cfg["dificuldade"])
    tela_jogo = "jogo"
    _ambiente(True)
    _nova_fase()


def _gerar_mapa(fase):
    """Gera salas fechadas com portas, escadas e lâmpadas amarelas próprias no teto."""
    lado = min(35, 19 + (fase - 1))
    if lado % 2 == 0:
        lado += 1
    grade = [["#"] * lado for _ in range(lado)]
    salas = []
    lista_lampadas = []
    mapa_luz = {}

    def cabe_sala(sx, sy, sw, sh):
        if sx < 1 or sy < 1 or sx + sw >= lado - 1 or sy + sh >= lado - 1:
            return False
        for ry in range(sy - 1, sy + sh + 1):
            for rx in range(sx - 1, sx + sw + 1):
                if grade[ry][rx] != "#":
                    return False
        return True

    def criar_lampada(lx, ly, raio, pisca=False):
        idx = len(lista_lampadas)
        lista_lampadas.append({
            "x": lx,
            "y": ly,
            "raio": raio,
            "cor": (255, 208, 75),  # lâmpada amarela quente no teto
            "pisca": pisca,
            "estourada": False,
            "vida_lamp": random.uniform(22.0, 55.0),
            "fase_luz": random.uniform(0, 12.0),
            "estouro_flash": 0.0,
        })
        return idx

    def escavar_sala(sx, sy, sw, sh, raio_lamp, pisca):
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                grade[ry][rx] = "."
        idx = criar_lampada(sx + sw / 2.0, sy + sh / 2.0, raio_lamp, pisca)
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                mapa_luz[(rx, ry)] = idx
        salas.append((sx, sy, sw, sh, idx))

    # sala inicial com lâmpada amarela
    escavar_sala(1, 1, 5, 5, 5.2, False)

    if fase % 5 == 0:
        escavar_sala(lado - 8, lado - 8, 7, 7, 6.2, True)

    tentativas = 55 + fase * 3
    for _ in range(tentativas):
        sw = random.choice((4, 5, 6))
        sh = random.choice((4, 5, 6))
        sx = random.randint(1, lado - sw - 2)
        sy = random.randint(1, lado - sh - 2)
        if cabe_sala(sx, sy, sw, sh):
            escavar_sala(sx, sy, sw, sh, random.uniform(3.6, 5.2), random.random() < 0.42)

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
            idx_c = criar_lampada(mx + 0.5, my + 0.5, 3.4, random.random() < 0.35)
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

    for _ in range(max(1, len(salas) // 3)):
        a, b = random.sample(range(len(salas)), 2)
        cavar_corredor(centros[a][0], centros[a][1], centros[b][0], centros[b][1])

    novas_portas = {}
    for ry in range(1, lado - 1):
        for rx in range(1, lado - 1):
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
                if random.random() < 0.78:
                    grade[ry][rx] = "D"
                    novas_portas[(rx, ry)] = 0.0

    novas_escadas = {}
    for idx_s, (sx, sy, sw, sh, _) in enumerate(salas[1:], start=1):
        candidatos = []
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                if grade[ry][rx] != ".":
                    continue
                encosta_parede = any(
                    grade[ry + dy][rx + dx] == "#"
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                sem_porta_perto = not any(
                    grade[ry + dy][rx + dx] == "D"
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if encosta_parede and sem_porta_perto:
                    candidatos.append((rx, ry))
        if candidatos and idx_s % 2 == 0:
            ex, ey = random.choice(candidatos)
            grade[ey][ex] = "S"
            novas_escadas[(ex, ey)] = "subir" if idx_s % 4 == 0 else "descer"

    return grade, salas, novas_portas, novas_escadas, lista_lampadas, mapa_luz


def _nova_fase():
    global mapa, x, y, angulo, portas, escadas, lampadas, luz_celula
    fase = j["fase"]
    forca, itens, _ = DIFICULDADES[j["dificuldade"]]
    grade, salas, portas, escadas, lampadas, luz_celula = _gerar_mapa(fase)
    mapa = ["".join(linha) for linha in grade]
    x, y = 3.0, 3.0
    angulo = 0.0

    livres = [(i + 0.5, k + 0.5) for k, linha in enumerate(mapa)
              for i, c in enumerate(linha) if c == "." and math.hypot(i + 0.5 - x, k + 0.5 - y) > 3.5]
    if not livres:
        livres = [(i + 0.5, k + 0.5) for k, linha in enumerate(mapa)
                  for i, c in enumerate(linha) if c == "."]

    pontos_salas = []
    for sx, sy, sw, sh, _ in salas[1:]:
        for ry in range(sy, sy + sh):
            for rx in range(sx, sx + sw):
                if mapa[ry][rx] == "." and math.hypot(rx + 0.5 - x, ry + 0.5 - y) > 4.5:
                    pontos_salas.append((rx + 0.5, ry + 0.5))

    pool_spawn = pontos_salas or livres
    nomes = [n for n, t in TIPOS.items() if fase >= t[6] and n != "CHEFE"]
    qtd_monstros = int((5 + fase * 1.2) * (0.6 + forca * 0.45))
    monstros = []
    for _ in range(qtd_monstros):
        tipo = random.choice(nomes)
        vida, vel, dano, _pts, cor, tam, _f, emboscada_padrao = TIPOS[tipo]
        px, py = random.choice(pool_spawn)
        emboscada = emboscada_padrao or random.random() < 0.55
        monstros.append(dict(
            tipo=tipo, x=px, y=py,
            vida=vida * forca * (1 + 0.1 * (fase - 1)),
            vel=vel * (0.85 + forca * 0.15) * (1 + 0.025 * (fase - 1)),
            dano=dano * forca * (1 + 0.05 * (fase - 1)),
            cor=cor,
            tam=tam * random.uniform(0.94, 1.12),
            espera=random.uniform(0.4, 1.3),
            flash=0, fogo=0,
            estado="emboscada" if emboscada else "dormindo",
            patrulha_ang=random.uniform(-math.pi, math.pi),
            patrulha_t=random.uniform(1.0, 2.5)))

    if fase % 5 == 0:
        sx, sy, sw, sh, _ = salas[1]
        vida = TIPOS["CHEFE"][0] * forca * (fase // 5)
        monstros.append(dict(
            tipo="CHEFE", x=sx + sw / 2, y=sy + sh / 2, vida=vida, maxima=vida,
            vel=0.95 + fase * 0.03, dano=22 * forca, cor=TIPOS["CHEFE"][4],
            tam=1.34, espera=2.0, poder=4.0, flash=0, fogo=0,
            estado="emboscada", patrulha_ang=0.0, patrulha_t=1.0))

    caixas = []
    for _ in range(int((5 + fase // 2) * itens)):
        ix, iy = random.choice(livres)
        if random.random() < 0.42:
            caixas.append([ix, iy, "vida", 25])
        else:
            idx_arma = random.choice([i for i, a in enumerate(ARMAS) if fase >= a[1]])
            qtd = RECARGA_ITEM[idx_arma]
            caixas.append([ix, iy, "municao", (idx_arma, qtd)])

    for i, arma in enumerate(ARMAS):
        if fase >= arma[1]:
            j["municao"][i] = max(j["municao"][i], int(arma[7] * (0.65 + itens * 0.35)))
        if arma[1] == fase:
            j["arma"] = i

    j.update(susto_monstro=None, susto_tempo=0.0, prox_emboscada=8.0,
             soco_tempo=0.0, msg_acao="", msg_tempo=0.0,
             portas_abrindo=set(), monstros=monstros, itens=caixas, tiros=[], mortos=[],
             rotas={}, celula=None, aviso=2.5, tempo=0.0, tiro=0.0, dano=0.0,
             batida=0.0, giro=0.0, olhar=0)


def _estourar_lampada(lamp):
    """Apaga a lâmpada com som de estouro e aviso rápido."""
    if lamp["estourada"]:
        return
    lamp["estourada"] = True
    lamp["estouro_flash"] = 0.25
    _tocar("estouro")
    if math.hypot(lamp["x"] - x, lamp["y"] - y) < 8.0:
        j["msg_acao"] = "UMA LAMPADA ESTOUROU!"
        j["msg_tempo"] = 1.2


def _salvar():
    if j and not j["salvo"]:
        j["salvo"] = True
        if j["pontos"] > 0 and not j["demo"]:
            registrar_pontuacao("doom", int(j["pontos"]))


def _pontuar(valor):
    j["pontos"] += int(valor * DIFICULDADES[j["dificuldade"]][2])


def _acordar_monstro(m, rugir=True):
    if m["estado"] != "alerta":
        m["estado"] = "alerta"
        m["espera"] = min(m["espera"], 0.65)
        if rugir and random.random() < 0.35:
            _tocar("rugido")


def _alertar_por_som(raio):
    for m in j["monstros"]:
        if m["estado"] == "dormindo":
            d = math.hypot(m["x"] - x, m["y"] - y)
            if d <= raio and not caminho_bloqueado(x, y, m["x"], m["y"]):
                _acordar_monstro(m, rugir=True)


def _interagir_proximo():
    """Abre porta próxima ou usa lance de escada subindo/descendo."""
    for dist in (0.7, 1.2, 1.75):
        px = int(x + math.cos(angulo) * dist)
        py = int(y + math.sin(angulo) * dist)
        if (px, py) in portas and portas[(px, py)] < 0.95:
            j["portas_abrindo"].add((px, py))
            _tocar("porta")
            for m in j["monstros"]:
                if math.hypot(m["x"] - (px + 0.5), m["y"] - (py + 0.5)) < 4.5:
                    _acordar_monstro(m, rugir=True)
            return True
        if (px, py) in escadas:
            direcao = escadas[(px, py)]
            _tocar("escada")
            _pontuar(25)
            j["msg_acao"] = f"ESCADA ({direcao.upper()}) +25 PTS"
            j["msg_tempo"] = 1.4
            livres = [(i + 0.5, k + 0.5) for k, linha in enumerate(mapa)
                      for i, c in enumerate(linha) if c == "." and math.hypot(i + 0.5 - (px + 0.5), k + 0.5 - (py + 0.5)) > 5]
            if livres:
                nx, ny = random.choice(livres)
                j["celula"] = None
                _mover_jogador_para(nx, ny)
            return True
    return False


def _mover_jogador_para(nx, ny):
    global x, y
    x, y = nx, ny


def _ferir(m, dano):
    m["vida"] -= dano
    m["flash"] = 0.1
    if m["vida"] > 0:
        _acordar_monstro(m, rugir=False)
    elif m in j["monstros"]:
        j["monstros"].remove(m)
        j["mortos"].append([m, 0.5])
        j["kills"] += 1
        _pontuar(TIPOS[m["tipo"]][3])
        _tocar("morte")


def ataque_corpo_a_corpo():
    """Golpe corpo a corpo rápido quando acaba a munição ou pela tecla F."""
    if j["soco_tempo"] > 0 or j["tiro"] > 0:
        return
    j["soco_tempo"] = 0.26
    j["tiro"] = 0.34
    _tocar("soco")
    _alertar_por_som(2.2)
    for m in list(j["monstros"]):
        d = math.hypot(m["x"] - x, m["y"] - y)
        dif = abs(normalizar_angulo(math.atan2(m["y"] - y, m["x"] - x) - angulo))
        if d < 1.85 and dif < 0.45 and not caminho_bloqueado(x, y, m["x"], m["y"]):
            empurrao_x = m["x"] + math.cos(angulo) * 0.25
            empurrao_y = m["y"] + math.sin(angulo) * 0.25
            if caminho_livre(empurrao_x, m["y"], 0.2):
                m["x"] = empurrao_x
            if caminho_livre(m["x"], empurrao_y, 0.2):
                m["y"] = empurrao_y
            _ferir(m, 24)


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

    # tiros podem acertar lâmpadas do teto próximas à mira e estourá-las
    for lamp in lampadas:
        if lamp["estourada"]:
            continue
        d_l = math.hypot(lamp["x"] - x, lamp["y"] - y)
        dif_l = abs(normalizar_angulo(math.atan2(lamp["y"] - y, lamp["x"] - x) - angulo))
        if d_l < alcance and dif_l < cone + 0.16 and not caminho_bloqueado(x, y, lamp["x"], lamp["y"]):
            if random.random() < (0.75 if todos else 0.45):
                _estourar_lampada(lamp)

    alvos = []
    for m in j["monstros"]:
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
    """Distância de cada casa até o jogador, para monstros em alerta contornarem paredes."""
    inicio = (int(x), int(y))
    if inicio == j["celula"]:
        return
    j["celula"], dist, fila = inicio, {inicio: 0}, [inicio]
    for cx, cy in fila:
        for p in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if p not in dist and not celula_bloqueada(*p) and dist[(cx, cy)] < 26:
                dist[p] = dist[(cx, cy)] + 1
                fila.append(p)
    j["rotas"] = dist


def _levar_dano(valor):
    j["vida"] -= valor
    j["dano"] = 0.3
    _tocar("dano")


def atualizar(dt):
    global x, y, angulo, tela_jogo
    for chave in ("tiro", "dano", "batida", "aviso", "prox_emboscada", "soco_tempo", "msg_tempo"):
        j[chave] -= dt
    if j["aviso"] > 0:
        return

    # atualiza desgaste e estouro natural/piscada das lâmpadas
    for lamp in lampadas:
        if lamp["estouro_flash"] > 0:
            lamp["estouro_flash"] -= dt
        if lamp["estourada"]:
            continue
        lamp["vida_lamp"] -= dt * (1.8 if lamp["pisca"] else 0.45)
        if lamp["vida_lamp"] <= 0:
            _estourar_lampada(lamp)

    for pos in list(j["portas_abrindo"]):
        portas[pos] = min(1.0, portas[pos] + dt * 1.9)
        if portas[pos] >= 1.0:
            j["portas_abrindo"].remove(pos)
            j["celula"] = None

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
    if caminho_livre(x + dx, y):
        x += dx
    if caminho_livre(x, y + dy):
        y += dy
    if t[pygame.K_SPACE]:
        disparar()
    _rotas()

    perto = 99
    for m in list(j["monstros"]):
        d = math.hypot(x - m["x"], y - m["y"])
        m["espera"] -= dt
        m["flash"] -= dt
        if m["fogo"] > 0:
            m["fogo"] -= dt
            _ferir(m, 14 * dt)
            if m not in j["monstros"]:
                continue

        ve = d < 10.0 and not caminho_bloqueado(m["x"], m["y"], x, y)
        if m["estado"] in ("emboscada", "dormindo") and ve and d < 7.5:
            _acordar_monstro(m, rugir=True)

        if m["estado"] != "alerta":
            if m["estado"] == "dormindo":
                m["patrulha_t"] -= dt
                if m["patrulha_t"] <= 0:
                    m["patrulha_t"] = random.uniform(1.4, 3.0)
                    m["patrulha_ang"] = random.uniform(-math.pi, math.pi)
                nx = m["x"] + math.cos(m["patrulha_ang"]) * m["vel"] * 0.18 * dt
                ny = m["y"] + math.sin(m["patrulha_ang"]) * m["vel"] * 0.18 * dt
                if caminho_livre(nx, m["y"], 0.22):
                    m["x"] = nx
                else:
                    m["patrulha_ang"] = normalizar_angulo(m["patrulha_ang"] + math.pi / 2)
                if caminho_livre(m["x"], ny, 0.22):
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
            vizinhas = [p for p in (cel, (cel[0] + 1, cel[1]), (cel[0] - 1, cel[1]),
                        (cel[0], cel[1] + 1), (cel[0], cel[1] - 1)) if p in j["rotas"]]
            if not vizinhas:
                continue
            melhor = min(vizinhas, key=j["rotas"].get)
            alvo = (melhor[0] + 0.5, melhor[1] + 0.5)
        if m["tipo"] == "CHEFE" and ve:
            _poder_chefe(m, d, dt)
        atira = m["tipo"] == "ATIRADOR" and ve
        if d > (4 if atira else 0.5):
            ax, ay = alvo[0] - m["x"], alvo[1] - m["y"]
            norma = math.hypot(ax, ay) or 1
            nx = m["x"] + ax / norma * m["vel"] * dt
            ny = m["y"] + ay / norma * m["vel"] * dt
            if caminho_livre(nx, m["y"], 0.2):
                m["x"] = nx
            if caminho_livre(m["x"], ny, 0.2):
                m["y"] = ny
        if atira and m["espera"] <= 0:
            m["espera"] = 2.0
            j["tiros"].append([m["x"], m["y"], (x - m["x"]) / d * 4, (y - m["y"]) / d * 4, m["dano"]])
        elif d < 0.65 and m["espera"] <= 0:
            m["espera"] = 0.9
            _levar_dano(m["dano"])
            if m["tipo"] == "BOMBA":
                j["monstros"].remove(m)

    for tiro in list(j["tiros"]):
        tiro[0] += tiro[2] * dt
        tiro[1] += tiro[3] * dt
        acertou = math.hypot(tiro[0] - x, tiro[1] - y) < 0.35
        if acertou:
            _levar_dano(tiro[4])
        if acertou or parede(tiro[0], tiro[1]):
            j["tiros"].remove(tiro)

    for item in list(j["itens"]):
        if math.hypot(item[0] - x, item[1] - y) < 0.55:
            if item[2] == "vida":
                j["vida"] = min(100, j["vida"] + item[3])
                j["msg_acao"] = f"+{item[3]} VIDA"
            else:
                idx_a, qtd = item[3]
                j["municao"][idx_a] = min(ARMAS[idx_a][7] * 2, j["municao"][idx_a] + qtd)
                j["msg_acao"] = f"+{qtd} BALAS ({ARMAS[idx_a][0]})"
            j["msg_tempo"] = 1.3
            j["itens"].remove(item)
            _tocar("item")

    if perto < 4.5 and j["batida"] <= 0:
        _tocar("coracao")
        j["batida"] = 0.35 + perto * 0.16
    if random.random() < dt / 15:
        _tocar("rugido")

    if j["vida"] <= 0:
        j["vida"], tela_jogo = 0, "morte"
    elif not j["monstros"]:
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


def _poder_chefe(m, d, dt):
    """Fase 5 invoca, 10 atira em leque, 15 dispara a correr, 20 faz tudo."""
    m["poder"] -= dt
    if m["poder"] > 0:
        return
    m["poder"] = 4.0
    nivel = j["fase"] // 5
    _tocar("rugido")
    if nivel in (1, 4) and len(j["monstros"]) < 14:
        for _ in range(2):
            j["monstros"].append(dict(
                tipo="ZUMBI", x=m["x"], y=m["y"], vida=30 + j["fase"] * 3, vel=1.5,
                dano=m["dano"] / 2, cor=TIPOS["ZUMBI"][4], tam=0.8, espera=1.0,
                flash=0, fogo=0, estado="alerta", patrulha_ang=0.0, patrulha_t=1.0))
    if nivel in (2, 4):
        centro = math.atan2(y - m["y"], x - m["x"])
        for a in (-0.35, 0, 0.35):
            j["tiros"].append([m["x"], m["y"], math.cos(centro + a) * 3.5,
                               math.sin(centro + a) * 3.5, m["dano"] * 0.7])
    if nivel >= 3:
        m["vel"] = 2.6 if m["vel"] < 2 else 1.4


# ---------------- CONTROLES ----------------
def tratar_evento(evento):
    global tela_jogo, cursor, voltar, fase_inicial
    if evento.type != pygame.KEYDOWN:
        return
    k = evento.key
    enter = k in (pygame.K_RETURN, pygame.K_KP_ENTER)
    sobe_desce = (k in (pygame.K_DOWN, pygame.K_s)) - (k in (pygame.K_UP, pygame.K_w))
    lados = (k in (pygame.K_RIGHT, pygame.K_d)) - (k in (pygame.K_LEFT, pygame.K_a))
    if k == pygame.K_ESCAPE:
        _salvar()
        _ambiente(False)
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
        elif k == pygame.K_f:
            ataque_corpo_a_corpo()
        elif k == pygame.K_r:
            _salvar()
            _nova_partida()
        elif pygame.K_1 <= k <= pygame.K_5 and j["fase"] >= ARMAS[k - pygame.K_1][1]:
            j["arma"] = k - pygame.K_1
        elif k == pygame.K_SPACE and j["aviso"] <= 0:
            disparar()
    elif k == pygame.K_r or enter:
        iniciar()


# ---------------- DESENHO ----------------
def _grade_para_surface(grade, paleta, passo_anim=0):
    """Converte matriz de caracteres em pixel art detalhada com contorno nítido."""
    h_linhas = len(grade)
    w_cols = len(grade[0])
    base = pygame.Surface((w_cols, h_linhas), pygame.SRCALPHA)
    for r_i, linha in enumerate(grade):
        for c_i, ch in enumerate(linha):
            if ch in paleta:
                cor = paleta[ch]
                onda = ((r_i * 5 + c_i * 11 + passo_anim) % 5) - 2
                ajustada = tuple(max(0, min(255, v + onda * 4)) for v in cor)
                base.set_at((c_i, r_i), ajustada)

    contorno = pygame.mask.from_surface(base).to_surface(
        setcolor=(10, 4, 8, 255), unsetcolor=(0, 0, 0, 0)
    )
    final = pygame.Surface((w_cols + 2, h_linhas + 2), pygame.SRCALPHA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        final.blit(contorno, (dx + 1, dy + 1))
    final.blit(base, (1, 1))
    return pygame.transform.scale(final, ((w_cols + 2) * 2, (h_linhas + 2) * 2))


def _monstro_img(tipo, quadro, cor):
    """Sprites detalhados e diferenciados para cada tipo de criatura."""
    c_luz = tuple(min(255, int(c * 1.35) + 25) for c in cor)
    c_med = tuple(cor)
    c_esc = tuple(max(0, int(c * 0.52)) for c in cor)
    c_somb = tuple(max(0, int(c * 0.28)) for c in cor)

    paleta = {
        "L": c_luz, "M": c_med, "E": c_esc, "S": c_somb,
        "O": (255, 238, 60), "V": (255, 50, 60), "A": (255, 165, 35),
        "B": (245, 240, 225), "G": (180, 188, 204), "D": (88, 95, 112),
        "P": (14, 8, 12), "R": (125, 20, 32), "Z": (90, 210, 255),
    }

    if tipo in ("FANTASMA", "CHEFE"):
        boca_q0 = [
            "....PPPPPPPPPPPP....",
            "...PBBBBBBBBBBBBP...",
            "..PBRRRRRRRRRRRBP...",
            "..PBRRBBBBBBBBRBP...",
            "...PPRRRRRRRRRRPP...",
            "....PPPPPPPPPPPP....",
        ]
        boca_q1 = [
            "....PPPPPPPPPPPP....",
            "...PBBBBBBBBBBBBP...",
            "..PBRRPPPPPPPRRBP...",
            "..PBRRPPPPPPPRRBP...",
            "..PBRRRRRRRRRRRBP...",
            "...PPRRRRRRRRRRPP...",
        ]
        boca = boca_q0 if quadro == 0 else boca_q1
        chifre_e = "G" if tipo == "FANTASMA" else "B"
        chifre_d = "D" if tipo == "FANTASMA" else "G"
        olho_cor = "Z" if tipo == "FANTASMA" else "O"
        grade = [
            f"....{chifre_e}P..........P{chifre_d}....",
            f"...P{chifre_e}P..SSSSSS..P{chifre_d}P...",
            f"..P{chifre_e}PMMMMMMMMMMM{chifre_d}P..",
            "..PMMLLLLMMMMMMMEEP.",
            ".PMMLLLLLMMMMMMMEEEP",
            ".PMLLMMMMOPPOOMMMEEP",
            ".PMLLMMMMOPPOOMMMEEP",
            "PPMMMMMMMMMMMMMMMEEP",
            "PMMMMMMMMMMMMMMMMEEP",
            "PMMMEEEEEEEEEEEEMEEP",
            "PMMEEPPPPPPPPPPPMEEP",
            f"PMMEE{boca[0]}MEEP",
            f"PMMEE{boca[1]}MEEP",
            f"PMMEE{boca[2]}MEEP",
            f"PMMEE{boca[3]}MEEP",
            f"PMMEE{boca[4]}MEEP",
            f"PMMEE{boca[5]}MEEP",
            ".PMMEEEEEEEEEEEEMEEP",
            "..PMEESSSSSSSSSEEEP.",
            "...PPSSSSSSSSSSSPP..",
            ".....PPPPPPPPPPPP...",
        ]
        grade = [linha.replace("O", olho_cor) for linha in grade]
        return _grade_para_surface(grade, paleta, quadro)

    if tipo == "CORREDOR":
        perna_a = "EMME" if quadro == 0 else "SSME"
        perna_b = "SSME" if quadro == 0 else "EMME"
        grade = [
            "....GP..........PG....",
            "...PGP..SSSSSS..PGP...",
            "..PGPMMMMMMMMMMMPGP...",
            "...PPMLLLLMMMMMEEPP...",
            "....PMLLLLMMMMMEEP....",
            "....PMLMOOMMOOMMEP....",
            "....PMLMOOMMOOMMEP....",
            "...PPMMMMMMMMMMMEPP...",
            "..PMMLLLLMMMMMMMEEMP..",
            ".PMMLLMMMMMMMMMMMEEMP.",
            ".PMLMMMEEMMMMEEMMMEEP.",
            ".PMLMMMEEMMMMEEMMMEEP.",
            "..PPMMMMEEMMEEMMMMEPP.",
            "...PMMMMMEEMMEEMMMMEP.",
            "...PMMMEEMMMMMMEEMMEP.",
            "....PMEEMMEEMMEEMMEP..",
            "....PMEEMMEEMMEEMMEP..",
            "....PSSEEMMEEMMEESSP..",
            "....PSSSSP..PSSSSSP...",
            f"...P{perna_a}P....P{perna_b}P...",
            f"...P{perna_a}P....P{perna_b}P...",
            "...PPPPPP....PPPPPP...",
        ]
        return _grade_para_surface(grade, paleta, quadro)

    if tipo == "TANQUE":
        passo_l = "SSMEE" if quadro == 0 else "EMMEE"
        passo_r = "EMMEE" if quadro == 0 else "SSMEE"
        grade = [
            "...BGP..........PGB...",
            "..PGBBP..SSSS..PGBBP..",
            "..PGPMMMMMMMMMMMPGP...",
            "...PPMMLLLLMMMEEPP....",
            "....PMLMOOMMOOMMEP....",
            "....PMMMMMMMMMMMEEP...",
            "..PPMMLLLLMMMMMMEEPP..",
            ".PMMLLMMMMMMMMMMMMEEMP",
            ".PMLLMMMMMMEMMMMMMEEMP",
            ".PMLMMMMMMEMMMMMMMEEMP",
            ".PMLLMMMMMMEMMMMMMEEMP",
            ".PMMMMMMMMMMMMMMMMEEMP",
            "..PMMMEEMMMMMMEEMMEEP.",
            "..PMMMEEMMMMMMEEMMEEP.",
            "...PMMEEMMMMMMEEMMEP..",
            "...PMMEEMMMMMMEEMMEP..",
            "....PSSEEMMMMMMEESSP..",
            "....PSSSSP....PSSSSP..",
            f"...P{passo_l}P..P{passo_r}P..",
            f"...P{passo_l}P..P{passo_r}P..",
            "...PPPPPPP....PPPPPPP.",
        ]
        return _grade_para_surface(grade, paleta, quadro)

    if tipo == "BOMBA":
        brilho = "A" if quadro == 0 else "V"
        grade = [
            ".....GP........PG.....",
            "....PGP...PP...PGP....",
            ".....PP..PAA..PP......",
            "....PMMMMMMMMMEEP.....",
            "...PMMLLLLMMMMEEEP....",
            "..PMLLMMMMOOMMMMEEEP..",
            "..PMLLMMMMOOMMMMEEEP..",
            "..PMMMMMMMEEMMMMMEEP..",
            "..PMMMMEEOBBOEMMMEEP..",
            "..PMMMMEEOBBOEMMMEEP..",
            "..PMMMMMMMEEMMMMMEEP..",
            "..PMEEMMMMMMMMMEEEEP..",
            "...PMEEMMMEEMMMEEEEP..",
            "....PSEEEMMEEMMEESSP..",
            ".....PSSSSSSSSSSSSP...",
            "......PSEP....PESP....",
            "......PSEP....PESP....",
            "......PPPP....PPPP....",
        ]
        grade = [linha.replace("B", brilho) for linha in grade]
        return _grade_para_surface(grade, paleta, quadro)

    braco_esq = "MMMM" if quadro == 0 else "EMMM"
    braco_dir = "EMMM" if quadro == 0 else "MMMM"
    perna_esq = "DDDD" if quadro == 0 else "BBBB"
    perna_dir = "BBBB" if quadro == 0 else "DDDD"
    olho_z = "O" if tipo == "ZUMBI" else "V"
    grade = [
        "......PPPPPPPP......",
        ".....PMMLLLLMEEP....",
        ".....PMLMMMMMEEP....",
        ".....PMLMOOOMEEP....",
        ".....PMMMMMMMMEEP...",
        ".....PMEEEEEEEE especializada".replace(" especializada", "EEP"),
        "......PPPPPPPP......",
        "...PPMMLLLLMMMEEPP..",
        "..PMMLLMMMMMMMEEEMP.",
        "..PMLLMMMMMMMMMMMEEP",
        f"..P{braco_esq}PMMMMMMMEEP{braco_dir}P..",
        f"..P{braco_esq}PMMMMMMMEEP{braco_dir}P..",
        "..PP..PMMMMMMMEEP..PP",
        "......PMMMEEMMMEEP..",
        "......PMMMEEMMMEEP..",
        "......PDDDP..PDDDP..",
        f".....P{perna_esq}P..P{perna_dir}P...",
        f".....P{perna_esq}P..P{perna_dir}P...",
        ".....PPPPPP..PPPPPP.",
    ]
    grade = [linha.replace("O", olho_z) for linha in grade]
    return _grade_para_surface(grade, paleta, quadro)


def _preparar(largura, altura):
    nome, tex, tinta = CENARIOS[(j["fase"] - 1) // 5]
    chave = (nome, largura, altura)
    if _graficos.get("chave") != chave:
        parede_img = _textura(tex)
        parede_img.fill(tinta, special_flags=pygame.BLEND_RGB_MULT)
        sorte = random.Random(j["fase"] // 5)
        for _ in range(4):
            a, b = sorte.randrange(8, 56), sorte.randrange(6, 40)
            pygame.draw.circle(parede_img, (90, 14, 18), (a, b), sorte.randint(2, 4))
            pygame.draw.line(parede_img, (90, 14, 18), (a, b), (a, b + sorte.randint(6, 18)))
            pygame.draw.lines(parede_img, (18, 14, 18), False,
                              [(b, a), (b + 5, a + 3), (b + 3, a + 7), (b + 9, a + 8)])
        sprites = {}
        for tipo, t in TIPOS.items():
            sprites[tipo] = [_monstro_img(tipo, q, t[4]) for q in (0, 1)]
            if tipo == "FANTASMA":
                for img in sprites[tipo]:
                    img.fill((255, 255, 255, 135), special_flags=pygame.BLEND_RGBA_MULT)

        # lanterna mais fraca e mais estreita no centro
        sombra = pygame.Surface((120, 80), pygame.SRCALPHA)
        for i in range(120):
            for k in range(80):
                dx = (i - 60) / 36.0
                dy = (k - 40) / 28.0
                d = math.hypot(dx, dy)
                alfa = int(max(0.0, min(1.0, (d - 0.16) * 0.95)) * 242)
                sombra.set_at((i, k), (0, 0, 0, alfa))

        _graficos.update(chave=chave, parede=_sombras(parede_img),
                         porta=_sombras(_textura_porta()),
                         escada=_sombras(_textura_escada()),
                         sprites=sprites,
                         fundo=_fundo(tex, largura, altura * 2),
                         lanterna=pygame.transform.scale(sombra, (largura, altura)),
                         arma=pygame.transform.scale(_pixel_art(ARMA, PALETA), (176, 132)))
    return _graficos


def _estado_lampada(lamp, agora):
    """Retorna (ligada, brilho_0_a_1)."""
    if lamp["estourada"]:
        return False, 0.0
    if lamp["pisca"] and cfg["luzes"]:
        onda = math.sin(agora * 21.0 + lamp["fase_luz"]) * math.cos(agora * 8.1 + lamp["fase_luz"])
        if onda > 0.35:
            return False, 0.0
        return True, 0.72
    return True, 1.0


def _iluminacao_em(wx, wy, cel, agora):
    """Calcula sombra e cor da lâmpada amarela do cômodo (ou escuro se apagada/estourada)."""
    idx = luz_celula.get(cel)
    if idx is None or idx >= len(lampadas):
        return 7, (120, 110, 95), False
    lamp = lampadas[idx]
    ligada, brilho = _estado_lampada(lamp, agora)
    if not ligada:
        return 8, (75, 70, 68), False
    dist_lamp = math.hypot(wx - lamp["x"], wy - lamp["y"])
    rel = dist_lamp / max(1.0, lamp["raio"])
    sombra_extra = max(0, min(8, int((rel - 0.25) * 4.6 + (1.0 - brilho) * 4)))
    cor_luz = (
        min(255, int(255 * (0.45 + 0.55 * brilho))),
        min(255, int(208 * (0.45 + 0.55 * brilho))),
        min(255, int(75 * (0.45 + 0.55 * brilho))),
    )
    return sombra_extra, cor_luz, True


def _desenhar_lampadas_teto(tela, horizonte, largura, altura, agora):
    """Desenha as lâmpadas amarelas no teto de cada cômodo e o clarão quando estouram."""
    for lamp in lampadas:
        dx = lamp["x"] - x
        dy = lamp["y"] - y
        dist = math.hypot(dx, dy)
        if dist < 0.25 or dist > 11.5:
            continue
        dif = normalizar_angulo(math.atan2(dy, dx) - angulo)
        if abs(dif) > FOV / 2 + 0.25:
            continue
        if caminho_bloqueado(x, y, lamp["x"], lamp["y"]):
            continue

        sx = int(largura / 2 + dif / FOV * largura)
        # posição no teto acima do horizonte
        teto_y = max(42, horizonte - int(altura * 0.44 / max(0.6, dist)))
        raio_lamp = max(4, min(28, int(altura * 0.045 / max(0.7, dist))))
        ligada, brilho = _estado_lampada(lamp, agora)

        if lamp["estouro_flash"] > 0:
            raio_f = int(raio_lamp * 3.5)
            surf_f = pygame.Surface((raio_f * 2, raio_f * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf_f, (255, 220, 90, 170), (raio_f, raio_f), raio_f)
            for ang_f in range(0, 360, 45):
                rad = math.radians(ang_f)
                pygame.draw.line(surf_f, (255, 255, 190, 220),
                                 (raio_f, raio_f),
                                 (raio_f + int(math.cos(rad) * raio_f), raio_f + int(math.sin(rad) * raio_f)), 2)
            tela.blit(surf_f, (sx - raio_f, teto_y - raio_f))

        if ligada:
            halo_r = int(raio_lamp * (2.6 + 0.6 * brilho))
            halo = pygame.Surface((halo_r * 2, halo_r * 2), pygame.SRCALPHA)
            pygame.draw.circle(halo, (255, 205, 55, int(68 * brilho)), (halo_r, halo_r), halo_r)
            tela.blit(halo, (sx - halo_r, teto_y - halo_r))
            pygame.draw.circle(tela, (255, 238, 120), (sx, teto_y), raio_lamp)
            pygame.draw.circle(tela, (255, 255, 235), (sx, teto_y), max(2, raio_lamp // 2))
        else:
            # lâmpada apagada / estourada
            pygame.draw.circle(tela, (55, 55, 62), (sx, teto_y), raio_lamp)
            if lamp["estourada"]:
                pygame.draw.line(tela, (25, 25, 30), (sx - raio_lamp // 2, teto_y - raio_lamp // 2),
                                 (sx + raio_lamp // 2, teto_y + raio_lamp // 2), 2)


def _mundo(tela, g, largura, altura, agora):
    horizonte = altura // 2 + int(j["olhar"])
    ceu, chao = g["fundo"]
    giro = int(angulo / FOV * largura) % largura
    for desloc in (-giro, largura - giro):
        tela.blit(ceu, (desloc, horizonte - altura))
    tela.blit(chao, (0, horizonte))

    # poça de luz amarela no chão quando a lâmpada do cômodo atual está acesa
    cel_jog = (int(x), int(y))
    _, cor_sala_jog, lamp_acessa = _iluminacao_em(x, y, cel_jog, agora)
    idx_jog = luz_celula.get(cel_jog)
    if lamp_acessa and idx_jog is not None and idx_jog < len(lampadas):
        lamp = lampadas[idx_jog]
        d_lamp = math.hypot(x - lamp["x"], y - lamp["y"])
        if d_lamp < lamp["raio"] * 1.25:
            raio_luz = max(36, int((1.35 - d_lamp / (lamp["raio"] * 1.25)) * largura * 0.30))
            mancha = pygame.Surface((raio_luz * 2, max(22, raio_luz // 2)), pygame.SRCALPHA)
            pygame.draw.ellipse(mancha, (255, 205, 65, 54), mancha.get_rect())
            tela.blit(mancha, (largura // 2 - raio_luz, horizonte + (altura - horizonte) // 3 - mancha.get_height() // 2))

    z = []
    for coluna in range(0, largura, 3):
        ang = angulo - FOV / 2 + FOV * coluna / largura
        dist, u, lado, tipo_hit, cel = lancar_raio(ang)
        dist_corr = max(0.05, dist * math.cos(ang - angulo))
        z.append(dist_corr)
        h = int(altura / dist_corr)
        corte = max(0, int((h - 2 * altura) / 2 * TEX / h))
        linhas = TEX - 2 * corte
        destino = max(1, linhas * h // TEX)

        hit_x = x + math.cos(ang) * dist
        hit_y = y + math.sin(ang) * dist
        sombra_sala, cor_sala, lamp_on = _iluminacao_em(hit_x, hit_y, cel, agora)
        idx_sombra = min(NIVEIS - 1, int(dist_corr * 0.72) + lado + sombra_sala)

        if tipo_hit == "porta":
            banco = g["porta"]
        elif tipo_hit == "escada":
            banco = g["escada"]
        else:
            banco = g["parede"]

        faixa = banco[idx_sombra].subsurface((int(u * TEX), corte, 1, linhas)).copy()
        if lamp_on:
            tinta_l = tuple(min(255, int(60 + c * 0.68)) for c in cor_sala)
            faixa.fill(tinta_l, special_flags=pygame.BLEND_RGB_MULT)
        else:
            faixa.fill((110, 108, 122), special_flags=pygame.BLEND_RGB_MULT)
        tela.blit(pygame.transform.scale(faixa, (3, destino)), (coluna, horizonte - destino // 2))

    _desenhar_lampadas_teto(tela, horizonte, largura, altura, agora)

    objetos = [(m["x"], m["y"], "monstro", m) for m in j["monstros"]]
    objetos += [(m["x"], m["y"], "morto", (m, t)) for m, t in j["mortos"]]
    objetos += [(i[0], i[1], "item", i) for i in j["itens"]]
    objetos += [(t[0], t[1], "bola", None) for t in j["tiros"]]
    objetos.sort(key=lambda o: -math.dist(o[:2], (x, y)))

    for ox, oy, tipo, dado in objetos:
        dist = max(0.3, math.hypot(ox - x, oy - y))
        dif = normalizar_angulo(math.atan2(oy - y, ox - x) - angulo)
        if abs(dif) > FOV / 2 + 0.3:
            continue
        base = altura / dist
        if tipo in ("monstro", "morto"):
            m = dado if tipo == "monstro" else dado[0]
            queda = 1 if tipo == "monstro" else dado[1] * 2
            w, h = int(base * 0.68 * m["tam"]), int(base * 0.88 * m["tam"] * queda)
            passo_anim = int(agora * (7 if m["estado"] == "alerta" else 3) + m["tam"] * 50) % 2
            img = g["sprites"][m["tipo"]][passo_anim]
        elif tipo == "item":
            _, _, cat, info = dado
            w = h = int(base * (0.24 if cat == "vida" else 0.28))
            img = pygame.Surface((12, 12), pygame.SRCALPHA)
            if cat == "vida":
                img.fill((240, 240, 245))
                img.fill((225, 35, 55), (5, 2, 2, 8))
                img.fill((225, 35, 55), (2, 5, 8, 2))
            else:
                idx_a, _ = info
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
        sprite = pygame.transform.scale(img, (w, h))

        s_obj, c_obj, _ = _iluminacao_em(ox, oy, (int(ox), int(oy)), agora)
        esc_obj = max(42, 255 - min(200, s_obj * 25 + int(dist * 14)))
        tinta_obj = (
            max(38, int(esc_obj * c_obj[0] / 255)),
            max(38, int(esc_obj * c_obj[1] / 255)),
            max(38, int(esc_obj * c_obj[2] / 255)),
        )
        sprite.fill(tinta_obj, special_flags=pygame.BLEND_RGB_MULT)

        if tipo == "monstro" and (m["flash"] > 0 or m["fogo"] > 0):
            cor = (160, 160, 160) if m["flash"] > 0 else (150, 70, 0)
            sprite.fill(cor, special_flags=pygame.BLEND_RGB_ADD)

        esq = int(largura / 2 + dif / FOV * largura) - w // 2
        topo = horizonte - h // 2 if tipo == "bola" else horizonte + int(base / 2) - h
        for i in range(0, w, 3):
            c = (esq + i) // 3
            if 0 <= c < len(z) and dist < z[c]:
                tela.blit(sprite, (esq + i, topo), (i, 0, 3, h))


def _interacao_na_frente():
    for dist in (0.7, 1.2, 1.75):
        px = int(x + math.cos(angulo) * dist)
        py = int(y + math.sin(angulo) * dist)
        if (px, py) in portas and portas[(px, py)] < 0.72:
            return "APERTE [E] PARA ABRIR PORTA"
        if (px, py) in escadas:
            direcao = escadas[(px, py)].upper()
            return f"APERTE [E] PARA USAR ESCADA ({direcao})"
    return ""


def _hud(tela, g, fontes, largura, altura, agora):
    _, pixel, pequena = fontes
    cx, base, n = largura // 2, altura - 34, j["arma"]

    if j["soco_tempo"] > 0:
        punho_x = cx + int(math.sin(j["soco_tempo"] * 25) * 18)
        punho_y = base - 155 - int((0.26 - j["soco_tempo"]) * 240)
        pygame.draw.rect(tela, (214, 160, 118), (punho_x - 34, punho_y, 68, 64), border_radius=8)
        pygame.draw.rect(tela, (40, 22, 16), (punho_x - 34, punho_y, 68, 64), 3, border_radius=8)
        for dedo in range(-22, 24, 15):
            pygame.draw.line(tela, (155, 105, 72), (punho_x + dedo, punho_y + 6), (punho_x + dedo, punho_y + 24), 3)
    else:
        atirando = j["tiro"] > ARMAS[n][3] - 0.07
        if atirando:
            cor = [(255, 220, 60), (255, 160, 40), (255, 240, 150), (255, 100, 20), (80, 230, 255)][n]
            for r in ((90 if n == 3 else 36), 18):
                pygame.draw.circle(tela, cor if r > 18 else (255, 255, 230), (cx, base - 140), r)
        topo = base - 132 + (12 if atirando else 0)
        tela.blit(g["arma"], (cx - 88, topo))
        metal, claro = (95, 100, 120), (175, 185, 205)
        extras = [[], [(-26, -6, 22, 70), (4, -6, 22, 70)], [(-30, 10, 12, 70), (-6, -14, 12, 90), (18, 10, 12, 70)],
                  [(-20, 0, 40, 80), (24, 40, 26, 60)], [(-34, 20, 68, 60), (-12, -10, 24, 40)]]
        for i, (a, b, w, h) in enumerate(extras[n]):
            tela.fill(metal, (cx + a, topo + b, w, h))
            tela.fill((80, 230, 255) if n == 4 else (200, 60, 40) if n == 3 and i else claro,
                      (cx + a + 4, topo + b + 4, 5, h - 8))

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
    escrever_central(tela, f"FASE {j['fase']}/20   PONTOS {j['pontos']}   MONSTROS {len(j['monstros'])}"
                     + ("   DEMO" if j["demo"] else ""), pequena, (40, 220, 255), cx, 18)
    escrever_central(tela, "WASD: ANDAR  SETAS: CAMERA  ESPACO: TIRO  F: SOCO  E: USAR  1-5: ARMA  P: PAUSA",
                     pequena, (180, 190, 210), cx, altura - 17)
    if cfg["mapa"] and j["dificuldade"] != "PESADELO":
        for k, linha in enumerate(mapa):
            for i, c in enumerate(linha):
                if math.hypot(i - x, k - y) < 8:
                    if c == ".":
                        tela.fill((120, 125, 150), (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "D":
                        cor_p = (80, 200, 120) if portas.get((i, k), 0) >= 0.72 else (230, 175, 45)
                        tela.fill(cor_p, (12 + i * 5, 45 + k * 5, 4, 4))
                    elif c == "S":
                        tela.fill((120, 210, 255), (12 + i * 5, 45 + k * 5, 4, 4))
        for m in j["monstros"]:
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
    fontes = (fonte_titulo, fonte_pixel, fonte_pequena)
    largura, altura = tela.get_size()
    cx, cy = largura // 2, altura // 2
    agora = time.time()
    dt = min(0.05, agora - j.get("relogio", agora))
    if j:
        j["relogio"] = agora

    if tela_jogo == "jogo":
        atualizar(dt)
        for morto in list(j["mortos"]):
            morto[1] -= dt
            if morto[1] <= 0:
                j["mortos"].remove(morto)

    if tela_jogo == "jogo":
        g = _preparar(largura, altura)
        _mundo(tela, g, largura, altura, agora)
        escuro = g["lanterna"]
        escuro.set_alpha(int(255 * (1.15 - cfg["brilho"] / 11)) if cfg["brilho"] > 1 else 255)
        tela.blit(escuro, (0, 0))
        centro = (cx, cy)
        for a, b, w, h in ((-12, -1, 8, 3), (5, -1, 8, 3), (-1, -12, 3, 8), (-1, 5, 3, 8)):
            tela.fill((255, 255, 255), (centro[0] + a, centro[1] + b, w, h))
        for m in j["monstros"]:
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
            nome = CENARIOS[(j["fase"] - 1) // 5][0]
            novas = [a[0] for a in ARMAS if a[1] == j["fase"] and a[1] > 1]
            topo = f"FASE {j['fase'] - 1} CONCLUIDA!" if j["fase"] > fase_inicial else "PREPARE-SE!"
            escrever_central(tela, topo, fonte_pixel, (90, 255, 130), cx, cy - 60)
            escrever_central(tela, f"FASE {j['fase']} - {nome}", fonte_pixel, (255, 220, 80), cx, cy)
            if novas:
                escrever_central(tela, f"NOVA ARMA: {novas[0]}", fonte_pequena, (40, 220, 255), cx, cy + 55)
        return

    tela.fill((10, 4, 14))
    if tela_jogo == "menu":
        _lista(tela, fontes, "DOOM", ["JOGAR", "OPCOES", f"< FASE INICIAL {fase_inicial} >"],
               "ENTER: CONFIRMAR   ESC: VOLTAR")
        escrever_central(tela, "FASE INICIAL ACIMA DE 1 = DEMONSTRACAO (SEM RANKING)",
                         fonte_pequena, (130, 140, 170), cx, 360)
        escrever_central(tela, f"RECORDE: {carregar_recorde('doom')}", fonte_pequena, (255, 220, 80), cx, 420)
        escrever_central(tela, "AVISO: SONS ALTOS E LUZES PISCANDO", fonte_pequena, (255, 55, 65), cx, 470)
    elif tela_jogo == "pausa":
        _lista(tela, fontes, "PAUSA", ["CONTINUAR", "OPCOES"], "ENTER: CONFIRMAR   ESC: SAIR")
    elif tela_jogo == "opcoes":
        nomes = {True: "SIM", False: "NAO"}
        _lista(tela, fontes, "OPCOES", [
            f"{rotulo}: < {nomes[cfg[c]] if isinstance(cfg[c], bool) else cfg[c]} >"
            for c, rotulo, _ in OPCOES[:len(OPCOES) - (voltar == "pausa")]],
            "SETAS: AJUSTAR   ENTER: SALVAR E VOLTAR")
    else:
        titulo = "VOCE ZEROU!" if tela_jogo == "vitoria" else "GAME OVER"
        escrever_central(tela, titulo, fonte_titulo, (255, 55, 65), cx, cy - 100)
        escrever_central(tela, f"PONTOS: {j['pontos']}   KILLS: {j['kills']}", fonte_pixel,
                         (255, 255, 255), cx, cy)
        if j["pontos"] > j["recorde"] and not j["demo"]:
            escrever_central(tela, "NOVO RECORDE!", fonte_pixel, (255, 220, 80), cx, cy + 60)
        escrever_central(tela, "ENTER: MENU DO JOGO   ESC: VOLTAR", fonte_pequena,
                         (40, 220, 255), cx, cy + 130)