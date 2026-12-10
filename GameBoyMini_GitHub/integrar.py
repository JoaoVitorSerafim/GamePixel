"""Integra o Space Invaders ao main_atualizado.py. Rode uma vez na pasta MiniGameBoy."""
import shutil
import sys

with open("main_atualizado.py", encoding="utf-8") as arquivo:
    codigo = arquivo.read()

if "space_invaders." in codigo:
    sys.exit("O main_atualizado.py já está integrado. Nada foi alterado.")


def trocar(antigo, novo):
    global codigo
    if codigo.count(antigo) != 1:
        sys.exit(f"Trecho não encontrado: {antigo.strip()}\nNada foi alterado.")
    codigo = codigo.replace(antigo, novo)


# 1. Import
trocar("from jogos import jokenpo, impar_ou_par, snake, tetris",
       "from jogos import jokenpo, impar_ou_par, snake, tetris, space_invaders")

# 2. Fechar a janela no meio da partida também salva
trocar('\n        if evento.type == pygame.QUIT:\n', '''
        if evento.type == pygame.QUIT:

            if tela_atual == "jogo":
                modulos = {
                    "JOKENPO": jokenpo,
                    "IMPAR OU PAR": impar_ou_par,
                    "SNAKE": snake,
                    "TETRIS": tetris,
                    "SPACE INVADERS": space_invaders
                }
                modulos[jogo_em_execucao].tratar_evento(
                    pygame.event.Event(
                        pygame.KEYDOWN,
                        key=pygame.K_ESCAPE, unicode="", mod=0
                    )
                )

''')

# 3. Permite digitar a letra F no nome do jogador
trocar("if evento.key == pygame.K_f:",
       'if evento.key == pygame.K_f and tela_atual != "jogador":')

# 4. Iniciar
trocar('\n                    if jogo_em_execucao == "JOKENPO":', '''
                    if jogo_em_execucao == "SPACE INVADERS":
                        space_invaders.iniciar()

                    elif jogo_em_execucao == "JOKENPO":''')

# 5. Eventos
trocar('\n                if jogo_em_execucao == "JOKENPO":', '''
                if jogo_em_execucao == "SPACE INVADERS":
                    space_invaders.tratar_evento(evento)

                elif jogo_em_execucao == "JOKENPO":''')

# 6. Desenho
trocar('\n        if jogo_em_execucao == "JOKENPO":', '''
        if jogo_em_execucao == "SPACE INVADERS":

            space_invaders.desenhar(
                tela,
                fonte_titulo,
                fonte_pixel,
                fonte_pequena
            )

        elif jogo_em_execucao == "JOKENPO":''')

compile(codigo, "main_atualizado.py", "exec")
shutil.copy("main_atualizado.py", "main_atualizado_backup.py")

with open("main_atualizado.py", "w", encoding="utf-8") as arquivo:
    arquivo.write(codigo)

print("Pronto! main_atualizado.py integrado. Cópia anterior: main_atualizado_backup.py")