
import pygame
import random
import math

from sistemas.recordes import (
    carregar_ranking,
    carregar_recorde,
    registrar_pontuacao
)

# CORES
FUNDO = (8, 9, 25)
BRANCO = (240, 245, 255)
ROXO = (170, 70, 255)
AZUL = (40, 210, 255)
ROSA = (255, 55, 160)
VERDE = (70, 255, 150)
AMARELO = (255, 220, 80)
CINZA = (130, 140, 170)

# CONFIGURACOES
TAMANHO_CELULA = 25
COLUNAS = 20
LINHAS = 16

LARGURA_TABULEIRO = COLUNAS * TAMANHO_CELULA
ALTURA_TABULEIRO = LINHAS * TAMANHO_CELULA

X_TABULEIRO = 250
Y_TABULEIRO = 195

VELOCIDADE = 120  # Milissegundos entre movimentos

# ESTADO DO JOGO
cobra = []
posicoes_anteriores = []

direcao = (1, 0)
proxima_direcao = (1, 0)
comida = (0, 0)

pontuacao = 0
recorde = 0

fase = "menu"
ultimo_movimento = 0

particulas = []

def abrir_menu():
    global fase, cobra, posicoes_anteriores
    global direcao, proxima_direcao, pontuacao
    global particulas, recorde

    fase = "menu"

    cobra = [
        (10, 8),
        (9, 8),
        (8, 8)
    ]

    posicoes_anteriores = cobra.copy()

    direcao = (1, 0)
    proxima_direcao = (1, 0)

    pontuacao = 0
    particulas = []

    recorde = carregar_recorde("snake")

def gerar_comida():
    while True:
        posicao = (
            random.randint(0, COLUNAS - 1),
            random.randint(0, LINHAS - 1)
        )

        if posicao not in cobra:
            return posicao


def criar_particulas(x, y):
    for _ in range(18):
        angulo = random.uniform(0, math.pi * 2)
        velocidade = random.uniform(1, 4)

        vx = math.cos(angulo) * velocidade
        vy = math.sin(angulo) * velocidade

        particulas.append([
            x, y, vx, vy,
            random.randint(20, 40)
        ])


def iniciar():
    global cobra, posicoes_anteriores
    global direcao, proxima_direcao
    global comida, pontuacao, fase
    global ultimo_movimento, particulas

    cobra = [
        (10, 8),
        (9, 8),
        (8, 8)
    ]

    posicoes_anteriores = cobra.copy()

    direcao = (1, 0)
    proxima_direcao = (1, 0)

    pontuacao = 0
    fase = "jogando"

    particulas = []

    comida = gerar_comida()

    ultimo_movimento = pygame.time.get_ticks()


def finalizar():
    global fase, recorde

    if fase != "jogando":
        return

    ranking = carregar_ranking("snake")

    # Verifica se a pontuação pode entrar no Top 10.
    if pontuacao > 0 and (
        len(ranking) < 10
        or pontuacao > ranking[-1]["pontos"]
    ):
        registrar_pontuacao("snake", pontuacao)

    recorde = carregar_recorde("snake")

    fase = "fim"



def mover_cobra():
    global cobra, direcao, comida, pontuacao
    global posicoes_anteriores

    # Guarda as posições antes do movimento
    posicoes_anteriores = cobra.copy()

    # Atualiza a direção
    direcao = proxima_direcao

    cabeca_x, cabeca_y = cobra[0]

    nova_cabeca = (
        cabeca_x + direcao[0],
        cabeca_y + direcao[1]
    )

    # COLISAO COM AS PAREDES
    if (
        nova_cabeca[0] < 0
        or nova_cabeca[0] >= COLUNAS
        or nova_cabeca[1] < 0
        or nova_cabeca[1] >= LINHAS
    ):
        finalizar()
        return

    comeu = nova_cabeca == comida

    # COLISAO COM O PROPRIO CORPO
    corpo_verificado = cobra if comeu else cobra[:-1]

    if nova_cabeca in corpo_verificado:
        finalizar()
        return

    # MOVIMENTA A COBRA
    cobra.insert(0, nova_cabeca)

    if comeu:
        pontuacao += 10

        centro_x = (
            X_TABULEIRO
            + comida[0] * TAMANHO_CELULA
            + TAMANHO_CELULA // 2
        )

        centro_y = (
            Y_TABULEIRO
            + comida[1] * TAMANHO_CELULA
            + TAMANHO_CELULA // 2
        )

        criar_particulas(centro_x, centro_y)

        comida = gerar_comida()

    else:
        cobra.pop()



def tratar_evento(evento):
    global proxima_direcao

    if evento.type != pygame.KEYDOWN:
        return

    # TELA INICIAL
    if fase == "menu":
        if evento.key == pygame.K_RETURN:
            iniciar()

    # DURANTE O JOGO
    elif fase == "jogando":

        if evento.key == pygame.K_UP:
            if direcao != (0, 1):
                proxima_direcao = (0, -1)

        elif evento.key == pygame.K_DOWN:
            if direcao != (0, -1):
                proxima_direcao = (0, 1)

        elif evento.key == pygame.K_LEFT:
            if direcao != (1, 0):
                proxima_direcao = (-1, 0)

        elif evento.key == pygame.K_RIGHT:
            if direcao != (-1, 0):
                proxima_direcao = (1, 0)

        elif evento.key == pygame.K_w:
            if direcao != (0, 1):
                proxima_direcao = (0, -1)

        elif evento.key == pygame.K_s:
            if direcao != (0, -1):
                proxima_direcao = (0, 1)

        elif evento.key == pygame.K_a:
            if direcao != (1, 0):
                proxima_direcao = (-1, 0)

        elif evento.key == pygame.K_d:
            if direcao != (-1, 0):
                proxima_direcao = (1, 0)

    # REINICIAR
    elif fase == "fim":
        if evento.key == pygame.K_RETURN:
            iniciar()



def desenhar_particulas(tela):
    for particula in particulas[:]:
        x, y, vx, vy, vida = particula

        x += vx
        y += vy
        vida -= 1

        particula[0] = x
        particula[1] = y
        particula[4] = vida

        if vida <= 0:
            particulas.remove(particula)
        else:
            pygame.draw.circle(
                tela,
                VERDE,
                (int(x), int(y)),
                max(1, vida // 10)
            )



def desenhar_cobra(tela, tempo):
    progresso = min(
        1,
        max(0, (pygame.time.get_ticks() - ultimo_movimento) / VELOCIDADE)
    )

    for i, parte in enumerate(cobra):

        x_atual, y_atual = parte

        if i < len(posicoes_anteriores):
            x_anterior, y_anterior = posicoes_anteriores[i]
        else:
            x_anterior, y_anterior = parte

        # INTERPOLACAO DO MOVIMENTO
        x = x_anterior + (x_atual - x_anterior) * progresso
        y = y_anterior + (y_atual - y_anterior) * progresso

        pos_x = X_TABULEIRO + x * TAMANHO_CELULA
        pos_y = Y_TABULEIRO + y * TAMANHO_CELULA

        margem = 2

        retangulo = pygame.Rect(
            int(pos_x + margem),
            int(pos_y + margem),
            TAMANHO_CELULA - margem * 2,
            TAMANHO_CELULA - margem * 2
        )

        if i == 0:
            cor = AZUL
        else:
            cor = VERDE

        pygame.draw.rect(
            tela,
            cor,
            retangulo,
            border_radius=6
        )

        # OLHOS DA COBRA
        if i == 0:

            if direcao == (1, 0):
                olhos = [
                    (int(pos_x + 17), int(pos_y + 7)),
                    (int(pos_x + 17), int(pos_y + 17))
                ]

            elif direcao == (-1, 0):
                olhos = [
                    (int(pos_x + 7), int(pos_y + 7)),
                    (int(pos_x + 7), int(pos_y + 17))
                ]

            elif direcao == (0, -1):
                olhos = [
                    (int(pos_x + 7), int(pos_y + 7)),
                    (int(pos_x + 17), int(pos_y + 7))
                ]

            else:
                olhos = [
                    (int(pos_x + 7), int(pos_y + 17)),
                    (int(pos_x + 17), int(pos_y + 17))
                ]

            for olho in olhos:
                pygame.draw.circle(
                    tela,
                    BRANCO,
                    olho,
                    3
                )



def desenhar_comida(tela, tempo):
    pos_x = X_TABULEIRO + comida[0] * TAMANHO_CELULA
    pos_y = Y_TABULEIRO + comida[1] * TAMANHO_CELULA

    centro_x = pos_x + TAMANHO_CELULA // 2
    centro_y = pos_y + TAMANHO_CELULA // 2

    pulsacao = math.sin(tempo * 5) * 3

    raio = int(8 + pulsacao)

    pygame.draw.circle(
        tela,
        (90, 35, 75),
        (centro_x, centro_y),
        raio + 5
    )

    pygame.draw.circle(
        tela,
        ROSA,
        (centro_x, centro_y),
        raio
    )

    pygame.draw.circle(
        tela,
        BRANCO,
        (centro_x - 3, centro_y - 3),
        2
    )


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    global ultimo_movimento

    tempo = pygame.time.get_ticks() / 1000

    # ATUALIZAR MOVIMENTO
    if fase == "jogando":
        agora = pygame.time.get_ticks()

        if agora - ultimo_movimento >= VELOCIDADE:
            mover_cobra()
            ultimo_movimento = agora

    # TITULO
    escrever_titulo = fonte_titulo.render(
        "SNAKE",
        True,
        VERDE
    )

    tela.blit(
        escrever_titulo,
        escrever_titulo.get_rect(center=(500, 145))
    )

    # PLACAR
    texto_placar = fonte_pequena.render(
        f"PONTOS: {pontuacao}     RECORDE: {recorde}",
        True,
        BRANCO
    )

    tela.blit(
        texto_placar,
        texto_placar.get_rect(center=(500, 175))
    )

    # TABULEIRO
    tabuleiro = pygame.Rect(
        X_TABULEIRO,
        Y_TABULEIRO,
        LARGURA_TABULEIRO,
        ALTURA_TABULEIRO
    )

    pygame.draw.rect(
        tela,
        (12, 16, 35),
        tabuleiro,
        border_radius=8
    )

    pygame.draw.rect(
        tela,
        ROXO,
        tabuleiro,
        width=2,
        border_radius=8
    )

    # GRADE
    for coluna in range(COLUNAS):
        x = X_TABULEIRO + coluna * TAMANHO_CELULA

        pygame.draw.line(
            tela,
            (25, 30, 55),
            (x, Y_TABULEIRO),
            (x, Y_TABULEIRO + ALTURA_TABULEIRO)
        )

    for linha in range(LINHAS):
        y = Y_TABULEIRO + linha * TAMANHO_CELULA

        pygame.draw.line(
            tela,
            (25, 30, 55),
            (X_TABULEIRO, y),
            (X_TABULEIRO + LARGURA_TABULEIRO, y)
        )

    # COBRA E COMIDA
    if fase == "jogando":
        desenhar_comida(tela, tempo)
        desenhar_cobra(tela, tempo)

    # PARTICULAS
    desenhar_particulas(tela)

    
    # TELA INICIAL
    if fase == "menu":

        escrever(
            tela,
            "PRONTO PARA JOGAR?",
            fonte_pixel,
            AZUL,
            500,
            330
        )

        escrever(
            tela,
            "PRESSIONE ENTER",
            fonte_pixel,
            AMARELO,
            500,
            400
        )

        escrever(
            tela,
            "SETAS OU WASD PARA CONTROLAR",
            fonte_pequena,
            CINZA,
            500,
            465
        )

    # INSTRUCOES DURANTE O JOGO
    elif fase == "jogando":

        escrever(
            tela,
            "USE AS SETAS OU WASD PARA SE MOVIMENTAR",
            fonte_pequena,
            CINZA,
            500,
            625
        )

    # FIM DE JOGO
    elif fase == "fim":

        sobreposicao = pygame.Surface(
            (LARGURA_TABULEIRO, ALTURA_TABULEIRO),
            pygame.SRCALPHA
        )

        sobreposicao.fill((5, 5, 20, 210))

        tela.blit(
            sobreposicao,
            (X_TABULEIRO, Y_TABULEIRO)
        )

        escrever(
            tela,
            "GAME OVER",
            fonte_titulo,
            ROSA,
            500,
            330
        )

        escrever(
            tela,
            f"PONTUACAO: {pontuacao}",
            fonte_pixel,
            BRANCO,
            500,
            390
        )

        escrever(
            tela,
            "ENTER PARA JOGAR NOVAMENTE",
            fonte_pequena,
            AMARELO,
            500,
            450
        )



def escrever(tela, texto, fonte, cor, x, y):
    superficie = fonte.render(texto, True, cor)
    retangulo = superficie.get_rect(center=(x, y))
    tela.blit(superficie, retangulo)
