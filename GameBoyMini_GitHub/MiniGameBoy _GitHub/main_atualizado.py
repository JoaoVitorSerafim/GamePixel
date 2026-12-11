
import pygame
import sys
import math

from jogos import jokenpo, impar_ou_par, snake, tetris, space_invaders, doom
from sistemas.recordes import (
    carregar_nome_jogador,
    salvar_nome_jogador,
    carregar_ranking
)

pygame.init()

# CONFIGURACAO
LARGURA = 1000
ALTURA = 700

fullscreen = False

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("PIXEL STATION - ARCADE")

relogio = pygame.time.Clock()

# CORES
FUNDO = (8, 9, 25)
BRANCO = (240, 245, 255)
ROXO = (170, 70, 255)
AZUL = (40, 210, 255)
ROSA = (255, 55, 160)
CINZA = (130, 140, 170)
AMARELO = (255, 220, 80)

# FONTES
fonte_pixel = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 18
)

fonte_titulo = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 30
)

fonte_pequena = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 10
)

# JOGOS
jogos = [
    {
        "nome": "JOKENPO",
        "cor": (190, 45, 90),
        "icone": "jokenpo",
        "descricao": "PEDRA, PAPEL OU TESOURA"
    },
    {
        "nome": "IMPAR OU PAR",
        "cor": (220, 130, 35),
        "icone": "impar",
        "descricao": "DESAFIE O COMPUTADOR"
    },
    {
        "nome": "SNAKE",
        "cor": (40, 150, 95),
        "icone": "snake",
        "descricao": "COMA E BATA SEU RECORDE"
    },
    {
        "nome": "TETRIS",
        "cor": (110, 65, 200),
        "icone": "tetris",
        "descricao": "ENCAIXE OS BLOCOS"
    },
    {
        "nome": "SPACE INVADERS",
        "cor": (35, 110, 190),
        "icone": "space",
        "descricao": "DEFENDA A GALAXIA"
    },
    {
        "nome": "DOOM",
        "cor": (180, 35, 35),
        "icone": "doom",
        "descricao": "SOBREVIVA AOS MONSTROS"
    }
]

selecionado = 0
posicao_atual = 0.0
animacao = 0

# CONTROLE DE TELAS
tela_atual = "inicio"
jogo_em_execucao = None

opcao_inicio = 0

nome_jogador = carregar_nome_jogador()
nome_em_edicao = nome_jogador

jogo_recordes = 0

jogos_recordes = [
    ("JOKENPO", "jokenpo"),
    ("IMPAR OU PAR", "impar_ou_par"),
    ("SNAKE", "snake"),
    ("TETRIS", "tetris"),
    ("SPACE INVADERS", "space_invaders")
]


# TEXTO
def escrever(texto, fonte, cor, x, y):
    imagem = fonte.render(texto, True, cor)
    retangulo = imagem.get_rect(center=(x, y))
    tela.blit(imagem, retangulo)


# FUNDO COM ESTRELAS
estrelas = []

for i in range(70):
    estrelas.append([
        (i * 137) % LARGURA,
        (i * 83) % ALTURA,
        (i % 2) + 1
    ])


def desenhar_fundo():
    tela.fill(FUNDO)

    for x, y, tamanho in estrelas:
        pygame.draw.rect(
            tela,
            (35, 40, 75),
            (x, y, tamanho, tamanho)
        )


# ICONES DOS JOGOS
def desenhar_icone(tipo, x, y, tamanho, cor):
    s = max(3, tamanho // 8)

    if tipo == "jokenpo":
        pygame.draw.rect(tela, cor, (x-s, y-s, 3*s, 4*s))
        pygame.draw.rect(tela, cor, (x-3*s, y, 2*s, 2*s))
        pygame.draw.rect(tela, cor, (x-s, y-3*s, s, 2*s))
        pygame.draw.rect(tela, cor, (x, y-4*s, s, 3*s))
        pygame.draw.rect(tela, cor, (x+s, y-3*s, s, 2*s))

    elif tipo == "impar":
        pygame.draw.rect(
            tela, cor,
            (x-3*s, y-3*s, 6*s, 6*s)
        )

        for px, py in [(-s, -s), (s, s)]:
            pygame.draw.rect(
                tela,
                FUNDO,
                (x+px, y+py, s, s)
            )

    elif tipo == "snake":
        blocos = [
            (-3, -2), (-1, -2), (-1, 0),
            (1, 0), (1, 2)
        ]

        for px, py in blocos:
            pygame.draw.rect(
                tela,
                cor,
                (x+px*s, y+py*s, 2*s, 2*s)
            )

    elif tipo == "tetris":
        blocos = [
            (-2, -1), (0, -1),
            (-2, 1), (-2, 3)
        ]

        for px, py in blocos:
            pygame.draw.rect(
                tela,
                cor,
                (x+px*s, y+py*s, 2*s, 2*s)
            )

    elif tipo == "space":
        pygame.draw.polygon(tela, cor, [
            (x, y-4*s),
            (x-3*s, y+3*s),
            (x, y+s),
            (x+3*s, y+3*s)
        ])


# PREVIAS ANIMADAS DOS JOGOS
def desenhar_previa(tipo, x, y, tamanho, tempo):

    if tipo == "doom":
        cy = y + int(math.sin(tempo * 3) * 4)
        for lado in (-1, 1):
            pygame.draw.polygon(tela, AMARELO, [
                (x + lado * 12, cy - 18),
                (x + lado * 36, cy - 38),
                (x + lado * 28, cy - 6)
            ])
        pygame.draw.circle(tela, (180, 35, 35), (x, cy), 28)
        brilho = AMARELO if int(tempo * 3) % 2 else BRANCO
        for lado in (-11, 11):
            pygame.draw.circle(tela, brilho, (x + lado, cy - 6), 6)
        pygame.draw.rect(tela, FUNDO, (x - 14, cy + 9, 28, 9))
        for dente in range(-12, 12, 8):
            pygame.draw.rect(tela, BRANCO, (x + dente, cy + 9, 4, 4))
        return

    if tipo == "jokenpo":

        indice = int(tempo * 1.5) % 3
        pulso = math.sin(tempo * 4) * 2
        cy = int(y + pulso)

        # SOMBRA
        pygame.draw.ellipse(
            tela,
            (20, 25, 50),
            (x - 25, cy + 25, 50, 9)
        )

        # PEDRA
        if indice == 0:

            pygame.draw.polygon(
                tela,
                (75, 85, 110),
                [
                    (x - 23, cy + 10),
                    (x - 25, cy - 8),
                    (x - 10, cy - 23),
                    (x + 12, cy - 20),
                    (x + 25, cy - 5),
                    (x + 20, cy + 15),
                    (x - 5, cy + 20)
                ]
            )

            pygame.draw.polygon(
                tela,
                (145, 155, 185),
                [
                    (x - 10, cy - 23),
                    (x + 12, cy - 20),
                    (x + 2, cy - 5),
                    (x - 18, cy - 5)
                ]
            )

            pygame.draw.polygon(
                tela,
                (100, 110, 140),
                [
                    (x - 18, cy - 5),
                    (x + 2, cy - 5),
                    (x + 20, cy + 15),
                    (x - 5, cy + 20),
                    (x - 23, cy + 10)
                ]
            )

            pygame.draw.line(
                tela,
                AZUL,
                (x - 10, cy - 23),
                (x + 12, cy - 20),
                2
            )

        # PAPEL
        elif indice == 1:

            pygame.draw.rect(
                tela,
                (100, 110, 145),
                (x - 17, cy - 22, 36, 46)
            )

            pygame.draw.rect(
                tela,
                (245, 245, 255),
                (x - 21, cy - 26, 36, 46)
            )

            pygame.draw.polygon(
                tela,
                (170, 185, 220),
                [
                    (x + 5, cy - 26),
                    (x + 15, cy - 16),
                    (x + 5, cy - 16)
                ]
            )

            pygame.draw.line(
                tela,
                AZUL,
                (x - 14, cy - 12),
                (x + 5, cy - 12),
                2
            )

            pygame.draw.line(
                tela,
                (150, 165, 200),
                (x - 14, cy),
                (x + 8, cy),
                2
            )

            pygame.draw.line(
                tela,
                (150, 165, 200),
                (x - 14, cy + 8),
                (x + 5, cy + 8),
                2
            )

        # TESOURA
        elif indice == 2:

            pygame.draw.polygon(
                tela,
                (190, 210, 235),
                [
                    (x - 3, cy + 2),
                    (x - 22, cy - 22),
                    (x - 17, cy - 25),
                    (x + 2, cy - 2)
                ]
            )

            pygame.draw.polygon(
                tela,
                (190, 210, 235),
                [
                    (x + 3, cy + 2),
                    (x + 22, cy - 22),
                    (x + 17, cy - 25),
                    (x - 2, cy - 2)
                ]
            )

            pygame.draw.circle(
                tela, ROSA,
                (x - 12, cy + 13), 10
            )

            pygame.draw.circle(
                tela, ROSA,
                (x + 12, cy + 13), 10
            )

            pygame.draw.circle(
                tela, FUNDO,
                (x - 12, cy + 13), 5
            )

            pygame.draw.circle(
                tela, FUNDO,
                (x + 12, cy + 13), 5
            )

            pygame.draw.circle(
                tela, AMARELO,
                (x, cy), 4
            )

    elif tipo == "impar":

        PELE = (222, 169, 125)
        SOMBRA = (145, 91, 65)
        CONTORNO = (75, 48, 42)

        etapa = int(tempo * 1.5)
        dedos_esquerda = etapa % 6
        dedos_direita = (etapa + 3) % 6

        movimento = int(math.sin(tempo * 4) * 2)

        def desenhar_mao(pos_x, pos_y, quantidade, espelhada):

            # BRACO
            pygame.draw.rect(
                tela, CONTORNO,
                (pos_x - 2, pos_y + 24, 24, 13)
            )

            pygame.draw.rect(
                tela, PELE,
                (pos_x, pos_y + 26, 20, 9)
            )

            # PALMA
            pygame.draw.rect(
                tela, CONTORNO,
                (pos_x, pos_y + 8, 24, 20)
            )

            pygame.draw.rect(
                tela, PELE,
                (pos_x + 2, pos_y + 10, 20, 16)
            )

            # DEDOS
            for i in range(quantidade):

                dx = pos_x + 2 + i * 4

                pygame.draw.rect(
                    tela, CONTORNO,
                    (dx, pos_y - 8, 6, 20)
                )

                pygame.draw.rect(
                    tela, PELE,
                    (dx + 2, pos_y - 6, 2, 16)
                )

            # POLEGAR
            if espelhada:
                polegar_x = pos_x + 20
            else:
                polegar_x = pos_x - 5

            pygame.draw.rect(
                tela, CONTORNO,
                (polegar_x, pos_y + 13, 9, 7)
            )

            pygame.draw.rect(
                tela, PELE,
                (polegar_x + 2, pos_y + 15, 5, 3)
            )

        # MAO ESQUERDA
        desenhar_mao(
            x - 43,
            y - 22 + movimento,
            dedos_esquerda,
            False
        )

        # MAO DIREITA
        desenhar_mao(
            x + 19,
            y - 22 - movimento,
            dedos_direita,
            True
        )

    elif tipo == "snake":

        tamanho_bloco = 10

        passo = int(tempo * 3) % 5

        corpo = [
            (x - 20, y),
            (x - 10, y),
            (x, y),
            (x, y - 10),
            (x + 10, y - 10)
        ]

        for i, (bx, by) in enumerate(corpo):

            deslocamento = passo * 2

            pygame.draw.rect(
                tela,
                AZUL if i == len(corpo) - 1 else (40, 180, 120),
                (
                    bx - deslocamento,
                    by,
                    tamanho_bloco,
                    tamanho_bloco
                )
            )

        # COMIDA
        comida_x = x + 25
        comida_y = y + int(math.sin(tempo * 3) * 8)

        pygame.draw.rect(
            tela,
            ROSA,
            (comida_x, comida_y, 9, 9)
        )

    elif tipo == "tetris":

        tamanho_bloco = 12

        queda = int(tempo * 12) % 35

        blocos_fixos = [
            (x - 35, y + 30),
            (x - 23, y + 30),
            (x + 22, y + 30),
            (x + 33, y + 30),
            (x + 33, y + 23)
        ]

        for bx, by in blocos_fixos:
            pygame.draw.rect(
                tela,
                (200, 60, 200),
                (bx, by, tamanho_bloco, tamanho_bloco)
            )

        peca = [
            (x - 12, y - 25 + queda),
            (x, y - 25 + queda),
            (x + 12, y - 25 + queda),
            (x + 12, y - 13 + queda)
        ]

        for bx, by in peca:
            pygame.draw.rect(
                tela,
                ROXO,
                (bx, by, tamanho_bloco, tamanho_bloco)
            )

    elif tipo == "space":

        movimento = math.sin(tempo * 2) * 12
        descida = int(tempo * 5) % 12

        # INVASOR 1
        pygame.draw.rect(
            tela, ROSA,
            (x - 25 + movimento, y - 25 + descida, 12, 8)
        )

        pygame.draw.rect(
            tela, ROSA,
            (x - 29 + movimento, y - 17 + descida, 20, 6)
        )

        # INVASOR 2
        pygame.draw.rect(
            tela, ROXO,
            (x + 12 - movimento, y - 25 + descida, 12, 8)
        )

        pygame.draw.rect(
            tela, ROXO,
            (x + 8 - movimento, y - 17 + descida, 20, 6)
        )

        # NAVE
        pygame.draw.polygon(
            tela, AZUL,
            [
                (x, y + 30),
                (x - 15, y + 48),
                (x, y + 42),
                (x + 15, y + 48)
            ]
        )

        # DISPARO
        tiro_y = y + 20 - int(tempo * 35) % 35

        pygame.draw.rect(
            tela, AMARELO,
            (x - 2, tiro_y, 4, 10)
        )

        pygame.draw.circle(
            tela, ROSA,
            (int(x + movimento), y - 25),
            5
        )


# EFEITO CRT
def desenhar_crt():
    largura_tela, altura_tela = tela.get_size()

    for y in range(0, altura_tela, 4):
        pygame.draw.line(
            tela,
            (15, 17, 35),
            (0, y),
            (largura_tela, y),
            1
        )


# LOOP PRINCIPAL
while True:

    relogio.tick(60)
    animacao += 0.05

    # EVENTOS DO TECLADO E DA JANELA
    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:

            if tela_atual == "jogo":
                modulos = {
                    "JOKENPO": jokenpo,
                    "IMPAR OU PAR": impar_ou_par,
                    "SNAKE": snake,
                    "TETRIS": tetris,
                    "SPACE INVADERS": space_invaders,
                    "DOOM": doom
                }
                modulos[jogo_em_execucao].tratar_evento(
                    pygame.event.Event(
                        pygame.KEYDOWN,
                        key=pygame.K_ESCAPE, unicode="", mod=0
                    )
                )

            pygame.quit()
            sys.exit()

        if evento.type == pygame.KEYDOWN:

            # TELA CHEIA
            if evento.key == pygame.K_f and tela_atual != "jogador":

                fullscreen = not fullscreen

                if fullscreen:
                    tela = pygame.display.set_mode(
                        (0, 0), pygame.FULLSCREEN
                    )
                else:
                    tela = pygame.display.set_mode(
                        (LARGURA, ALTURA)
                    )

            # MENU PRINCIPAL
            elif tela_atual == "inicio":

                if evento.key in (pygame.K_UP, pygame.K_w):
                    opcao_inicio = (opcao_inicio - 1) % 3

                elif evento.key in (pygame.K_DOWN, pygame.K_s):
                    opcao_inicio = (opcao_inicio + 1) % 3

                elif evento.key == pygame.K_RETURN:

                    if opcao_inicio == 0:
                        tela_atual = "jogos"

                    elif opcao_inicio == 1:
                        tela_atual = "recordes"

                    else:
                        nome_jogador = carregar_nome_jogador()
                        nome_em_edicao = nome_jogador
                        tela_atual = "jogador"

                elif evento.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            # CARROSSEL DE JOGOS
            elif tela_atual == "jogos":

                if evento.key == pygame.K_RIGHT:

                    if selecionado < len(jogos) - 1:
                        selecionado += 1

                elif evento.key == pygame.K_LEFT:

                    if selecionado > 0:
                        selecionado -= 1

                elif evento.key == pygame.K_RETURN:

                    jogo_em_execucao = jogos[selecionado]["nome"]
                    tela_atual = "jogo"

                    if jogo_em_execucao == "DOOM":
                        doom.iniciar()

                    elif jogo_em_execucao == "SPACE INVADERS":
                        space_invaders.iniciar()

                    elif jogo_em_execucao == "JOKENPO":
                        jokenpo.iniciar()

                    elif jogo_em_execucao == "IMPAR OU PAR":
                        impar_ou_par.iniciar()

                    elif jogo_em_execucao == "SNAKE":
                        snake.iniciar()

                    elif jogo_em_execucao == "TETRIS":
                        tetris.iniciar()

                elif evento.key == pygame.K_ESCAPE:
                    tela_atual = "inicio"

            # CONTROLES DURANTE O JOGO
            elif tela_atual == "jogo":

                # ENVIA O EVENTO AO JOGO ANTES DE SAIR
                if jogo_em_execucao == "DOOM":
                    doom.tratar_evento(evento)

                elif jogo_em_execucao == "SPACE INVADERS":
                    space_invaders.tratar_evento(evento)

                elif jogo_em_execucao == "JOKENPO":
                    jokenpo.tratar_evento(evento)

                elif jogo_em_execucao == "IMPAR OU PAR":
                    impar_ou_par.tratar_evento(evento)

                elif jogo_em_execucao == "SNAKE":
                    snake.tratar_evento(evento)

                elif jogo_em_execucao == "TETRIS":
                    tetris.tratar_evento(evento)

                # VOLTA AO CARROSSEL
                if evento.key == pygame.K_ESCAPE:
                    tela_atual = "jogos"
                    jogo_em_execucao = None

            # CADASTRO DO JOGADOR
            elif tela_atual == "jogador":

                if evento.key == pygame.K_RETURN:

                    nome_jogador = (
                        nome_em_edicao.strip().upper() or "JOGADOR"
                    )

                    salvar_nome_jogador(nome_jogador)

                    nome_em_edicao = nome_jogador
                    tela_atual = "inicio"

                elif evento.key == pygame.K_ESCAPE:

                    nome_em_edicao = nome_jogador
                    tela_atual = "inicio"

                elif evento.key == pygame.K_BACKSPACE:
                    nome_em_edicao = nome_em_edicao[:-1]

                elif evento.unicode and evento.unicode.isprintable():

                    caractere = evento.unicode.upper()

                    if caractere.isalnum() or caractere in " _-":

                        if len(nome_em_edicao) < 12:
                            nome_em_edicao += caractere

            # TELA DE RECORDES
            elif tela_atual == "recordes":

                if evento.key == pygame.K_RIGHT:
                    jogo_recordes = (
                        jogo_recordes + 1
                    ) % len(jogos_recordes)

                elif evento.key == pygame.K_LEFT:
                    jogo_recordes = (
                        jogo_recordes - 1
                    ) % len(jogos_recordes)

                elif evento.key == pygame.K_ESCAPE:
                    tela_atual = "inicio"

    # MOVIMENTO DO CARROSSEL
    if tela_atual == "jogos":
        posicao_atual += (
            selecionado - posicao_atual
        ) * 0.12

    # DESENHO DA TELA
    desenhar_fundo()

    largura_tela, altura_tela = tela.get_size()
    centro_x = largura_tela // 2

    # MENU PRINCIPAL
    if tela_atual == "inicio":

        escrever(
            "PIXEL STATION",
            fonte_titulo,
            ROXO,
            centro_x,
            100
        )

        escrever(
            "ARCADE SYSTEM",
            fonte_pequena,
            AZUL,
            centro_x,
            145
        )

        pygame.draw.line(
            tela,
            ROXO,
            (centro_x - 230, 185),
            (centro_x + 230, 185),
            2
        )

        opcoes = ["JOGAR", "RECORDES", "JOGADOR"]

        for i, opcao in enumerate(opcoes):

            y = 285 + i * 85

            if i == opcao_inicio:

                caixa = pygame.Rect(
                    centro_x - 190,
                    y - 25,
                    380,
                    55
                )

                brilho = int(100 + 50 * math.sin(animacao))

                pygame.draw.rect(
                    tela,
                    (brilho, 50, 255),
                    caixa,
                    2
                )

                cor = AMARELO

                escrever(
                    ">",
                    fonte_pixel,
                    ROSA,
                    centro_x - 145,
                    y + 2
                )

            else:
                cor = BRANCO

            escrever(
                opcao,
                fonte_pixel,
                cor,
                centro_x,
                y
            )

        escrever(
            "JOGADOR: " + nome_jogador,
            fonte_pequena,
            CINZA,
            centro_x,
            570
        )

        escrever(
            "UP / DOWN: SELECIONAR     ENTER: CONFIRMAR",
            fonte_pequena,
            AZUL,
            centro_x,
            635
        )

    # CADASTRO DO JOGADOR
    elif tela_atual == "jogador":

        escrever(
            "PERFIL DO JOGADOR",
            fonte_titulo,
            ROXO,
            centro_x,
            120
        )

        escrever(
            "ESCOLHA SEU NOME",
            fonte_pixel,
            AZUL,
            centro_x,
            235
        )

        caixa_nome = pygame.Rect(
            centro_x - 220,
            300,
            440,
            75
        )

        pygame.draw.rect(
            tela,
            (18, 20, 45),
            caixa_nome
        )

        pygame.draw.rect(
            tela,
            ROSA,
            caixa_nome,
            2
        )

        texto_nome = nome_em_edicao if nome_em_edicao else "_"

        escrever(
            texto_nome,
            fonte_pixel,
            AMARELO,
            centro_x,
            337
        )

        escrever(
            "NOME ATUAL: " + nome_jogador,
            fonte_pequena,
            CINZA,
            centro_x,
            430
        )

        escrever(
            "DIGITE SEU NOME (MAX. 12 CARACTERES)",
            fonte_pequena,
            BRANCO,
            centro_x,
            500
        )

        escrever(
            "ENTER: SALVAR     ESC: CANCELAR",
            fonte_pequena,
            AZUL,
            centro_x,
            600
        )

    # TELA DE RECORDES
    elif tela_atual == "recordes":

        nome_jogo, chave_jogo = jogos_recordes[jogo_recordes]
        ranking = carregar_ranking(chave_jogo)

        escrever(
            "HALL DA FAMA",
            fonte_titulo,
            ROXO,
            centro_x,
            75
        )

        escrever(
            nome_jogo,
            fonte_pixel,
            AMARELO,
            centro_x,
            145
        )

        pygame.draw.line(
            tela,
            ROXO,
            (centro_x - 300, 185),
            (centro_x + 300, 185),
            2
        )

        escrever(
            "< LEFT / RIGHT >",
            fonte_pequena,
            AZUL,
            centro_x,
            220
        )

        if ranking:

            for i, registro in enumerate(ranking[:10]):

                y = 270 + i * 31
                cor = AMARELO if i == 0 else BRANCO

                nome = str(
                    registro.get("nome", "JOGADOR")
                )[:12]

                pontos = registro.get("pontos", 0)

                escrever(
                    f"{i + 1:02d}. {nome}",
                    fonte_pequena,
                    cor,
                    centro_x - 90,
                    y
                )

                escrever(
                    str(pontos),
                    fonte_pequena,
                    AZUL,
                    centro_x + 150,
                    y
                )

        else:

            escrever(
                "AINDA NAO HA RECORDES",
                fonte_pixel,
                CINZA,
                centro_x,
                380
            )

        escrever(
            "ESC: VOLTAR",
            fonte_pequena,
            ROSA,
            centro_x,
            650
        )

    # CARROSSEL DE JOGOS
    elif tela_atual == "jogos":

        escrever(
            "PIXEL STATION",
            fonte_titulo,
            ROXO,
            centro_x,
            65
        )

        escrever(
            "INSERT COIN TO PLAY",
            fonte_pequena,
            AZUL,
            centro_x,
            115
        )

        pygame.draw.line(
            tela,
            ROXO,
            (centro_x - 320, 150),
            (centro_x + 320, 150),
            2
        )

        # CARDS
        for i, jogo in enumerate(jogos):

            distancia = i - posicao_atual

            x = centro_x + distancia * 260

            escala = max(
                0.55,
                1 - abs(distancia) * 0.22
            )

            largura = int(210 * escala)
            altura = int(250 * escala)

            y = 330 + int(abs(distancia) * 35)

            card = pygame.Rect(
                int(x - largura // 2),
                int(y - altura // 2),
                largura,
                altura
            )

            # BRILHO DO CARD SELECIONADO
            if i == selecionado:

                brilho = int(
                    100 + 50 * math.sin(animacao)
                )

                cor_brilho = (brilho, 50, 255)

                pygame.draw.rect(
                    tela,
                    cor_brilho,
                    card.inflate(12, 12),
                    border_radius=5
                )

            # CARD
            pygame.draw.rect(
                tela,
                (18, 20, 45),
                card
            )

            pygame.draw.rect(
                tela,
                jogo["cor"],
                card,
                3
            )

            # PREVIA ANIMADA
            desenhar_previa(
                jogo["icone"],
                int(x),
                int(y - 25),
                int(65 * escala),
                animacao
            )

            # NOME DO JOGO
            escrever(
                jogo["nome"],
                fonte_pequena,
                BRANCO,
                int(x),
                int(y + 75 * escala)
            )

        # INFORMACOES DO JOGO SELECIONADO
        jogo_atual = jogos[selecionado]

        escrever(
            jogo_atual["nome"],
            fonte_pixel,
            AMARELO,
            centro_x,
            540
        )

        escrever(
            jogo_atual["descricao"],
            fonte_pequena,
            CINZA,
            centro_x,
            580
        )

        # CONTROLES
        escrever(
            "< LEFT / RIGHT >",
            fonte_pequena,
            AZUL,
            centro_x - 150,
            650
        )

        escrever(
            "ENTER: PLAY",
            fonte_pequena,
            ROSA,
            centro_x + 100,
            650
        )

        escrever(
            "F: FULLSCREEN",
            fonte_pequena,
            AMARELO,
            centro_x + 330,
            650
        )

    # EXECUCAO DOS JOGOS
    elif tela_atual == "jogo":

        if jogo_em_execucao == "DOOM":
            doom.desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena)

        elif jogo_em_execucao == "SPACE INVADERS":

            space_invaders.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "JOKENPO":

            jokenpo.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "IMPAR OU PAR":

            impar_ou_par.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "SNAKE":

            snake.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "TETRIS":

            tetris.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        else:

            escrever(
                "PIXEL STATION",
                fonte_titulo,
                ROXO,
                centro_x,
                150
            )

            escrever(
                jogo_em_execucao,
                fonte_pixel,
                AMARELO,
                centro_x,
                300
            )

            escrever(
                "JOGO EM PREPARACAO",
                fonte_pequena,
                BRANCO,
                centro_x,
                370
            )

            escrever(
                "ESC: VOLTAR AO MENU",
                fonte_pequena,
                AZUL,
                centro_x,
                600
            )

    # EFEITO CRT
    desenhar_crt()

    pygame.display.flip()
