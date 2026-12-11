import math
import random
import time
import pygame

# CONFIGURAÇÕES GERAIS
FOV = math.pi / 3
VELOCIDADE = 3.2
ROTACAO = 2.6
COOLDOWN_TIRO = 0.22
ALCANCE_TIRO = 8.5
DURACAO_AVISO = 2.5
TEX = 32        # tamanho das texturas
NIVEIS = 10     # níveis de sombra

MAPAS = {
    1: ["###############", "#.....#.......#", "#.....#.......#", "#..#.....##...#",
        "#.....#.......#", "#.....##......#", "####.....##...#", "#.............#",
        "#.............#", "###############"],
    2: ["####################", "#......#...........#", "#......#.....##....#",
        "#.............#....#", "###.####.###..#....#", "#......#......#....#",
        "#..##..#..##.......#", "#..##.....##..####.#", "#..............#...#",
        "#.####.####.....#..#", "#......#...........#", "#......#....##.....#",
        "#...........##.....#", "####################"],
    3: ["####################", "#........#.........#", "#.####...#..#####..#",
        "#.#......#......#..#", "#.#.####...####.#..#", "#.#....#......#....#",
        "#.####.#.#########.#", "#......#...........#", "###.######.#.####..#",
        "#...#......#....#..#", "#.###.#########.#..#", "#.....#........#...#",
        "#.#####.######.###.#", "#..................#", "####################"],
}

# VELOCIDADE EM UNIDADES POR SEGUNDO
CONFIG = {
    1: {"velocidade": 1.2, "dano": 15,
        "monstros": [(10.5, 5.5), (8.5, 8.5), (12.5, 3.5)]},
    2: {"velocidade": 1.65, "dano": 20,
        "monstros": [(5.5, 3.5), (8.5, 8.5), (15.5, 2.5), (17.5, 10.5),
                     (3.5, 11.5), (12.5, 6.5)]},
    3: {"velocidade": 2.1, "dano": 25,
        "monstros": [(5.5, 1.5), (8.5, 3.5), (15.5, 1.5), (17.5, 3.5), (3.5, 7.5),
                     (12.5, 7.5), (13.5, 7.5), (14.5, 9.5), (14.5, 12.5), (17.5, 13.5)]},
}

# DESENHOS EM PIXEL ART (cada letra é um pixel)
MONSTRO = [
    "..C........C..", "..CC......CC..", "...CRRRRRRC...", "..RRRRRRRRRR..",
    "..RYYRRRRYYR..", "..RDYYRRYYDR..", "..RRRRRRRRRR..", "...RKWKWKWR...",
    "...RKKKKKKR...", "....RWKWKR....", ".DDRRRRRRRRDD.", "DDRRRDDDDRRRDD",
    "DD.RRRRRRRR.DD", "CC.RRDDDDRR.CC", "...RRRRRRRR...", "...DDD..DDD...",
]
PERNAS = [["...DD....DD...", "..CCC....CCC.."], ["....DD..DD....", "...CCC..CCC..."]]
ARMA = [
    ".......KK.......", "......KGGK......", "......KLGK......", "......KLGK......",
    ".....KKLGKK.....", ".....KLGGDK.....", "....KKLGGDKK....", "....KGGGGGDK....",
    "..SSKDDDDDDKSS..", ".SSSSKGGGDKSSSS.", ".SSsSKGGGDKSsSS.", "SSSsSSKDDKSSsSSS",
]
CORACAO = [".RR.RR.", "RWRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."]
PALETA = {"C": (230, 220, 190), "Y": (255, 230, 40), "K": (15, 10, 15),
          "W": (245, 245, 245), "G": (105, 110, 130), "L": (180, 190, 210),
          "D": (60, 62, 78), "S": (214, 160, 118), "s": (160, 108, 76),
          "R": (225, 40, 55)}
CORES_MONSTRO = {1: ((190, 45, 45), (115, 20, 30)),
                 2: ((70, 160, 70), (35, 90, 45)),
                 3: ((150, 60, 190), (85, 30, 115))}

# ESTADO DO JOGO
fase = 1
mapa = MAPAS[1]
x, y, angulo = 2.5, 2.5, 0.0
vida = 100.0
kills = 0
monstros = []
ultimo_dano_monstro = []
game_over = False
venceu = False
tempo_inicio = tempo_fim = tempo_dano = tempo_tiro = fim_aviso = 0.0
ultimo_frame = None
_graficos = {}


def normalizar_angulo(ang):
    return (ang + math.pi) % (2 * math.pi) - math.pi


def carregar_fase(numero):
    global fase, mapa, x, y, angulo, monstros, ultimo_dano_monstro
    global game_over, venceu, fim_aviso

    fase = numero
    mapa = MAPAS[fase]
    x, y, angulo = 2.5, 1.5 if fase == 3 else 2.5, 0.0
    monstros = [[mx, my] for mx, my in CONFIG[fase]["monstros"]]
    ultimo_dano_monstro = [0.0 for _ in monstros]
    game_over = venceu = False
    fim_aviso = time.time() + DURACAO_AVISO


def iniciar():
    global vida, kills, tempo_inicio, tempo_fim, tempo_dano, tempo_tiro, ultimo_frame

    vida, kills = 100.0, 0
    tempo_inicio = ultimo_frame = time.time()
    tempo_fim = tempo_dano = tempo_tiro = 0.0
    carregar_fase(1)


def parede(px, py):
    if px < 0 or py < 0 or int(py) >= len(mapa) or int(px) >= len(mapa[int(py)]):
        return True
    return mapa[int(py)][int(px)] == "#"


def caminho_livre(px, py, raio=0.20):
    return not any(parede(px + a, py + b) for a in (-raio, raio) for b in (-raio, raio))


def lancar_raio(ang):
    """Algoritmo DDA: devolve (distância, posição na textura, lado atingido)."""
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
        if parede(cx, cy):
            ponto = y + dy * dist if lado == 0 else x + dx * dist
            return dist, ponto % 1, lado


def caminho_bloqueado(ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    passos = max(1, int(math.hypot(dx, dy) / 0.04))
    return any(parede(ax + dx * i / passos, ay + dy * i / passos)
               for i in range(1, passos))


def disparar():
    global kills, tempo_tiro, venceu, tempo_fim

    agora = time.time()
    if game_over or venceu or agora - tempo_tiro < COOLDOWN_TIRO:
        return
    tempo_tiro = agora

    # Acerta apenas o monstro visível mais próximo dentro do cone de mira
    alvo, menor = None, ALCANCE_TIRO
    for i, (mx, my) in enumerate(monstros):
        distancia = math.hypot(mx - x, my - y)
        diferenca = abs(normalizar_angulo(math.atan2(my - y, mx - x) - angulo))
        if distancia < menor and diferenca < 0.11 and not caminho_bloqueado(x, y, mx, my):
            alvo, menor = i, distancia

    if alvo is not None:
        monstros.pop(alvo)
        ultimo_dano_monstro.pop(alvo)
        kills += 1
        if not monstros:
            if fase < len(MAPAS):
                carregar_fase(fase + 1)
            else:
                venceu, tempo_fim = True, agora


def tratar_evento(evento):
    if evento.type != pygame.KEYDOWN:
        return
    if evento.key in (pygame.K_SPACE, pygame.K_m):
        disparar()
    elif evento.key == pygame.K_r:
        iniciar()


def atualizar(dt):
    global x, y, angulo, vida, game_over, tempo_dano, tempo_fim

    agora = time.time()
    if game_over or venceu or agora < fim_aviso:  # pausa durante o aviso
        return

    t = pygame.key.get_pressed()
    giro = (t[pygame.K_d] or t[pygame.K_RIGHT]) - (t[pygame.K_a] or t[pygame.K_LEFT])
    angulo = normalizar_angulo(angulo + giro * ROTACAO * dt)
    frente = (t[pygame.K_w] or t[pygame.K_UP]) - (t[pygame.K_s] or t[pygame.K_DOWN])
    dx = math.cos(angulo) * frente * VELOCIDADE * dt
    dy = math.sin(angulo) * frente * VELOCIDADE * dt
    if caminho_livre(x + dx, y):
        x += dx
    if caminho_livre(x, y + dy):
        y += dy

    velocidade, dano = CONFIG[fase]["velocidade"], CONFIG[fase]["dano"]
    for i, m in enumerate(monstros):
        dxm, dym = x - m[0], y - m[1]
        distancia = math.hypot(dxm, dym)
        if distancia > 0.45 and not caminho_bloqueado(m[0], m[1], x, y):
            novo_x = m[0] + dxm / distancia * velocidade * dt
            novo_y = m[1] + dym / distancia * velocidade * dt
            if caminho_livre(novo_x, m[1], raio=0.22):
                m[0] = novo_x
            if caminho_livre(m[0], novo_y, raio=0.22):
                m[1] = novo_y
        if distancia < 0.60 and agora - ultimo_dano_monstro[i] >= 0.75:
            vida -= dano
            tempo_dano = ultimo_dano_monstro[i] = agora

    if vida <= 0:
        vida, game_over, tempo_fim = 0.0, True, agora


# ---------------- GRÁFICOS ----------------
def _pixel_art(linhas, paleta):
    img = pygame.Surface((len(linhas[0]), len(linhas)), pygame.SRCALPHA)
    for j, linha in enumerate(linhas):
        for i, letra in enumerate(linha):
            if letra in paleta:
                img.set_at((i, j), paleta[letra])
    return img


def _textura(numero):
    """Tijolos (fase 1), metal (fase 2) e pedra infernal (fase 3)."""
    sorte = random.Random(numero)
    img = pygame.Surface((TEX, TEX))
    for j in range(TEX):
        for i in range(TEX):
            ruido = sorte.randint(-18, 18)
            if numero == 1:
                junta = j % 8 == 0 or (i + (j // 8 % 2) * 8) % 16 == 0
                cor = (80, 70, 70) if junta else (165, 70, 50)
            elif numero == 2:
                borda = i % 16 in (0, 15) or j % 16 in (0, 15)
                rebite = i % 16 in (3, 12) and j % 16 in (3, 12)
                cor = (200, 210, 220) if rebite else (55, 65, 80) if borda else (105, 125, 145)
                ruido //= 2
            else:
                veio = (i + int(4 * math.sin(j / 3))) % 13 == 0
                cor = (235, 90, 30) if veio else (80, 40, 60)
            img.set_at((i, j), [max(0, min(255, c + ruido)) for c in cor])
    return img


def _sombras(img):
    niveis = []
    for n in range(NIVEIS):
        copia = img.copy()
        v = 255 - n * 22
        copia.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
        niveis.append(copia)
    return niveis


def _fundo(numero, largura, altura):
    """Céu (gira com o jogador) e chão em blocos de pixels."""
    sorte = random.Random(numero * 7)
    meio, p = altura // 2, 6
    ceu_base = {1: (30, 40, 90), 2: (15, 55, 60), 3: (80, 20, 30)}[numero]
    chao_base = {1: (85, 70, 60), 2: (60, 70, 75), 3: (90, 45, 35)}[numero]
    ceu = pygame.Surface((largura, meio))
    chao = pygame.Surface((largura, altura - meio))
    for j in range(0, meio, p):
        for i in range(0, largura, p):
            claro = 0.5 + 0.8 * j / meio + sorte.uniform(-0.07, 0.07)
            cor = [min(255, int(c * claro)) for c in ceu_base]
            if sorte.random() < 0.006:
                cor = (240, 240, 255)
            ceu.fill(cor, (i, j, p, p))
    for j in range(0, altura - meio, p):
        for i in range(0, largura, p):
            claro = 0.25 + 1.1 * j / (altura - meio) + sorte.uniform(-0.12, 0.12)
            chao.fill([max(0, min(255, int(c * claro))) for c in chao_base], (i, j, p, p))
    return ceu, chao


def _preparar(largura, altura):
    """Cria as imagens uma vez por fase e tamanho de tela."""
    chave = (fase, largura, altura)
    if _graficos.get("chave") != chave:
        cor, escura = CORES_MONSTRO[fase]
        paleta = dict(PALETA, R=cor, D=escura)
        _graficos.update(
            chave=chave,
            parede=_sombras(_textura(fase)),
            fundo=_fundo(fase, largura, altura),
            monstro=[_pixel_art(MONSTRO + p, paleta) for p in PERNAS],
            arma=pygame.transform.scale(_pixel_art(ARMA, PALETA), (176, 132)),
            coracao=pygame.transform.scale(_pixel_art(CORACAO, PALETA), (28, 24)),
        )
    return _graficos


def escrever_central(tela, texto, fonte, cor, cx, cy):
    sombra = fonte.render(texto, False, (0, 0, 0))
    tela.blit(sombra, sombra.get_rect(center=(cx + 2, cy + 2)))
    imagem = fonte.render(texto, False, cor)
    tela.blit(imagem, imagem.get_rect(center=(cx, cy)))


def _cenario(tela, g, largura, altura):
    centro_y = altura // 2
    ceu, chao = g["fundo"]
    giro = int(angulo / FOV * largura) % largura
    tela.blit(ceu, (-giro, 0))
    tela.blit(ceu, (largura - giro, 0))
    tela.blit(chao, (0, centro_y))

    z_buffer = []
    for coluna in range(0, largura, 3):
        ang = angulo - FOV / 2 + FOV * (coluna / largura)
        dist, u, lado = lancar_raio(ang)
        dist = max(0.05, dist * math.cos(ang - angulo))
        z_buffer.append(dist)
        h = int(altura / dist)
        corte = max(0, int((h - altura) / 2 * TEX / h))  # parede maior que a tela
        linhas = TEX - 2 * corte
        destino = max(1, linhas * h // TEX)
        sombra = min(NIVEIS - 1, int(dist * 0.8) + lado)
        faixa = g["parede"][sombra].subsurface((int(u * TEX), corte, 1, linhas))
        tela.blit(pygame.transform.scale(faixa, (3, destino)),
                  (coluna, centro_y - destino // 2))
    return z_buffer


def _monstros(tela, g, z_buffer, largura, altura, agora):
    ordem = sorted(monstros, key=lambda m: -math.hypot(m[0] - x, m[1] - y))
    for n, (mx, my) in enumerate(ordem):
        dist = max(0.3, math.hypot(mx - x, my - y))
        diferenca = normalizar_angulo(math.atan2(my - y, mx - x) - angulo)
        if abs(diferenca) > FOV / 2 + 0.3:
            continue
        base = int(altura / dist)
        w, h = max(2, base * 3 // 5), max(2, base * 17 // 20)
        esq = int(largura / 2 + diferenca / FOV * largura) - w // 2
        topo = altura // 2 + base // 2 - h
        sprite = pygame.transform.scale(g["monstro"][int(agora * 4 + n) % 2], (w, h))
        for i in range(0, w, 3):  # só as colunas que não estão atrás de parede
            coluna = (esq + i) // 3
            if 0 <= coluna < len(z_buffer) and dist < z_buffer[coluna]:
                tela.blit(sprite, (esq + i, topo), (i, 0, 3, h))


def _arma_e_vida(tela, g, fonte, largura, altura, agora):
    centro_x, base = largura // 2, altura - 34
    andando = pygame.key.get_pressed()[pygame.K_w]
    balanco = int(math.sin(agora * 10) * 6) if andando else 0
    recuo = 14 if agora - tempo_tiro < 0.12 else 0
    if recuo:
        for raio, cor in ((36, (255, 110, 20)), (24, (255, 210, 30)), (12, (255, 255, 220))):
            for dx, dy in ((raio, raio // 2), (raio // 2, raio)):
                tela.fill(cor, (centro_x - dx, base - 128 - dy, dx * 2, dy * 2))
    tela.blit(g["arma"], (centro_x - 88 + balanco, base - 132 + recuo))

    # BARRA DE VIDA AO LADO DA ARMA
    painel = pygame.Rect(centro_x + 105, base - 66, 232, 58)
    cor = (70, 230, 90) if vida > 60 else (255, 200, 40) if vida > 30 else (255, 55, 65)
    pygame.draw.rect(tela, (12, 12, 28), painel)
    pygame.draw.rect(tela, cor, painel, 3)
    tela.blit(g["coracao"], (painel.x + 10, painel.y + 8))
    escrever_central(tela, f"VIDA {int(vida)}", fonte, (255, 255, 255),
                     painel.centerx + 14, painel.y + 19)
    piscar = vida <= 30 and int(agora * 5) % 2
    for n in range(10):
        cheio = vida > n * 10 and not piscar
        tela.fill(cor if cheio else (55, 55, 70), (painel.x + 10 + n * 21, painel.y + 38, 18, 12))


def desenhar(tela, fonte_titulo, fonte_pixel, fonte_pequena):
    global ultimo_frame

    largura, altura = tela.get_size()
    centro_x, centro_y = largura // 2, altura // 2
    agora = time.time()
    dt = min(0.05, max(0.0, agora - (ultimo_frame or agora)))
    ultimo_frame = agora
    atualizar(dt)

    if venceu:
        tela.fill((5, 5, 15))
        minutos, segundos = divmod(int((tempo_fim or agora) - tempo_inicio), 60)
        escrever_central(tela, "PARABENS!", fonte_titulo, (0, 255, 100), centro_x, centro_y - 70)
        escrever_central(tela, "VOCE ZEROU O JOGO", fonte_pixel, (255, 255, 255), centro_x, centro_y)
        escrever_central(tela, f"TOTAL DE KILLS: {kills}", fonte_pequena, (255, 220, 80), centro_x, centro_y + 55)
        escrever_central(tela, f"TEMPO: {minutos:02d}:{segundos:02d}", fonte_pequena, (40, 220, 255), centro_x, centro_y + 85)
        escrever_central(tela, "R: REINICIAR | ESC: VOLTAR", fonte_pequena, (255, 255, 255), centro_x, altura - 45)
        return

    if game_over:
        tela.fill((10, 0, 10))
        escrever_central(tela, "GAME OVER", fonte_titulo, (255, 30, 50), centro_x, centro_y - 30)
        escrever_central(tela, "R: TENTAR NOVAMENTE", fonte_pequena, (255, 255, 255), centro_x, centro_y + 40)
        return

    g = _preparar(largura, altura)
    z_buffer = _cenario(tela, g, largura, altura)
    _monstros(tela, g, z_buffer, largura, altura, agora)

    # MIRA
    for rect in ((-12, -1, 8, 3), (5, -1, 8, 3), (-1, -12, 3, 8), (-1, 5, 3, 8)):
        tela.fill((255, 255, 255), (centro_x + rect[0], centro_y + rect[1], rect[2], rect[3]))

    # MINIMAPA
    escala = min(10, max(6, largura // 90))
    for j, linha in enumerate(mapa):
        for i, celula in enumerate(linha):
            cor = (130, 130, 155) if celula == "#" else (20, 25, 35)
            tela.fill(cor, (12 + i * escala, 45 + j * escala, escala - 1, escala - 1))
    for mx, my in monstros:
        tela.fill((255, 40, 40), (10 + int(mx * escala), 43 + int(my * escala), 5, 5))
    tela.fill((40, 220, 255), (9 + int(x * escala), 42 + int(y * escala), 7, 7))

    # EFEITO DE DANO
    if agora - tempo_dano < 0.25:
        camada = pygame.Surface((largura, altura), pygame.SRCALPHA)
        camada.fill((255, 0, 0, 90))
        tela.blit(camada, (0, 0))

    # HUD E RODAPÉ
    tela.fill((8, 9, 25), (0, 0, largura, 35))
    tela.fill((8, 9, 25), (0, altura - 34, largura, 34))
    _arma_e_vida(tela, g, fonte_pequena, largura, altura, agora)
    for texto, px in ((f"DOOM | FASE {fase}", 120), (f"KILLS: {kills}", centro_x),
                      (f"MONSTROS: {len(monstros)}", largura - 125)):
        escrever_central(tela, texto, fonte_pequena, (40, 220, 255), px, 18)
    escrever_central(tela, "WASD: MOVER | ESPACO: ATIRAR | R: REINICIAR | ESC: MENU",
                     fonte_pequena, (180, 190, 210), centro_x, altura - 17)

    # AVISO DE FASE
    if agora < fim_aviso:
        painel = pygame.Rect(centro_x - 300, centro_y - 90, 600, 180)
        pygame.draw.rect(tela, (12, 8, 25), painel)
        pygame.draw.rect(tela, (255, 55, 65), painel, 5)
        topo = f"FASE {fase - 1} CONCLUIDA!" if fase > 1 else "PREPARE-SE!"
        escrever_central(tela, topo, fonte_pixel, (90, 255, 130), centro_x, centro_y - 50)
        escrever_central(tela, f"FASE {fase}", fonte_titulo, (255, 220, 80), centro_x, centro_y + 5)
        escrever_central(tela, f"ELIMINE {len(monstros)} MONSTROS", fonte_pequena,
                         (255, 255, 255), centro_x, centro_y + 55)


if __name__ == "__main__":
    pygame.init()
    tela_teste = pygame.display.set_mode((1000, 700))
    pygame.display.set_caption("DOOM Raycaster")
    relogio = pygame.time.Clock()
    fontes = [pygame.font.SysFont("arial", t, bold=True) for t in (54, 32, 18)]

    iniciar()
    rodando = True
    while rodando:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                rodando = False
            else:
                tratar_evento(ev)
        desenhar(tela_teste, *fontes)
        pygame.display.flip()
        relogio.tick(60)
    pygame.quit()