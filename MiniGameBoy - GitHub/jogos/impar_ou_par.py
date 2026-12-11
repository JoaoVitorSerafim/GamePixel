
import pygame
import random
import math

from sistemas.recordes import registrar_pontuacao


# CORES
FUNDO = (8, 9, 25)
BRANCO = (240, 245, 255)
ROXO = (170, 70, 255)
AZUL = (40, 210, 255)
ROSA = (255, 55, 160)
CINZA = (130, 140, 170)
AMARELO = (255, 220, 80)


# ESTADO DO JOGO
fase = "escolha"

escolha_jogador = ""
escolha_maquina = ""

numero_jogador = 0
numero_maquina = 0
soma = 0
resultado = ""

placar = {
    "vitorias": 0,
    "derrotas": 0,
    "empates": 0
}

pontuacao = 0
sessao_salva = False

inicio_rodada = 0
particulas = []
efeito_resultado_criado = False


def iniciar():
    global fase, escolha_jogador, escolha_maquina
    global numero_jogador, numero_maquina, soma, resultado
    global placar, particulas, efeito_resultado_criado
    global pontuacao, sessao_salva

    fase = "escolha"
    escolha_jogador = ""
    escolha_maquina = ""
    numero_jogador = 0
    numero_maquina = 0
    soma = 0
    resultado = ""

    placar = {
        "vitorias": 0,
        "derrotas": 0,
        "empates": 0
    }

    pontuacao = 0
    sessao_salva = False

    particulas = []
    efeito_resultado_criado = False


def escolher(tipo):
    global fase, escolha_jogador, escolha_maquina

    escolha_jogador = tipo

    if tipo == "ímpar":
        escolha_maquina = "par"
    else:
        escolha_maquina = "ímpar"

    fase = "numero"


def criar_particulas(x, y, cor):
    for _ in range(45):
        angulo = random.uniform(0, math.pi * 2)
        velocidade = random.uniform(1, 5)

        vx = math.cos(angulo) * velocidade
        vy = math.sin(angulo) * velocidade

        vida = random.randint(25, 55)

        particulas.append([x, y, vx, vy, vida, cor])


def desenhar_particulas(tela):
    for particula in particulas[:]:
        x, y, vx, vy, vida, cor = particula

        x += vx
        y += vy
        vx *= 0.98
        vy *= 0.98
        vida -= 1

        particula[0] = x
        particula[1] = y
        particula[2] = vx
        particula[3] = vy
        particula[4] = vida

        if vida <= 0:
            particulas.remove(particula)
        else:
            pygame.draw.circle(
                tela,
                cor,
                (int(x), int(y)),
                max(1, min(4, vida // 10))
            )


def jogar(numero):
    global fase, numero_jogador, numero_maquina
    global soma, resultado, inicio_rodada
    global efeito_resultado_criado, particulas
    global pontuacao

    numero_jogador = numero
    numero_maquina = random.randint(1, 10)

    soma = numero_jogador + numero_maquina

    if soma % 2 == 0:
        resultado = "par"
    else:
        resultado = "ímpar"

    if resultado == escolha_jogador:
        fase = "vitoria"
        placar["vitorias"] += 1
        pontuacao += 10
    else:
        fase = "derrota"
        placar["derrotas"] += 1
        pontuacao = max(0, pontuacao - 10)

    particulas = []
    efeito_resultado_criado = False

    inicio_rodada = pygame.time.get_ticks()


def proxima_rodada():
    global fase, escolha_jogador, escolha_maquina
    global numero_jogador, numero_maquina, soma, resultado
    global particulas, efeito_resultado_criado

    fase = "escolha"
    escolha_jogador = ""
    escolha_maquina = ""
    numero_jogador = 0
    numero_maquina = 0
    soma = 0
    resultado = ""

    particulas = []
    efeito_resultado_criado = False


def tratar_evento(evento):
    global sessao_salva

    if evento.type != pygame.KEYDOWN:
        return

    # SAIR E SALVAR PONTUACAO
    if evento.key == pygame.K_ESCAPE:

        if not sessao_salva:
            if pontuacao > 0:
                registrar_pontuacao("impar_ou_par", pontuacao)

            sessao_salva = True

        return

    if fase == "escolha":
        if evento.key == pygame.K_1:
            escolher("ímpar")
        elif evento.key == pygame.K_2:
            escolher("par")

    elif fase == "numero":
        if evento.key in (
            pygame.K_1, pygame.K_2, pygame.K_3,
            pygame.K_4, pygame.K_5, pygame.K_6,
            pygame.K_7, pygame.K_8, pygame.K_9
        ):
            jogar(int(evento.unicode))

        elif evento.key == pygame.K_0:
            jogar(10)

    elif fase in ("vitoria", "derrota"):
        if evento.key == pygame.K_RETURN:
            proxima_rodada()


def escrever(tela, texto, fonte, cor, x, y):
    superficie = fonte.render(texto, True, cor)
    retangulo = superficie.get_rect(center=(x, y))
    tela.blit(superficie, retangulo)


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    global efeito_resultado_criado

    tempo = pygame.time.get_ticks() / 1000
    largura = tela.get_width()
    centro_x = largura // 2

    # PAINEL PRINCIPAL
    painel = pygame.Rect(centro_x - 390, 110, 780, 520)

    pygame.draw.rect(
        tela, (15, 17, 42), painel,
        border_radius=18
    )

    pygame.draw.rect(
        tela, ROXO, painel,
        width=2, border_radius=18
    )

    escrever(
        tela, "IMPAR OU PAR",
        fonte_titulo, AZUL, centro_x, 155
    )

    # ESCOLHA DA MODALIDADE
    if fase == "escolha":

        escrever(
            tela, "ESCOLHA SUA MODALIDADE",
            fonte_pixel, BRANCO, centro_x, 250
        )

        escrever(
            tela, "[1] IMPAR",
            fonte_pixel, ROSA, centro_x - 170, 350
        )

        escrever(
            tela, "[2] PAR",
            fonte_pixel, AZUL, centro_x + 170, 350
        )

        escrever(
            tela, "ESCOLHA UMA OPCAO",
            fonte_pequena, CINZA, centro_x, 460
        )

    # ESCOLHA DO NUMERO
    elif fase == "numero":

        escrever(
            tela, f"VOCE ESCOLHEU: {escolha_jogador.upper()}",
            fonte_pixel, AMARELO, centro_x, 235
        )

        escrever(
            tela, "ESCOLHA UM NUMERO DE 1 A 10",
            fonte_pixel, BRANCO, centro_x, 300
        )

        numeros = list(range(1, 11))

        for i, numero in enumerate(numeros):
            linha = i // 5
            coluna = i % 5

            x = centro_x - 240 + coluna * 120
            y = 375 + linha * 75

            caixa = pygame.Rect(x - 42, y - 25, 84, 50)

            pygame.draw.rect(
                tela, (25, 30, 65), caixa,
                border_radius=8
            )

            pygame.draw.rect(
                tela, AZUL, caixa,
                width=2, border_radius=8
            )

            escrever(
                tela, str(numero),
                fonte_pixel, BRANCO, x, y
            )

        escrever(
            tela, "PRESSIONE A TECLA DO NUMERO",
            fonte_pequena, CINZA, centro_x, 545
        )

    # RESULTADO
    elif fase in ("vitoria", "derrota"):

        decorrido = pygame.time.get_ticks() - inicio_rodada

        cor_resultado = AZUL if fase == "vitoria" else ROSA

        # ANIMACAO DA CONTAGEM
        if decorrido < 1200:

            numero_animado_jogador = int(tempo * 18) % 10 + 1
            numero_animado_maquina = int(tempo * 23) % 10 + 1

            contagem = 3 - int(decorrido / 400)

            escrever(
                tela, str(contagem),
                fonte_titulo, AMARELO, centro_x, 260
            )

            escrever(
                tela, str(numero_animado_jogador),
                fonte_titulo, AZUL, centro_x - 150, 350
            )

            escrever(
                tela, str(numero_animado_maquina),
                fonte_titulo, ROSA, centro_x + 150, 350
            )

            escrever(
                tela, "SORTEANDO NUMEROS...",
                fonte_pixel, BRANCO, centro_x, 450
            )

        else:

            # PARTICULAS
            if not efeito_resultado_criado:
                criar_particulas(centro_x, 395, cor_resultado)
                efeito_resultado_criado = True

            desenhar_particulas(tela)

            escrever(
                tela, f"SEU NUMERO: {numero_jogador}",
                fonte_pixel, AZUL, centro_x - 160, 260
            )

            escrever(
                tela, f"MAQUINA: {numero_maquina}",
                fonte_pixel, ROSA, centro_x + 160, 260
            )

            # SOMA COM ZOOM E BRILHO
            progresso = min(1, max(0, (decorrido - 1200) / 500))
            escala = 1 + math.sin(progresso * math.pi) * 0.4

            texto_soma = fonte_titulo.render(
                f"{numero_jogador} + {numero_maquina} = {soma}",
                True,
                AMARELO
            )

            largura_texto = max(
                1, int(texto_soma.get_width() * escala)
            )
            altura_texto = max(
                1, int(texto_soma.get_height() * escala)
            )

            texto_soma = pygame.transform.scale(
                texto_soma,
                (largura_texto, altura_texto)
            )

            brilho = fonte_titulo.render(
                f"{numero_jogador} + {numero_maquina} = {soma}",
                True,
                ROXO
            )

            brilho = pygame.transform.scale(
                brilho,
                (largura_texto + 6, altura_texto + 6)
            )

            tela.blit(
                brilho,
                brilho.get_rect(center=(centro_x, 395))
            )

            tela.blit(
                texto_soma,
                texto_soma.get_rect(center=(centro_x, 395))
            )

            escrever(
                tela, f"RESULTADO: {resultado.upper()}",
                fonte_pixel, cor_resultado, centro_x, 445
            )

            mensagem = (
                "VOCE VENCEU!"
                if fase == "vitoria"
                else "A MAQUINA VENCEU!"
            )

            if fase == "vitoria":
                deslocamento = 0
                cor_mensagem = AZUL
            else:
                deslocamento = (
                    int(math.sin(tempo * 45) * 4)
                    if decorrido < 700 else 0
                )
                cor_mensagem = ROSA

            escrever(
                tela, mensagem,
                fonte_pixel, ROXO,
                centro_x + deslocamento + 2, 502
            )

            escrever(
                tela, mensagem,
                fonte_pixel, cor_mensagem,
                centro_x + deslocamento, 500
            )

            escrever(
                tela, "ENTER PARA CONTINUAR",
                fonte_pequena, BRANCO, centro_x, 555
            )

    # PLACAR E PONTUACAO
    escrever(
        tela,
        f"VITORIAS: {placar['vitorias']}    "
        f"DERROTAS: {placar['derrotas']}    "
        f"PONTOS: {pontuacao}",
        fonte_pequena,
        BRANCO,
        centro_x,
        645
    )
