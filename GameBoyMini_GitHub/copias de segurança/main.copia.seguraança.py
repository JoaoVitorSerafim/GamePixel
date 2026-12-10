
import pygame
import sys
import math
from jogos import jokenpo, impar_ou_par, snake, tetris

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

# FONTE PIXELADA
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
    {"nome": "JOKENPO", "cor": (190, 45, 90),
     "icone": "jokenpo", "descricao": "PEDRA, PAPEL OU TESOURA"},

    {"nome": "IMPAR OU PAR", "cor": (220, 130, 35),
     "icone": "impar", "descricao": "DESAFIE O COMPUTADOR"},

    {"nome": "SNAKE", "cor": (40, 150, 95),
     "icone": "snake", "descricao": "COMA E BATA SEU RECORDE"},

    {"nome": "TETRIS", "cor": (110, 65, 200),
     "icone": "tetris", "descricao": "ENCAIXE OS BLOCOS"},

    {"nome": "SPACE INVADERS", "cor": (35, 110, 190),
     "icone": "space", "descricao": "DEFENDA A GALAXIA"}
]

selecionado = 0
posicao_atual = 0.0
animacao = 0

# CONTROLE DE TELAS
tela_atual = "menu"
jogo_em_execucao = None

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
            tela, (35, 40, 75),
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
        pygame.draw.rect(tela, cor, (x-3*s, y-3*s, 6*s, 6*s))

        for px, py in [(-s, -s), (s, s)]:
            pygame.draw.rect(
                tela, FUNDO,
                (x+px, y+py, s, s)
            )

    elif tipo == "snake":
        blocos = [(-3, -2), (-1, -2), (-1, 0), (1, 0), (1, 2)]

        for px, py in blocos:
            pygame.draw.rect(
                tela, cor,
                (x+px*s, y+py*s, 2*s, 2*s)
            )

    elif tipo == "tetris":
        blocos = [(-2, -1), (0, -1), (-2, 1), (-2, 3)]

        for px, py in blocos:
            pygame.draw.rect(
                tela, cor,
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

    
    if tipo == "jokenpo":

        indice = int(tempo * 1.5) % 3
        pulso = math.sin(tempo * 4) * 2
        cy = int(y + pulso)

        # SOMBRA
        pygame.draw.ellipse(
            tela, (20, 25, 50),
            (x - 25, cy + 25, 50, 9)
        )

        # PEDRA
        if indice == 0:

            pygame.draw.polygon(
                tela, (75, 85, 110),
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
                tela, (145, 155, 185),
                [
                    (x - 10, cy - 23),
                    (x + 12, cy - 20),
                    (x + 2, cy - 5),
                    (x - 18, cy - 5)
                ]
            )

            pygame.draw.polygon(
                tela, (100, 110, 140),
                [
                    (x - 18, cy - 5),
                    (x + 2, cy - 5),
                    (x + 20, cy + 15),
                    (x - 5, cy + 20),
                    (x - 23, cy + 10)
                ]
            )

            pygame.draw.line(
                tela, AZUL,
                (x - 10, cy - 23),
                (x + 12, cy - 20), 2
            )

        # PAPEL
        elif indice == 1:

            pygame.draw.rect(
                tela, (100, 110, 145),
                (x - 17, cy - 22, 36, 46)
            )

            pygame.draw.rect(
                tela, (245, 245, 255),
                (x - 21, cy - 26, 36, 46)
            )

            pygame.draw.polygon(
                tela, (170, 185, 220),
                [
                    (x + 5, cy - 26),
                    (x + 15, cy - 16),
                    (x + 5, cy - 16)
                ]
            )

            pygame.draw.line(
                tela, AZUL,
                (x - 14, cy - 12),
                (x + 5, cy - 12), 2
            )

            pygame.draw.line(
                tela, (150, 165, 200),
                (x - 14, cy),
                (x + 8, cy), 2
            )

            pygame.draw.line(
                tela, (150, 165, 200),
                (x - 14, cy + 8),
                (x + 5, cy + 8), 2
            )

        # TESOURA
        elif indice == 2:

            # Lâminas
            pygame.draw.polygon(
                tela, (190, 210, 235),
                [
                    (x - 3, cy + 2),
                    (x - 22, cy - 22),
                    (x - 17, cy - 25),
                    (x + 2, cy - 2)
                ]
            )

            pygame.draw.polygon(
                tela, (190, 210, 235),
                [
                    (x + 3, cy + 2),
                    (x + 22, cy - 22),
                    (x + 17, cy - 25),
                    (x - 2, cy - 2)
                ]
            )

            # Cabos
            pygame.draw.circle(
                tela, ROSA, (x - 12, cy + 13), 10
            )

            pygame.draw.circle(
                tela, ROSA, (x + 12, cy + 13), 10
            )

            pygame.draw.circle(
                tela, FUNDO, (x - 12, cy + 13), 5
            )

            pygame.draw.circle(
                tela, FUNDO, (x + 12, cy + 13), 5
            )

            # Parafuso central
            pygame.draw.circle(
                tela, AMARELO, (x, cy), 4
            )

    elif tipo == "impar":

        # PALETA DE CORES
        PELE = (222, 169, 125)
        PELE_CLARA = (245, 200, 155)
        SOMBRA = (145, 91, 65)
        CONTORNO = (75, 48, 42)

        # ANIMACAO
        etapa = int(tempo * 1.5)
        dedos_esquerda = etapa % 6
        dedos_direita = (etapa + 3) % 6

        movimento = int(math.sin(tempo * 4) * 2)

        # DESENHO DA MAO EM PIXEL ART
        def desenhar_mao(pos_x, pos_y, quantidade, espelhada):

            # Coordenadas locais de uma mao
            pixels = [
                (2, 5, 5, 5), (7, 4, 5, 6),
                (12, 5, 5, 5), (17, 7, 5, 3),
                (2, 10, 20, 7),
                (7, 17, 10, 5),
                (9, 22, 6, 5)
            ]

            # Braço
            pygame.draw.rect(
                tela, CONTORNO,
                (pos_x - 2, pos_y + 24, 24, 13)
            )
            pygame.draw.rect(
                tela, PELE,
                (pos_x, pos_y + 26, 20, 9)
            )

            # Palma
            pygame.draw.rect(
                tela, CONTORNO,
                (pos_x, pos_y + 8, 24, 20)
            )
            pygame.draw.rect(
                tela, PELE,
                (pos_x + 2, pos_y + 10, 20, 16)
            )

            # Dedos levantados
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

            # Polegar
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

        # MAO DIREITA ESPELHADA
        desenhar_mao(
            x + 19,
            y - 22 - movimento,
            dedos_direita,
            True
        )

    elif tipo == "snake":

        # AREA DA PREVIA
        tamanho_bloco = 10

        # MOVIMENTO DA COBRA
        passo = int(tempo * 3) % 5

        corpo = [
            (x - 20, y),
            (x - 10, y),
            (x, y),
            (x, y - 10),
            (x + 10, y - 10)
        ]

        # ANIMACAO DO CORPO
        for i, (bx, by) in enumerate(corpo):

            deslocamento = passo * 2

            pygame.draw.rect(
                tela,
                AZUL if i == len(corpo) - 1 else (40, 180, 120),
                (bx - deslocamento, by, tamanho_bloco, tamanho_bloco)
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

        # POSICAO DA PECA CAINDO
        queda = int(tempo * 12) % 35

        # BLOCOS JA ENCAIXADOS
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

        # PECA CAINDO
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

        # MOVIMENTO DOS INVASORES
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

        # NAVE DO JOGADOR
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
            (int(x+movimento), y-25),
            5
        )

# EFEITO CRT
def desenhar_crt():
    largura_tela, altura_tela = tela.get_size()

    for y in range(0, altura_tela, 4):
        pygame.draw.line(
            tela, (15, 17, 35),
            (0, y), (largura_tela, y), 1
        )


# LOOP PRINCIPAL
while True:
    
    relogio.tick(60)
    animacao += 0.05

    # EVENTOS DO TECLADO E DA JANELA
    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if evento.type == pygame.KEYDOWN:

            # TELA CHEIA
            if evento.key == pygame.K_f:
                fullscreen = not fullscreen

                if fullscreen:
                    tela = pygame.display.set_mode(
                        (0, 0), pygame.FULLSCREEN
                    )
                else:
                    tela = pygame.display.set_mode(
                        (LARGURA, ALTURA)
                    )

            # CONTROLES DO MENU
            elif tela_atual == "menu":

                if evento.key == pygame.K_RIGHT:
                    if selecionado < len(jogos) - 1:
                        selecionado += 1

                elif evento.key == pygame.K_LEFT:
                    if selecionado > 0:
                        selecionado -= 1

                elif evento.key == pygame.K_RETURN:
                    tela_atual = "jogo"
                    jogo_em_execucao = jogos[selecionado]["nome"]

                    if jogo_em_execucao == "JOKENPO":
                        jokenpo.iniciar()

                    elif jogo_em_execucao == "IMPAR OU PAR":
                        impar_ou_par.iniciar()

                    elif jogo_em_execucao == "SNAKE":
                        snake.abrir_menu()

                    elif jogo_em_execucao == "TETRIS":
                        tetris.iniciar()

                elif evento.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            # CONTROLES DURANTE O JOGO
            elif tela_atual == "jogo":

                if evento.key == pygame.K_ESCAPE:
                    tela_atual = "menu"
                    jogo_em_execucao = None

                if jogo_em_execucao == "JOKENPO":
                    jokenpo.tratar_evento(evento)

                elif jogo_em_execucao == "IMPAR OU PAR":
                    impar_ou_par.tratar_evento(evento)

                elif jogo_em_execucao == "SNAKE":
                    snake.tratar_evento(evento)

                elif jogo_em_execucao == "TETRIS":
                    tetris.tratar_evento(evento)    

                if evento.key == pygame.K_ESCAPE:
                    tela_atual = "menu"
                    jogo_em_execucao = None

    # MOVIMENTO DO CARROSSEL
    if tela_atual == "menu":
        posicao_atual += (selecionado - posicao_atual) * 0.12

    # DESENHO DA TELA
    desenhar_fundo()

    largura_tela, altura_tela = tela.get_size()
    centro_x = largura_tela // 2

    if tela_atual == "menu":

        # TITULO
        escrever("PIXEL STATION", fonte_titulo, ROXO, centro_x, 65)
        escrever("INSERT COIN TO PLAY", fonte_pequena, AZUL, centro_x, 115)

        # LINHA DECORATIVA
        pygame.draw.line(
            tela, ROXO,
            (centro_x - 320, 150),
            (centro_x + 320, 150), 2
        )

        # CARROSSEL
        for i, jogo in enumerate(jogos):

            distancia = i - posicao_atual

            x = centro_x + distancia * 260
            escala = max(0.55, 1 - abs(distancia) * 0.22)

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
                brilho = int(100 + 50 * math.sin(animacao))
                cor_brilho = (brilho, 50, 255)

                pygame.draw.rect(
                    tela, cor_brilho,
                    card.inflate(12, 12),
                    border_radius=5
                )

            # CARD
            pygame.draw.rect(tela, (18, 20, 45), card)
            pygame.draw.rect(tela, jogo["cor"], card, 3)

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
            centro_x, 540
        )

        escrever(
            jogo_atual["descricao"],
            fonte_pequena,
            CINZA,
            centro_x, 580
        )

        # CONTROLES
        escrever(
            "< LEFT / RIGHT >",
            fonte_pequena,
            AZUL,
            centro_x - 150, 650
        )

        escrever(
            "ENTER: PLAY",
            fonte_pequena,
            ROSA,
            centro_x + 100, 650
        )

        escrever(
            "F: FULLSCREEN",
            fonte_pequena,
            AMARELO,
            centro_x + 330, 650
        )


    else:

        if jogo_em_execucao == "JOKENPO":

            jokenpo.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "IMPAR OU PAR":
            impar_ou_par.desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena)

        elif jogo_em_execucao == "SNAKE":
            snake.desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena)

        elif jogo_em_execucao == "TETRIS":
            tetris.desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena)

        else:

            escrever(
                "PIXEL STATION",
                fonte_titulo,
                ROXO,
                centro_x, 150
            )

            escrever(
                jogo_em_execucao,
                fonte_pixel,
                AMARELO,
                centro_x, 300
            )

            escrever(
                "JOGO EM PREPARACAO",
                fonte_pequena,
                BRANCO,
                centro_x, 370
            )

            escrever(
                "ESC: VOLTAR AO MENU",
                fonte_pequena,
                AZUL,
                centro_x, 600
            )

    # EFEITO DE TELA ANTIGA
    desenhar_crt()

    pygame.display.flip()
