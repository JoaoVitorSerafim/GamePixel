import array
import math
import os
import random
import pygame

from sistemas.recordes import (
    carregar_ranking,
    carregar_recorde,
    registrar_pontuacao,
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

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJETO_DIR = os.path.abspath(os.path.join(_BASE_DIR, ".."))

CAMINHOS_MUSICA_JOGO = [
    os.path.join(_PROJETO_DIR, "musicas", "snake_jogo.ogg"),
    os.path.join(_PROJETO_DIR, "musicas", "snake_jogo.mp3"),
    os.path.join(_PROJETO_DIR, "musicas", "jogo.ogg"),
    os.path.join(_PROJETO_DIR, "musicas", "jogo.mp3"),
]

# ESTADO DO JOGO
cobra = []
posicoes_anteriores = []

direcao = (1, 0)
proxima_direcao = (1, 0)
comida = (0, 0)

pontuacao = 0
recorde = 0
sessao_salva = False

fase = "menu"
ultimo_movimento = 0

particulas = []

# ÁUDIO (SFX + MÚSICA NO JOGO)
_sons = {}
_rng_som = random.Random(9026)
mudo = False
musica_no_jogo = True
_faixa_atual = None


def _sintetizar_som(duracao, freq_ini, freq_fim, ruido=0.0, forca=0.4, onda="seno"):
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
        ataque = min(1.0, i / max(1, min(140, n // 4)))
        decair = min(1.0, (n - i) / max(1, n * 0.7))
        amostra = int(max(-32767, min(32767, v * ataque * decair * forca * 32000)))
        amostras.extend([amostra] * canais)
    return pygame.mixer.Sound(buffer=amostras.tobytes())


def _criar_sons():
    if _sons or not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    receita = {
        "comer": (0.12, 540, 1080, 0.0, 0.42, "seno"),
        "virar": (0.03, 300, 360, 0.0, 0.14, "quadrada"),
        "game_over": (0.42, 240, 58, 0.25, 0.48, "serra"),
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

    if fase == "jogando":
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

    pygame.mixer.music.unpause()
    if not pygame.mixer.music.get_busy():
        pygame.mixer.music.play(-1)


def _salvar_pontuacao_se_necessario():
    global recorde, sessao_salva

    if sessao_salva:
        return

    ranking = carregar_ranking("snake") or []
    pontos_validos = [
        item.get("pontos", 0)
        for item in ranking
        if isinstance(item, dict) and isinstance(item.get("pontos"), (int, float))
    ]
    pontos_validos.sort(reverse=True)

    entra_no_top10 = pontuacao > 0 and (
        len(pontos_validos) < 10
        or pontuacao > pontos_validos[-1]
    )

    if entra_no_top10:
        registrar_pontuacao("snake", pontuacao)

    sessao_salva = True
    recorde = carregar_recorde("snake")


def abrir_menu():
    global fase, cobra, posicoes_anteriores
    global direcao, proxima_direcao, pontuacao
    global particulas, recorde, sessao_salva

    _criar_sons()
    fase = "menu"

    cobra = [
        (10, 8),
        (9, 8),
        (8, 8),
    ]

    posicoes_anteriores = cobra.copy()

    direcao = (1, 0)
    proxima_direcao = (1, 0)

    pontuacao = 0
    sessao_salva = False
    particulas = []

    recorde = carregar_recorde("snake")
    _atualizar_musica()


def gerar_comida():
    ocupadas = set(cobra)
    livres = [
        (col, lin)
        for lin in range(LINHAS)
        for col in range(COLUNAS)
        if (col, lin) not in ocupadas
    ]

    if not livres:
        return None

    return random.choice(livres)


def criar_particulas(x, y):
    for _ in range(18):
        angulo = random.uniform(0, math.pi * 2)
        velocidade = random.uniform(1, 4)

        vx = math.cos(angulo) * velocidade
        vy = math.sin(angulo) * velocidade

        particulas.append([
            x, y, vx, vy,
            random.randint(20, 40),
        ])


def iniciar():
    global cobra, posicoes_anteriores
    global direcao, proxima_direcao
    global comida, pontuacao, fase
    global ultimo_movimento, particulas, recorde, sessao_salva

    _criar_sons()
    cobra = [
        (10, 8),
        (9, 8),
        (8, 8),
    ]

    posicoes_anteriores = cobra.copy()

    direcao = (1, 0)
    proxima_direcao = (1, 0)

    pontuacao = 0
    sessao_salva = False
    fase = "jogando"

    particulas = []

    comida = gerar_comida()
    recorde = carregar_recorde("snake")

    ultimo_movimento = pygame.time.get_ticks()
    _atualizar_musica()


def finalizar():
    global fase

    if fase != "jogando":
        return

    _salvar_pontuacao_se_necessario()
    fase = "fim"
    _tocar_som("game_over", 0.48)


def mover_cobra():
    global cobra, direcao, comida, pontuacao
    global posicoes_anteriores

    posicoes_anteriores = cobra.copy()
    direcao = proxima_direcao

    cabeca_x, cabeca_y = cobra[0]

    nova_cabeca = (
        cabeca_x + direcao[0],
        cabeca_y + direcao[1],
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

    comeu = comida is not None and nova_cabeca == comida

    # COLISAO COM O PROPRIO CORPO
    corpo_verificado = cobra if comeu else cobra[:-1]

    if nova_cabeca in corpo_verificado:
        finalizar()
        return

    cobra.insert(0, nova_cabeca)

    if comeu:
        pontuacao += 10
        _tocar_som("comer", 0.42)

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
        if comida is None:
            finalizar()

    else:
        cobra.pop()


def tratar_evento(evento):
    global proxima_direcao, mudo, musica_no_jogo

    if evento.type == pygame.QUIT:
        if fase == "jogando":
            _salvar_pontuacao_se_necessario()
        return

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

    if evento.key == pygame.K_ESCAPE and fase == "jogando":
        _salvar_pontuacao_se_necessario()
        return

    # TELA INICIAL
    if fase == "menu":
        if evento.key == pygame.K_RETURN:
            iniciar()

    # DURANTE O JOGO
    elif fase == "jogando":
        if evento.key in (pygame.K_UP, pygame.K_w):
            if direcao != (0, 1):
                proxima_direcao = (0, -1)
                _tocar_som("virar", 0.14)

        elif evento.key in (pygame.K_DOWN, pygame.K_s):
            if direcao != (0, -1):
                proxima_direcao = (0, 1)
                _tocar_som("virar", 0.14)

        elif evento.key in (pygame.K_LEFT, pygame.K_a):
            if direcao != (1, 0):
                proxima_direcao = (-1, 0)
                _tocar_som("virar", 0.14)

        elif evento.key in (pygame.K_RIGHT, pygame.K_d):
            if direcao != (-1, 0):
                proxima_direcao = (1, 0)
                _tocar_som("virar", 0.14)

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
                max(1, vida // 10),
            )


def desenhar_cobra(tela, tempo):
    progresso = min(
        1,
        max(0, (pygame.time.get_ticks() - ultimo_movimento) / VELOCIDADE),
    )

    for i, parte in enumerate(cobra):
        x_atual, y_atual = parte

        if i < len(posicoes_anteriores):
            x_anterior, y_anterior = posicoes_anteriores[i]
        else:
            x_anterior, y_anterior = parte

        x = x_anterior + (x_atual - x_anterior) * progresso
        y = y_anterior + (y_atual - y_anterior) * progresso

        pos_x = X_TABULEIRO + x * TAMANHO_CELULA
        pos_y = Y_TABULEIRO + y * TAMANHO_CELULA

        margem = 2

        retangulo = pygame.Rect(
            int(pos_x + margem),
            int(pos_y + margem),
            TAMANHO_CELULA - margem * 2,
            TAMANHO_CELULA - margem * 2,
        )

        cor = AZUL if i == 0 else VERDE

        pygame.draw.rect(
            tela,
            cor,
            retangulo,
            border_radius=6,
        )

        if i == 0:
            if direcao == (1, 0):
                olhos = [
                    (int(pos_x + 17), int(pos_y + 7)),
                    (int(pos_x + 17), int(pos_y + 17)),
                ]

            elif direcao == (-1, 0):
                olhos = [
                    (int(pos_x + 7), int(pos_y + 7)),
                    (int(pos_x + 7), int(pos_y + 17)),
                ]

            elif direcao == (0, -1):
                olhos = [
                    (int(pos_x + 7), int(pos_y + 7)),
                    (int(pos_x + 17), int(pos_y + 7)),
                ]

            else:
                olhos = [
                    (int(pos_x + 7), int(pos_y + 17)),
                    (int(pos_x + 17), int(pos_y + 17)),
                ]

            for olho in olhos:
                pygame.draw.circle(
                    tela,
                    BRANCO,
                    olho,
                    3,
                )


def desenhar_comida(tela, tempo):
    if comida is None:
        return

    pos_x = X_TABULEIRO + comida[0] * TAMANHO_CELULA
    pos_y = Y_TABULEIRO + comida[1] * TAMANHO_CELULA

    centro_x = pos_x + TAMANHO_CELULA // 2
    centro_y = pos_y + TAMANHO_CELULA // 2

    pulsacao = math.sin(tempo * 5) * 3

    raio = max(2, int(8 + pulsacao))

    pygame.draw.circle(
        tela,
        (90, 35, 75),
        (centro_x, centro_y),
        raio + 5,
    )

    pygame.draw.circle(
        tela,
        ROSA,
        (centro_x, centro_y),
        raio,
    )

    pygame.draw.circle(
        tela,
        BRANCO,
        (centro_x - 3, centro_y - 3),
        2,
    )


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    global ultimo_movimento

    if not _sons:
        _criar_sons()
    _atualizar_musica()

    tempo = pygame.time.get_ticks() / 1000

    if fase == "jogando":
        agora = pygame.time.get_ticks()

        if agora - ultimo_movimento >= VELOCIDADE:
            mover_cobra()
            ultimo_movimento = agora

    escrever_titulo = fonte_titulo.render(
        "SNAKE",
        True,
        VERDE,
    )

    tela.blit(
        escrever_titulo,
        escrever_titulo.get_rect(center=(500, 145)),
    )

    texto_placar = fonte_pequena.render(
        f"PONTOS: {pontuacao}     RECORDE: {recorde}",
        True,
        BRANCO,
    )

    tela.blit(
        texto_placar,
        texto_placar.get_rect(center=(500, 175)),
    )

    tabuleiro = pygame.Rect(
        X_TABULEIRO,
        Y_TABULEIRO,
        LARGURA_TABULEIRO,
        ALTURA_TABULEIRO,
    )

    pygame.draw.rect(
        tela,
        (12, 16, 35),
        tabuleiro,
        border_radius=8,
    )

    pygame.draw.rect(
        tela,
        ROXO,
        tabuleiro,
        width=2,
        border_radius=8,
    )

    for coluna in range(COLUNAS):
        x = X_TABULEIRO + coluna * TAMANHO_CELULA

        pygame.draw.line(
            tela,
            (25, 30, 55),
            (x, Y_TABULEIRO),
            (x, Y_TABULEIRO + ALTURA_TABULEIRO),
        )

    for linha in range(LINHAS):
        y = Y_TABULEIRO + linha * TAMANHO_CELULA

        pygame.draw.line(
            tela,
            (25, 30, 55),
            (X_TABULEIRO, y),
            (X_TABULEIRO + LARGURA_TABULEIRO, y),
        )

    if fase == "jogando":
        desenhar_comida(tela, tempo)
        desenhar_cobra(tela, tempo)

    desenhar_particulas(tela)

    if fase == "menu":
        escrever(
            tela,
            "PRONTO PARA JOGAR?",
            fonte_pixel,
            AZUL,
            500,
            330,
        )

        escrever(
            tela,
            "PRESSIONE ENTER",
            fonte_pixel,
            AMARELO,
            500,
            400,
        )

        escrever(
            tela,
            "SETAS OU WASD PARA CONTROLAR",
            fonte_pequena,
            CINZA,
            500,
            465,
        )

    elif fase == "jogando":
        escrever(
            tela,
            "USE AS SETAS OU WASD PARA SE MOVIMENTAR",
            fonte_pequena,
            CINZA,
            500,
            625,
        )

    elif fase == "fim":
        sobreposicao = pygame.Surface(
            (LARGURA_TABULEIRO, ALTURA_TABULEIRO),
            pygame.SRCALPHA,
        )

        sobreposicao.fill((5, 5, 20, 210))

        tela.blit(
            sobreposicao,
            (X_TABULEIRO, Y_TABULEIRO),
        )

        escrever(
            tela,
            "GAME OVER",
            fonte_titulo,
            ROSA,
            500,
            330,
        )

        escrever(
            tela,
            f"PONTUACAO: {pontuacao}",
            fonte_pixel,
            BRANCO,
            500,
            390,
        )

        escrever(
            tela,
            "ENTER PARA JOGAR NOVAMENTE",
            fonte_pequena,
            AMARELO,
            500,
            450,
        )


def escrever(tela, texto, fonte, cor, x, y):
    superficie = fonte.render(texto, True, cor)
    retangulo = superficie.get_rect(center=(x, y))
    tela.blit(superficie, retangulo)