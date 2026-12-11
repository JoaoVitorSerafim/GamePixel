import math
import random
import pygame
from sistemas.recordes import registrar_pontuacao

# OPCOES
opcoes = ["pedra", "papel", "tesoura"]

jogador = None
computador = None
resultado = "ESCOLHA SUA JOGADA!"

placar = {
    "vitorias": 0,
    "derrotas": 0,
    "empates": 0,
}
pontuacao = 0
sessao_salva = False

# CORES
FUNDO_CARD = (18, 20, 45)
BRANCO = (240, 245, 255)
ROXO = (170, 70, 255)
AZUL = (40, 210, 255)
ROSA = (255, 55, 160)
AMARELO = (255, 220, 80)
CINZA = (130, 140, 170)

fase = "pronto"
inicio_rodada = 0
particulas = []
efeito_criado = False

DURACAO_ANIMACAO = 2500


def _salvar_sessao():
    global sessao_salva
    if not sessao_salva:
        if pontuacao > 0:
            try:
                registrar_pontuacao("jokenpo", int(pontuacao))
            except (OSError, ValueError, TypeError):
                pass
        sessao_salva = True


def iniciar():
    global jogador, computador, resultado
    global placar, fase, particulas, efeito_criado
    global pontuacao, sessao_salva

    jogador = None
    computador = None
    resultado = "ESCOLHA SUA JOGADA!"

    placar = {
        "vitorias": 0,
        "derrotas": 0,
        "empates": 0,
    }

    fase = "pronto"
    particulas = []
    efeito_criado = False

    pontuacao = 0
    sessao_salva = False


def jogar(escolha):
    global jogador, computador, resultado
    global fase, inicio_rodada, efeito_criado, particulas
    global pontuacao

    if escolha not in opcoes or fase == "animando":
        return

    jogador = escolha
    computador = random.choice(opcoes)

    if jogador == computador:
        resultado = "EMPATE!"
        placar["empates"] += 1
        pontuacao += 5

    elif (
        (jogador == "pedra" and computador == "tesoura")
        or (jogador == "papel" and computador == "pedra")
        or (jogador == "tesoura" and computador == "papel")
    ):
        resultado = "VOCE VENCEU!"
        placar["vitorias"] += 1
        pontuacao += 10

    else:
        resultado = "COMPUTADOR VENCEU!"
        placar["derrotas"] += 1
        pontuacao = max(0, pontuacao - 10)

    fase = "animando"
    inicio_rodada = pygame.time.get_ticks()
    efeito_criado = False
    particulas = []


def tratar_evento(evento):
    if evento.type == pygame.QUIT:
        _salvar_sessao()
        return

    if evento.type != pygame.KEYDOWN:
        return

    # SAIR E SALVAR PONTUACAO
    if evento.key == pygame.K_ESCAPE:
        _salvar_sessao()
        return

    if evento.key in (pygame.K_1, pygame.K_KP1):
        jogar("pedra")

    elif evento.key in (pygame.K_2, pygame.K_KP2):
        jogar("papel")

    elif evento.key in (pygame.K_3, pygame.K_KP3):
        jogar("tesoura")


def escrever(tela, texto, fonte, cor, centro, y):
    imagem = fonte.render(texto, True, cor)
    retangulo = imagem.get_rect(center=(centro, y))
    tela.blit(imagem, retangulo)


def criar_particulas(centro_x, centro_y):
    global particulas

    if resultado == "VOCE VENCEU!":
        cores = [AZUL, ROXO, BRANCO]
    elif resultado == "COMPUTADOR VENCEU!":
        cores = [ROSA, ROXO, BRANCO]
    else:
        cores = [AMARELO, BRANCO, AZUL]

    for _ in range(55):
        angulo = random.uniform(0, math.pi * 2)
        velocidade = random.uniform(1.5, 6)

        particulas.append([
            float(centro_x),
            float(centro_y),
            math.cos(angulo) * velocidade,
            math.sin(angulo) * velocidade,
            random.randint(25, 55),
            random.choice(cores),
            random.randint(3, 7),
        ])


def desenhar_particulas(tela):
    global particulas

    novas = []

    for p in particulas:
        x, y, vx, vy, vida, cor, tamanho = p

        x += vx
        y += vy
        vy += 0.08
        vida -= 1

        if vida > 0:
            pygame.draw.rect(
                tela,
                cor,
                (int(x), int(y), tamanho, tamanho),
            )

            novas.append([
                x, y, vx, vy, vida, cor, tamanho,
            ])

    particulas = novas


def desenhar_mao(tela, escolha, x, y, escala, cor):
    s = escala
    espessura = max(1, int(round(2 * s)))

    def ponto(px, py):
        return (int(round(x + px * s)), int(round(y + py * s)))

    def ret(c, px, py, largura, altura):
        pygame.draw.rect(
            tela,
            c,
            (
                int(round(x + px * s)),
                int(round(y + py * s)),
                max(1, int(round(largura * s))),
                max(1, int(round(altura * s))),
            ),
        )

    # SOMBRA DOS OBJETOS
    pygame.draw.ellipse(
        tela,
        (5, 7, 20),
        (
            int(round(x - 30 * s)),
            int(round(y + 25 * s)),
            max(1, int(round(60 * s))),
            max(1, int(round(12 * s))),
        ),
    )

    # PEDRA
    if escolha == "pedra":
        pontos = [
            (-23, 8), (-21, -8), (-10, -20),
            (5, -23), (20, -12), (25, 5),
            (16, 19), (-10, 21), (-23, 8),
        ]

        pygame.draw.polygon(
            tela,
            (75, 85, 105),
            [ponto(px, py) for px, py in pontos],
        )

        pygame.draw.polygon(
            tela,
            (145, 155, 175),
            [ponto(px, py) for px, py in [
                (-21, -8), (-10, -20), (5, -23),
                (12, -10), (-5, -4),
            ]],
        )

        pygame.draw.polygon(
            tela,
            (105, 115, 140),
            [ponto(px, py) for px, py in [
                (-5, -4), (12, -10), (25, 5),
                (16, 19), (-10, 21),
            ]],
        )

        ret((190, 200, 215), -10, -12, 7, 4)
        ret((65, 75, 95), 5, 7, 8, 4)

        pygame.draw.polygon(
            tela,
            (35, 42, 60),
            [ponto(px, py) for px, py in pontos],
            espessura,
        )

    # PAPEL
    elif escolha == "papel":
        papel = [
            (-17, -25), (9, -25), (20, -14),
            (20, 25), (-17, 25),
        ]

        pygame.draw.polygon(
            tela,
            (110, 125, 155),
            [ponto(px, py) for px, py in papel],
        )

        papel_interno = [
            (-14, -22), (8, -22), (17, -13),
            (17, 22), (-14, 22),
        ]

        pygame.draw.polygon(
            tela,
            (245, 245, 235),
            [ponto(px, py) for px, py in papel_interno],
        )

        # DOBRA DO CANTO
        pygame.draw.polygon(
            tela,
            (190, 205, 220),
            [ponto(px, py) for px, py in [
                (8, -22), (8, -13), (17, -13),
            ]],
        )

        # LINHAS DO PAPEL
        ret((110, 175, 205), -8, -5, 17, 2)
        ret((110, 175, 205), -8, 2, 17, 2)
        ret((110, 175, 205), -8, 9, 12, 2)

        pygame.draw.polygon(
            tela,
            (70, 90, 120),
            [ponto(px, py) for px, py in papel],
            espessura,
        )

    # TESOURA
    elif escolha == "tesoura":
        # CABO ESQUERDO
        pygame.draw.circle(
            tela,
            (45, 55, 85),
            ponto(-13, 14),
            max(1, int(round(12 * s))),
        )
        pygame.draw.circle(
            tela,
            (220, 55, 95),
            ponto(-13, 14),
            max(1, int(round(8 * s))),
        )
        pygame.draw.circle(
            tela,
            (25, 30, 50),
            ponto(-13, 14),
            max(1, int(round(4 * s))),
        )

        # CABO DIREITO
        pygame.draw.circle(
            tela,
            (45, 55, 85),
            ponto(13, 14),
            max(1, int(round(12 * s))),
        )
        pygame.draw.circle(
            tela,
            (220, 55, 95),
            ponto(13, 14),
            max(1, int(round(8 * s))),
        )
        pygame.draw.circle(
            tela,
            (25, 30, 50),
            ponto(13, 14),
            max(1, int(round(4 * s))),
        )

        # LAMINA ESQUERDA
        pygame.draw.polygon(
            tela,
            (165, 185, 210),
            [ponto(px, py) for px, py in [
                (-8, 5), (-25, -25), (-3, -5), (4, 5),
            ]],
        )

        # LAMINA DIREITA
        pygame.draw.polygon(
            tela,
            (215, 225, 240),
            [ponto(px, py) for px, py in [
                (8, 5), (25, -25), (3, -5), (-4, 5),
            ]],
        )

        # CONTORNOS DAS LAMINAS
        pygame.draw.line(
            tela,
            (75, 90, 120),
            ponto(-25, -25),
            ponto(-3, -5),
            espessura,
        )

        pygame.draw.line(
            tela,
            (75, 90, 120),
            ponto(25, -25),
            ponto(3, -5),
            espessura,
        )

        # PARAFUSO CENTRAL
        pygame.draw.circle(
            tela,
            (70, 80, 110),
            ponto(0, 5),
            max(1, int(round(5 * s))),
        )
        pygame.draw.circle(
            tela,
            (240, 220, 140),
            ponto(0, 5),
            max(1, int(round(2 * s))),
        )


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    global fase, efeito_criado

    largura, _ = tela.get_size()
    centro = largura // 2

    tempo = pygame.time.get_ticks() / 1000

    # FUNDO
    painel = pygame.Rect(
        centro - 420, 75, 840, 570
    )

    pygame.draw.rect(
        tela,
        FUNDO_CARD,
        painel,
        border_radius=12,
    )

    pygame.draw.rect(
        tela,
        ROXO,
        painel,
        2,
        border_radius=12,
    )

    # TITULO
    escrever(
        tela,
        "JOKENPO",
        fonte_titulo,
        ROXO,
        centro,
        115,
    )

    escrever(
        tela,
        "ARCADE BATTLE",
        fonte_pequena,
        AZUL,
        centro,
        165,
    )

    # OPCOES
    nomes = ["PEDRA", "PAPEL", "TESOURA"]
    cores = [AZUL, ROSA, ROXO]

    for i, nome in enumerate(nomes):
        x = centro - 250 + i * 250

        pulso = math.sin(tempo * 4 + i) * 3
        y = 225 + int(pulso)

        card = pygame.Rect(x - 95, y - 32, 190, 65)

        pygame.draw.rect(
            tela,
            (10, 13, 32),
            card,
            border_radius=7,
        )

        pygame.draw.rect(
            tela,
            cores[i],
            card,
            2,
            border_radius=7,
        )

        escrever(
            tela,
            f"{i + 1} - {nome}",
            fonte_pequena,
            BRANCO,
            x,
            y,
        )

    # ANIMACAO DA RODADA
    if fase == "animando":
        decorrido = pygame.time.get_ticks() - inicio_rodada

        if decorrido >= DURACAO_ANIMACAO:
            fase = "resultado"

        else:
            if decorrido < 1400:
                numero = 3 - int(decorrido / 450)

                escrever(
                    tela,
                    str(numero),
                    fonte_titulo,
                    AMARELO,
                    centro,
                    370,
                )

            elif decorrido < 1750:
                escrever(
                    tela,
                    "PO!",
                    fonte_titulo,
                    ROSA,
                    centro,
                    370,
                )

            else:
                progresso = min(
                    1,
                    (decorrido - 1750) / 350,
                )

                deslocamento = int(100 * (1 - progresso))

                # MAOS SE APROXIMANDO
                desenhar_mao(
                    tela,
                    jogador,
                    centro - 145 + deslocamento,
                    390,
                    2,
                    AZUL,
                )

                desenhar_mao(
                    tela,
                    computador,
                    centro + 145 - deslocamento,
                    390,
                    2,
                    ROSA,
                )

                escrever(
                    tela,
                    "VOCE",
                    fonte_pequena,
                    AZUL,
                    centro - 145,
                    455,
                )

                escrever(
                    tela,
                    "CPU",
                    fonte_pequena,
                    ROSA,
                    centro + 145,
                    455,
                )

    # RESULTADO
    if fase == "resultado":
        if not efeito_criado:
            criar_particulas(centro, 385)
            efeito_criado = True

        desenhar_mao(
            tela,
            jogador,
            centro - 145,
            390,
            2,
            AZUL,
        )

        desenhar_mao(
            tela,
            computador,
            centro + 145,
            390,
            2,
            ROSA,
        )

        escrever(
            tela,
            "VOCE",
            fonte_pequena,
            AZUL,
            centro - 145,
            455,
        )

        escrever(
            tela,
            "CPU",
            fonte_pequena,
            ROSA,
            centro + 145,
            455,
        )

        if resultado == "VOCE VENCEU!":
            cor_resultado = AZUL
        elif resultado == "COMPUTADOR VENCEU!":
            cor_resultado = ROSA
        else:
            cor_resultado = AMARELO

        pulsacao = 1 + math.sin(tempo * 7) * 0.08

        pygame.draw.rect(
            tela,
            cor_resultado,
            (
                centro - int(190 * pulsacao),
                485,
                int(380 * pulsacao),
                55,
            ),
            2,
            border_radius=6,
        )

        escrever(
            tela,
            resultado,
            fonte_pixel,
            cor_resultado,
            centro,
            512,
        )

    elif fase == "pronto":
        escrever(
            tela,
            "ESCOLHA SUA JOGADA!",
            fonte_pixel,
            BRANCO,
            centro,
            380,
        )

    desenhar_particulas(tela)

    # PLACAR
    escrever(
        tela,
        f"VITORIAS: {placar['vitorias']}",
        fonte_pequena,
        AZUL,
        centro - 230,
        575,
    )

    escrever(
        tela,
        f"DERROTAS: {placar['derrotas']}",
        fonte_pequena,
        ROSA,
        centro,
        575,
    )

    escrever(
        tela,
        f"EMPATES: {placar['empates']}",
        fonte_pequena,
        AMARELO,
        centro + 230,
        575,
    )

    escrever(
        tela,
        f"PONTOS: {pontuacao}",
        fonte_pequena,
        AMARELO,
        centro,
        595,
    )

    escrever(
        tela,
        "1: PEDRA   2: PAPEL   3: TESOURA",
        fonte_pequena,
        BRANCO,
        centro,
        615,
    )

    escrever(
        tela,
        "ESC: VOLTAR AO MENU",
        fonte_pequena,
        CINZA,
        centro,
        675,
    )