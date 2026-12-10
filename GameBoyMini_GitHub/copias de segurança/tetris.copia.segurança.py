
import pygame
import random
import json
import math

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


# VARIÁVEIS GLOBAIS
tabuleiro = None

peca_atual = None
proxima_peca = None
peca_guardada = None

pode_guardar = True

pontuacao = 0
recorde = 0
linhas_totais = 0
nivel = 1

fase = "menu"
ultimo_movimento = 0

nome_digitado = ""
pontuacao_pendente = 0

animacao_linhas = False
linhas_completas = []
inicio_animacao_linhas = 0

destrocos = []

texto_pontuacao = None
tempo_texto_pontuacao = 0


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

    global fase
    global nome_digitado
    global pontuacao_pendente

    pontuacao_pendente = pontuacao
    nome_digitado = ""

    if pontuacao_entra_no_ranking(pontuacao):
        fase = "nome"

    else:
        fase = "fim"


def confirmar_nome():

    global fase, recorde

    nome = nome_digitado.strip()

    if not nome:
        nome = "JOGADOR"

    registrar_pontuacao(
        "tetris",
        pontuacao_pendente,
        nome
    )

    recorde = carregar_recorde("tetris")

    fase = "fim"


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
    global pontuacao, linhas_totais, nivel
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

    ultimo_movimento = pygame.time.get_ticks()

    fase = "jogando"


def iniciar():

    global fase

    pygame.key.set_repeat(180, 70)

    preparar_partida()

    fase = "menu"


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

        nivel_anterior = nivel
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
    global pontuacao, nome_digitado

    if evento.type != pygame.KEYDOWN:
        return

    # MENU
    if fase == "menu":

        if evento.key == pygame.K_RETURN:
            fase = "jogando"
            ultimo_movimento = pygame.time.get_ticks()

        elif evento.key == pygame.K_r:
            fase = "recordes"

        return

    # RANKING
    if fase == "recordes":

        if evento.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            fase = "menu"

        return

    # DIGITAÇÃO DO NOME
    if fase == "nome":

        if evento.key == pygame.K_RETURN:
            confirmar_nome()

        elif evento.key == pygame.K_BACKSPACE:
            nome_digitado = nome_digitado[:-1]

        elif evento.unicode and len(nome_digitado) < 12:

            caractere = evento.unicode

            if caractere.isalnum() or caractere == " ":
                nome_digitado += caractere.upper()

        return

    # GAME OVER
    if fase == "fim":

        if evento.key == pygame.K_RETURN:
            preparar_partida()

        elif evento.key == pygame.K_r:
            fase = "recordes"

        elif evento.key == pygame.K_ESCAPE:
            fase = "menu"

        return

    # PAUSA
    if evento.key == pygame.K_p:

        if fase == "jogando":
            fase = "pausado"

        elif fase == "pausado":
            fase = "jogando"
            ultimo_movimento = pygame.time.get_ticks()

        return

    if fase == "pausado":
        return

    if fase != "jogando":
        return

    # MOVIMENTAÇÃO
    if evento.key in (pygame.K_LEFT, pygame.K_a):
        mover_peca(tabuleiro, peca_atual, -1, 0)

    elif evento.key in (pygame.K_RIGHT, pygame.K_d):
        mover_peca(tabuleiro, peca_atual, 1, 0)

    elif evento.key in (pygame.K_DOWN, pygame.K_s):

        if mover_peca(tabuleiro, peca_atual, 0, 1):
            pontuacao += 1

    # ROTAÇÃO
    elif evento.key in (pygame.K_UP, pygame.K_w, pygame.K_x):
        rotacionar_peca(tabuleiro, peca_atual)

    # HOLD
    elif evento.key == pygame.K_c:
        guardar_peca()


# TELA DE RANKING
def desenhar_ranking(tela, fonte_titulo, fonte_pixel, fonte_pequena):

    largura_tela = tela.get_width()

    escrever_tetris(
        tela, "TOP 10 - TETRIS",
        fonte_titulo, ROXO,
        largura_tela // 2, 65
    )

    ranking = carregar_ranking("tetris")

    if not ranking:

        escrever_tetris(
            tela, "NENHUM RECORDE AINDA",
            fonte_pixel, CINZA,
            largura_tela // 2, 300
        )

    else:

        for i in range(10):

            y = 145 + i * 43

            if i < len(ranking):

                jogador = ranking[i]["nome"]
                pontos = ranking[i]["pontos"]

            else:

                jogador = "---"
                pontos = "---"

            if i == 0:
                cor = AMARELO
            elif i == 1:
                cor = BRANCO
            elif i == 2:
                cor = (220, 150, 90)
            else:
                cor = CINZA

            escrever_tetris(
                tela, f"{i + 1}º",
                fonte_pixel, cor,
                300, y
            )

            escrever_tetris(
                tela, jogador,
                fonte_pequena, BRANCO,
                500, y
            )

            escrever_tetris(
                tela, str(pontos),
                fonte_pixel, AZUL,
                700, y
            )

    escrever_tetris(
        tela, "ESC: VOLTAR",
        fonte_pequena, ROSA,
        largura_tela // 2, 640
    )


# TELA PRINCIPAL
def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):

    tela.fill(FUNDO)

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

    # TELA DE RANKING
    if fase == "recordes":

        desenhar_ranking(
            tela,
            fonte_titulo,
            fonte_pixel,
            fonte_pequena
        )

        return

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

        escrever_tetris(
            tela, "R: RECORDES",
            fonte_pequena, AMARELO,
            largura_tela // 2, 390
        )

    # DIGITAÇÃO DO NOME
    elif fase == "nome":

        pygame.draw.rect(
            tela, (12, 12, 35),
            (200, 240, 600, 220),
            border_radius=8
        )

        pygame.draw.rect(
            tela, AMARELO,
            (200, 240, 600, 220),
            3, border_radius=8
        )

        escrever_tetris(
            tela, "NOVO RECORDE!",
            fonte_titulo, AMARELO,
            largura_tela // 2, 285
        )

        escrever_tetris(
            tela, f"PONTOS: {pontuacao_pendente}",
            fonte_pixel, BRANCO,
            largura_tela // 2, 335
        )

        escrever_tetris(
            tela, "DIGITE SEU NOME:",
            fonte_pequena, AZUL,
            largura_tela // 2, 375
        )

        nome_exibido = nome_digitado + "_"

        escrever_tetris(
            tela, nome_exibido,
            fonte_pixel, ROSA,
            largura_tela // 2, 415
        )

        escrever_tetris(
            tela, "ENTER: CONFIRMAR",
            fonte_pequena, BRANCO,
            largura_tela // 2, 500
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

        escrever_tetris(
            tela, "R: VER RECORDES",
            fonte_pequena, AMARELO,
            largura_tela // 2, 425
        )
