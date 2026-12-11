
import random
import time


class PersonalidadeGameBoy:

    def __init__(self):
        self.mensagem = ""
        self.tempo_mensagem = 0
        self.duracao_mensagem = 4000

        self.humor = 0
        self.derrotas = 0
        self.vitorias = 0
        self.partidas = 0

        self.frases = {
            "sarcastico": [
                "Que jogada brilhante... se o objetivo era perder.",
                "Você pensou nisso antes de fazer?",
                "Estou impressionado. Negativamente.",
            ],

            "caotico": [
                "ALERTA! O caos foi oficialmente instalado.",
                "Alguém desligue e ligue esse jogador.",
                "Não estava nos meus circuitos prever isso.",
            ],

            "arrogante": [
                "Eu venceria isso sem nem estar ligado.",
                "Sua habilidade é uma experiência interessante.",
                "Claramente, estamos em níveis diferentes.",
            ],

            "sombrio": [
                "Até as sombras estão decepcionadas.",
                "Essa partida terminou antes de encontrar um propósito.",
                "O silêncio depois dessa derrota é ensurdecedor.",
            ],

            "dramatico": [
                "Depois de tudo que fiz por você...",
                "Não acredito que testemunhei isso.",
                "Preciso de um momento para processar essa tragédia.",
            ]
        }

        self.mensagem_inicial()

    def falar(self, texto, duracao=4000):
        self.mensagem = texto
        self.tempo_mensagem = time.time()
        self.duracao_mensagem = duracao

    def mensagem_inicial(self):
        frases = [
            "Bem-vindo. Tente não passar vergonha.",
            "Sistema iniciado. Expectativas reduzidas.",
            "Ah, você voltou. Que surpresa.",
            "PIXEL STATION online. Infelizmente para mim."
        ]
        self.falar(random.choice(frases), 5000)

    def reagir(self, situacao):

        self.partidas += 1

        if situacao == "derrota":
            self.derrotas += 1
            self.humor -= 1

        elif situacao == "vitoria":
            self.vitorias += 1
            self.humor += 1

        elif situacao == "recorde":
            self.vitorias += 1
            self.humor += 2

        elif situacao == "inatividade":
            self.humor -= 1

        if situacao == "derrota" and self.derrotas >= 5:
            texto = "Cinco derrotas. Já considerou conversar com o manual?"
        elif situacao == "recorde":
            texto = "Um recorde! Não vou mentir, foi surpreendente."
        elif situacao == "vitoria":
            texto = "Você ganhou. Vou fingir que não fiquei impressionado."
        elif situacao == "derrota":
            texto = "Mais uma derrota para o seu currículo."
        elif situacao == "inatividade":
            texto = "Alô? Você ainda está aí ou virou decoração?"
        else:
            texto = random.choice(
                random.choice(list(self.frases.values()))
            )

        self.falar(texto)

    def atualizar(self):
        if not self.mensagem:
            return ""

        if time.time() - self.tempo_mensagem > self.duracao_mensagem / 1000:
            self.mensagem = ""

        return self.mensagem

    def comentario_aleatorio(self):
        personalidade = random.choice(list(self.frases.keys()))
        self.falar(random.choice(self.frases[personalidade]))

    def esta_falando(self):
        return bool(self.atualizar())
