import array
import math
import os
import random
import pygame
from sistemas.recordes import carregar_ranking, registrar_pontuacao, carregar_recorde


# CONFIGURAÇÕES
COLUNAS = 10
LINHAS = 20
TAMANHO_BLOCO = 25

ORIGEM_X = 300
ORIGEM_Y = 115

FUNDO = (8, 9, 25)
BRANCO = (240, 245, 255)
ROXO = (170, 70, 255)
AZUL = (40, 210, 255)
ROSA = (255, 55, 160)
AMARELO = (255, 220, 80)
CINZA = (130, 140, 170)

# PEÇAS
PECAS = [
    {"forma": [[1, 1, 1, 1]], "cor": (40, 210, 255)},
    {"forma": [[1, 1], [1, 1]], "cor": (255, 220, 80)},
    {"forma": [[0, 1, 0], [1, 1, 1]], "cor": (170, 70, 255)},
    {"forma": [[1, 0, 0], [1, 1, 1]], "cor": (255, 140, 50)},
    {"forma": [[0, 0, 1], [1, 1, 1]], "cor": (50, 100, 255)},
    {"forma": [[0, 1, 1], [1, 1, 0]], "cor": (70, 220, 130)},
    {"forma": [[1, 1, 0], [0, 1, 1]], "cor": (255, 70, 130)}
]

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJETO_DIR = os.path.abspath(os.path.join(_BASE_DIR, ".."))

CAMINHOS_MUSICA_JOGO = [
    os.path.join(_PROJETO_DIR, "musicas", "tetris_jogo.ogg"),
    os.path.join(_PROJETO_DIR, "musicas", "tetris_jogo.mp3"),
    os.path.join(_PROJETO_DIR, "musicas", "jogo.ogg"),
    os.path.join(_PROJETO_DIR, "musicas", "jogo.mp3"),
]

# VARIÁVEIS GLOBAIS
tabuleiro = None

peca_atual = None
proxima_peca = None
peca_guardada = None

pode_guardar = True

pontuacao = 0
recorde = carregar_recorde("tetris")
linhas_totais = 0
nivel = 1

fase = "menu"
ultimo_movimento = 0

animacao_linhas = False
linhas_completas = []
inicio_animacao_linhas = 0

destrocos = []

texto_pontuacao = None
tempo_texto_pontuacao = 0

# ÁUDIO (SFX + MÚSICA NO JOGO)
_sons = {}
_rng_som = random.Random(2026)
mudo = False
musica_no_jogo = True
_faixa_atual = None


def _sintetizar_som(duracao, freq_ini, freq_fim, ruido=0.0, forca=0.4, onda="quadrada"):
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
        ataque = min(1.0, i / max(1, min(160, n // 4)))
        decair = min(1.0, (n - i) / max(1, n * 0.7))
        amostra = int(max(-32767, min(32767, v * ataque * decair * forca * 32000)))
        amostras.extend([amostra] * canais)
    return pygame.mixer.Sound(buffer=amostras.tobytes())


def _criar_sons():
    if _sons or not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    receita = {
        "mover": (0.04, 340, 260, 0.0, 0.20, "quadrada"),
        "girar": (0.06, 420, 660, 0.0, 0.25, "quadrada"),
        "guarda": (0.09, 520, 360, 0.0, 0.28, "seno"),
        "fixar": (0.07, 190, 95, 0.25, 0.30, "serra"),
        "linha": (0.22, 520, 1040, 0.05, 0.42, "quadrada"),
        "tetris": (0.36, 440, 1320, 0.08, 0.50, "quadrada"),
        "game_over": (0.45, 280, 65, 0.20, 0.46, "serra"),
    }
    for chave, args in receita.items():
        som = _sintetizar_som(*args)
        if som is not None:
            _sons[chave] = som


def _tocar_som(chave, volume=0.45):
    if mudo:
        return
    if not _sons:
        _criar_sons()
    som = _sons.get(chave)
    if som is not None:
        som.set_volume(max(0.0, min(1.0, volume)))
        som.play()


def _encontrar_arquivo(caminhos):
    for caminho in caminhos:
        if os.path.isfile(caminho):
            return caminho
    return None


def _atualizar_musica():
    global _faixa_atual
    if not pygame.mixer.get_init():
        return

    if mudo or fase == "menu" or not musica_no_jogo:
        pygame.mixer.music.stop()
        _faixa_atual = None
        return

    if fase in ("jogando", "pausado"):
        alvo = _encontrar_arquivo(CAMINHOS_MUSICA_JOGO)
    else:
        alvo = _faixa_atual

    if alvo is None:
        pygame.mixer.music.stop()
        _faixa_atual = None
        return

    if alvo != _faixa_atual:
        try:
            pygame.mixer.music.load(alvo)
            pygame.mixer.music.set_volume(0.38)
            pygame.mixer.music.play(-1)
            _faixa_atual = alvo
        except pygame.error:
            _faixa_atual = None
            return

    if fase == "pausado":
        pygame.mixer.music.pause()
    else:
        pygame.mixer.music.unpause()
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(-1)


# TABULEIRO
def criar_tabuleiro():
    return [
        [None for _ in range(COLUNAS)]
        for _ in range(LINHAS)
    ]


# PEÇAS
def criar_peca():
    modelo = random.choice(PECAS)

    return {
        "forma": [linha.copy() for linha in modelo["forma"]],
        "cor": modelo["cor"],
        "x": COLUNAS // 2 - 2,
        "y": 0
    }


def guardar_peca():
    global peca_atual, proxima_peca
    global peca_guardada, pode_guardar

    if fase != "jogando" or not pode_guardar:
        return

    if peca_guardada is None:
        peca_guardada = peca_atual
        peca_atual = proxima_peca
        proxima_peca = criar_peca()

    else:
        peca_atual, peca_guardada = peca_guardada, peca_atual

    peca_atual["x"] = (
        COLUNAS - len(peca_atual["forma"][0])
    ) // 2

    peca_atual["y"] = 0

    pode_guardar = False
    _tocar_som("guarda", 0.30)


# MOVIMENTAÇÃO
def pode_mover(tabuleiro, peca, dx, dy, nova_forma=None):

    forma = nova_forma if nova_forma is not None else peca["forma"]

    for y, linha in enumerate(forma):
        for x, bloco in enumerate(linha):

            if not bloco:
                continue

            novo_x = peca["x"] + x + dx
            novo_y = peca["y"] + y + dy

            if novo_x < 0 or novo_x >= COLUNAS:
                return False

            if novo_y >= LINHAS:
                return False

            if novo_y >= 0 and tabuleiro[novo_y][novo_x] is not None:
                return False

    return True


def mover_peca(tabuleiro, peca, dx, dy):

    if pode_mover(tabuleiro, peca, dx, dy):
        peca["x"] += dx
        peca["y"] += dy
        return True

    return False


def rotacionar_peca(tabuleiro, peca):

    forma_original = peca["forma"]

    nova_forma = [
        list(linha)
        for linha in zip(*forma_original[::-1])
    ]

    if pode_mover(tabuleiro, peca, 0, 0, nova_forma):
        peca["forma"] = nova_forma
        _tocar_som("girar", 0.25)
        return True

    return False


def fixar_peca(tabuleiro, peca):

    for y, linha in enumerate(peca["forma"]):
        for x, bloco in enumerate(linha):

            if bloco:
                px = peca["x"] + x
                py = peca["y"] + y

                if 0 <= py < LINHAS:
                    tabuleiro[py][px] = peca["cor"]
    _tocar_som("fixar", 0.28)


# PONTUAÇÃO E NÍVEL
def calcular_pontos(linhas_removidas):

    tabela = {
        1: 100,
        2: 300,
        3: 500,
        4: 800
    }

    return tabela.get(linhas_removidas, 0)


def calcular_velocidade(nivel):
    return max(100, 700 - (nivel - 1) * 60)


def atualizar_nivel(linhas_totais):
    return (linhas_totais // 10) + 1


def remover_linhas(tabuleiro):

    novas_linhas = []
    linhas_removidas = 0

    for linha in tabuleiro:

        if all(bloco is not None for bloco in linha):
            linhas_removidas += 1

        else:
            novas_linhas.append(linha)

    while len(novas_linhas) < LINHAS:
        novas_linhas.insert(
            0,
            [None for _ in range(COLUNAS)]
        )

    return novas_linhas, linhas_removidas


def verificar_game_over(tabuleiro):

    return any(
        tabuleiro[0][x] is not None
        for x in range(COLUNAS)
    )


# RANKING
def pontuacao_entra_no_ranking(pontos):

    ranking = carregar_ranking("tetris")

    if pontos <= 0:
        return False

    if len(ranking) < 10:
        return True

    return pontos > ranking[-1]["pontos"]


def encerrar_partida():

    global fase, recorde

    # Evita registrar a mesma partida mais de uma vez.
    if fase == "fim":
        return

    if pontuacao_entra_no_ranking(pontuacao):
        registrar_pontuacao("tetris", pontuacao)

    recorde = carregar_recorde("tetris")
    fase = "fim"
    _tocar_som("game_over", 0.48)


# EFEITOS DE DESTRUIÇÃO
def criar_destrocos(linhas):

    for y in linhas:
        for x in range(COLUNAS):

            cor = tabuleiro[y][x]

            if cor is None:
                continue

            px = ORIGEM_X + x * TAMANHO_BLOCO
            py = ORIGEM_Y + y * TAMANHO_BLOCO

            partes = [
                (0, 0),
                (13, 0),
                (0, 13),
                (13, 13)
            ]

            for dx, dy in partes:

                destrocos.append({
                    "x": px + dx,
                    "y": py + dy,
                    "vx": random.uniform(-3.5, 3.5),
                    "vy": random.uniform(-5, -1),
                    "cor": cor,
                    "tamanho": 12,
                    "vida": 45
                })


def desenhar_destrocos(tela):

    for p in destrocos[:]:

        p["x"] += p["vx"]
        p["y"] += p["vy"]

        p["vy"] += 0.25
        p["vx"] *= 0.99

        p["vida"] -= 1

        if p["vida"] <= 0:
            destrocos.remove(p)
            continue

        alpha = int(255 * (p["vida"] / 45))

        tamanho = p["tamanho"]

        fragmento = pygame.Surface(
            (tamanho, tamanho),
            pygame.SRCALPHA
        )

        fragmento.fill((*p["cor"], alpha))

        tela.blit(
            fragmento,
            (int(p["x"]), int(p["y"]))
        )


# DESENHO
def escrever_tetris(tela, texto, fonte, cor, x, y):

    imagem = fonte.render(texto, True, cor)
    retangulo = imagem.get_rect(center=(x, y))

    tela.blit(imagem, retangulo)


def desenhar_bloco(tela, x, y, cor, tamanho=TAMANHO_BLOCO):

    retangulo = pygame.Rect(x, y, tamanho, tamanho)

    pygame.draw.rect(tela, cor, retangulo)

    pygame.draw.line(
        tela,
        BRANCO,
        (x + 3, y + 2),
        (x + tamanho - 4, y + 2),
        2
    )

    cor_sombra = tuple(max(0, c - 65) for c in cor)

    pygame.draw.line(
        tela,
        cor_sombra,
        (x + 3, y + tamanho - 2),
        (x + tamanho - 4, y + tamanho - 2),
        2
    )

    pygame.draw.rect(
        tela,
        (20, 20, 45),
        retangulo,
        1,
        border_radius=3
    )


def desenhar_tabuleiro(tela, tabuleiro, origem_x, origem_y):

    for y, linha in enumerate(tabuleiro):

        if animacao_linhas and y in linhas_completas:
            continue

        for x, bloco in enumerate(linha):

            px = origem_x + x * TAMANHO_BLOCO
            py = origem_y + y * TAMANHO_BLOCO

            if bloco is not None:
                desenhar_bloco(tela, px, py, bloco)

            else:
                pygame.draw.rect(
                    tela,
                    (17, 20, 42),
                    (
                        px,
                        py,
                        TAMANHO_BLOCO - 1,
                        TAMANHO_BLOCO - 1
                    ),
                    1
                )


def desenhar_peca(tela, peca, origem_x, origem_y):

    for y, linha in enumerate(peca["forma"]):
        for x, bloco in enumerate(linha):

            if bloco:

                px = origem_x + (
                    peca["x"] + x
                ) * TAMANHO_BLOCO

                py = origem_y + (
                    peca["y"] + y
                ) * TAMANHO_BLOCO

                desenhar_bloco(
                    tela,
                    px,
                    py,
                    peca["cor"]
                )


def desenhar_proxima(tela):

    forma = proxima_peca["forma"]
    cor = proxima_peca["cor"]

    largura = len(forma[0]) * TAMANHO_BLOCO
    altura = len(forma) * TAMANHO_BLOCO

    inicio_x = 590 + (140 - largura) // 2
    inicio_y = 225 + (100 - altura) // 2

    for y, linha in enumerate(forma):
        for x, bloco in enumerate(linha):

            if bloco:
                desenhar_bloco(
                    tela,
                    inicio_x + x * TAMANHO_BLOCO,
                    inicio_y + y * TAMANHO_BLOCO,
                    cor
                )


def desenhar_guardada(tela):

    if peca_guardada is None:
        return

    forma = peca_guardada["forma"]
    cor = peca_guardada["cor"]

    largura = len(forma[0]) * TAMANHO_BLOCO
    altura = len(forma) * TAMANHO_BLOCO

    inicio_x = 590 + (140 - largura) // 2
    inicio_y = 350 + (100 - altura) // 2

    for y, linha in enumerate(forma):
        for x, bloco in enumerate(linha):

            if bloco:
                desenhar_bloco(
                    tela,
                    inicio_x + x * TAMANHO_BLOCO,
                    inicio_y + y * TAMANHO_BLOCO,
                    cor
                )


# PREPARAR PARTIDA
def preparar_partida():

    global tabuleiro
    global peca_atual, proxima_peca
    global pontuacao, linhas_totais, nivel, recorde
    global ultimo_movimento, fase
    global peca_guardada, pode_guardar
    global animacao_linhas, linhas_completas
    global destrocos, texto_pontuacao

    tabuleiro = criar_tabuleiro()

    peca_atual = criar_peca()
    proxima_peca = criar_peca()

    pontuacao = 0
    linhas_totais = 0
    nivel = 1

    peca_guardada = None
    pode_guardar = True

    animacao_linhas = False
    linhas_completas = []
    destrocos = []

    texto_pontuacao = None
    recorde = carregar_recorde("tetris")

    ultimo_movimento = pygame.time.get_ticks()

    fase = "jogando"
    _atualizar_musica()


def iniciar():

    global fase

    _criar_sons()
    pygame.key.set_repeat(180, 70)

    preparar_partida()

    fase = "menu"
    _atualizar_musica()


# ATUALIZAÇÃO DO JOGO
def atualizar_jogo():

    global peca_atual, proxima_peca
    global pontuacao, recorde
    global linhas_totais, nivel
    global ultimo_movimento, fase
    global pode_guardar
    global animacao_linhas, linhas_completas
    global inicio_animacao_linhas
    global texto_pontuacao, tempo_texto_pontuacao

    agora = pygame.time.get_ticks()

    if animacao_linhas:

        if agora - inicio_animacao_linhas < 400:
            return

        tabuleiro_atualizado, linhas = remover_linhas(tabuleiro)

        pontos_ganhos = calcular_pontos(linhas) * nivel

        pontuacao += pontos_ganhos
        linhas_totais += linhas

        recorde = max(recorde, pontuacao)

        nivel = atualizar_nivel(linhas_totais)

        texto_pontuacao = f"+{pontos_ganhos}"
        tempo_texto_pontuacao = agora

        tabuleiro[:] = tabuleiro_atualizado

        animacao_linhas = False
        linhas_completas = []

        if verificar_game_over(tabuleiro):
            encerrar_partida()
            return

        peca_atual = proxima_peca
        proxima_peca = criar_peca()

        pode_guardar = True
        ultimo_movimento = agora

        if not pode_mover(tabuleiro, peca_atual, 0, 0):
            encerrar_partida()

        return

    velocidade = calcular_velocidade(nivel)

    if agora - ultimo_movimento < velocidade:
        return

    ultimo_movimento = agora

    if mover_peca(tabuleiro, peca_atual, 0, 1):
        return

    fixar_peca(tabuleiro, peca_atual)

    linhas_completas = [
        y for y, linha in enumerate(tabuleiro)
        if all(bloco is not None for bloco in linha)
    ]

    if linhas_completas:

        criar_destrocos(linhas_completas)

        animacao_linhas = True
        inicio_animacao_linhas = agora
        _tocar_som("tetris" if len(linhas_completas) >= 4 else "linha", 0.45)

        return

    if verificar_game_over(tabuleiro):
        encerrar_partida()
        return

    peca_atual = proxima_peca
    proxima_peca = criar_peca()

    pode_guardar = True

    if not pode_mover(tabuleiro, peca_atual, 0, 0):
        encerrar_partida()


# CONTROLES
def tratar_evento(evento):

    global fase, ultimo_movimento
    global pontuacao, mudo, musica_no_jogo

    if evento.type != pygame.KEYDOWN:
        return

    if evento.key == pygame.K_m:
        mudo = not mudo
        _atualizar_musica()
        return

    if evento.key == pygame.K_n:
        musica_no_jogo = not musica_no_jogo
        _atualizar_musica()
        return

    # MENU
    if fase == "menu":

        if evento.key == pygame.K_RETURN:
            fase = "jogando"
            ultimo_movimento = pygame.time.get_ticks()
            _atualizar_musica()

        return

    # GAME OVER
    if fase == "fim":

        if evento.key == pygame.K_RETURN:
            preparar_partida()

        elif evento.key == pygame.K_ESCAPE:
            fase = "menu"
            _atualizar_musica()

        return

    # PAUSA
    if evento.key == pygame.K_p:

        if fase == "jogando":
            fase = "pausado"
            _atualizar_musica()

        elif fase == "pausado":
            fase = "jogando"
            ultimo_movimento = pygame.time.get_ticks()
            _atualizar_musica()

        return

    if fase == "pausado":
        return

    if fase != "jogando":
        return

    # MOVIMENTAÇÃO
    if evento.key in (pygame.K_LEFT, pygame.K_a):
        if mover_peca(tabuleiro, peca_atual, -1, 0):
            _tocar_som("mover", 0.20)

    elif evento.key in (pygame.K_RIGHT, pygame.K_d):
        if mover_peca(tabuleiro, peca_atual, 1, 0):
            _tocar_som("mover", 0.20)

    elif evento.key in (pygame.K_DOWN, pygame.K_s):

        if mover_peca(tabuleiro, peca_atual, 0, 1):
            pontuacao += 1

    # ROTAÇÃO
    elif evento.key in (pygame.K_UP, pygame.K_w, pygame.K_x):
        rotacionar_peca(tabuleiro, peca_atual)

    # HOLD
    elif evento.key == pygame.K_c:
        guardar_peca()


# TELA PRINCIPAL
def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):

    tela.fill(FUNDO)
    _atualizar_musica()

    largura_tela, altura_tela = tela.get_size()

    # FUNDO
    for x in range(0, largura_tela, 50):

        pygame.draw.line(
            tela,
            (13, 17, 38),
            (x, 0),
            (x, altura_tela),
            1
        )

    escrever_tetris(
        tela, "TETRIS",
        fonte_titulo, ROXO,
        largura_tela // 2, 55
    )

    # ATUALIZAÇÃO
    if fase == "jogando":
        atualizar_jogo()

    # TABULEIRO
    pygame.draw.rect(
        tela,
        (30, 20, 65),
        (
            ORIGEM_X - 5,
            ORIGEM_Y - 5,
            COLUNAS * TAMANHO_BLOCO + 10,
            LINHAS * TAMANHO_BLOCO + 10
        ),
        2
    )

    desenhar_tabuleiro(
        tela,
        tabuleiro,
        ORIGEM_X,
        ORIGEM_Y
    )

    if (
        peca_atual is not None
        and fase != "menu"
        and not animacao_linhas
    ):

        desenhar_peca(
            tela,
            peca_atual,
            ORIGEM_X,
            ORIGEM_Y
        )

    # DESTROÇOS
    desenhar_destrocos(tela)

    # PONTUAÇÃO FLUTUANTE
    if texto_pontuacao is not None:

        tempo_passado = pygame.time.get_ticks() - tempo_texto_pontuacao

        if tempo_passado < 1000:

            superficie = fonte_pixel.render(
                texto_pontuacao,
                True,
                AMARELO
            )

            pos_y = ORIGEM_Y + 200 - tempo_passado * 0.06

            alpha = max(
                0,
                255 - int(255 * tempo_passado / 1000)
            )

            superficie.set_alpha(alpha)

            retangulo = superficie.get_rect(
                center=(
                    ORIGEM_X + (COLUNAS * TAMANHO_BLOCO) // 2,
                    int(pos_y)
                )
            )

            tela.blit(superficie, retangulo)

    # PAINEL LATERAL
    painel_x = 590

    escrever_tetris(
        tela, "PROXIMA",
        fonte_pequena, AZUL,
        painel_x + 70, 170
    )

    pygame.draw.rect(
        tela, (25, 25, 55),
        (painel_x, 190, 140, 120),
        border_radius=5
    )

    pygame.draw.rect(
        tela, ROXO,
        (painel_x, 190, 140, 120),
        2, border_radius=5
    )

    if proxima_peca is not None:
        desenhar_proxima(tela)

    escrever_tetris(
        tela, "HOLD",
        fonte_pequena, ROXO,
        painel_x + 70, 325
    )

    pygame.draw.rect(
        tela, (25, 25, 55),
        (painel_x, 345, 140, 110),
        border_radius=5
    )

    pygame.draw.rect(
        tela, ROXO,
        (painel_x, 345, 140, 110),
        2, border_radius=5
    )

    desenhar_guardada(tela)

    # PONTUAÇÃO
    escrever_tetris(
        tela, "PONTOS",
        fonte_pequena, BRANCO,
        painel_x + 70, 480
    )

    escrever_tetris(
        tela, str(pontuacao),
        fonte_pixel, AMARELO,
        painel_x + 70, 505
    )

    escrever_tetris(
        tela, "RECORDE",
        fonte_pequena, BRANCO,
        painel_x + 70, 535
    )

    escrever_tetris(
        tela, str(recorde),
        fonte_pixel, AZUL,
        painel_x + 70, 560
    )

    escrever_tetris(
        tela, "NIVEL",
        fonte_pequena, BRANCO,
        painel_x + 70, 590
    )

    escrever_tetris(
        tela, str(nivel),
        fonte_pixel, ROSA,
        painel_x + 70, 615
    )

    # CONTROLES
    escrever_tetris(
        tela, "A/D: MOVER",
        fonte_pequena, BRANCO,
        largura_tela // 2, 645
    )

    escrever_tetris(
        tela, "W: GIRAR  S: DESCER  C: HOLD  P: PAUSAR",
        fonte_pequena, AZUL,
        largura_tela // 2, 675
    )

    # MENU
    if fase == "menu":

        pygame.draw.rect(
            tela, (12, 12, 35),
            (250, 250, 500, 200),
            border_radius=8
        )

        pygame.draw.rect(
            tela, ROXO,
            (250, 250, 500, 200),
            3, border_radius=8
        )

        escrever_tetris(
            tela, "PRONTO PARA JOGAR?",
            fonte_pixel, BRANCO,
            largura_tela // 2, 295
        )

        escrever_tetris(
            tela, "ENTER: JOGAR",
            fonte_pequena, AZUL,
            largura_tela // 2, 345
        )

    # PAUSADO
    elif fase == "pausado":

        escrever_tetris(
            tela, "JOGO PAUSADO",
            fonte_titulo, AMARELO,
            largura_tela // 2, altura_tela // 2
        )

        escrever_tetris(
            tela, "PRESSIONE P PARA VOLTAR",
            fonte_pequena, BRANCO,
            largura_tela // 2, altura_tela // 2 + 55
        )

    # GAME OVER
    elif fase == "fim":

        pygame.draw.rect(
            tela, (12, 12, 35),
            (250, 250, 500, 200),
            border_radius=8
        )

        pygame.draw.rect(
            tela, ROSA,
            (250, 250, 500, 200),
            3, border_radius=8
        )

        escrever_tetris(
            tela, "GAME OVER",
            fonte_titulo, ROSA,
            largura_tela // 2, 295
        )

        escrever_tetris(
            tela, f"PONTOS: {pontuacao}",
            fonte_pixel, BRANCO,
            largura_tela // 2, 345
        )

        escrever_tetris(
            tela, "ENTER: JOGAR NOVAMENTE",
            fonte_pequena, AZUL,
            largura_tela // 2, 395
        )