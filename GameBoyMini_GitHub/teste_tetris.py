
import pygame
from jogos import tetris

pygame.init()

tela = pygame.display.set_mode((1000, 700))
pygame.display.set_caption("Teste - Tetris")

fonte_titulo = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 30
)

fonte_pixel = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 18
)

fonte_pequena = pygame.font.Font(
    "assets/fontes/PressStart2P-Regular.ttf", 10
)

relogio = pygame.time.Clock()

tetris.iniciar()

rodando = True

while rodando:

    relogio.tick(60)

    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:
            rodando = False

        tetris.tratar_evento(evento)

    tetris.desenhar(
        tela,
        fonte_titulo,
        fonte_pixel,
        fonte_pequena
    )

    pygame.display.flip()

pygame.quit()
