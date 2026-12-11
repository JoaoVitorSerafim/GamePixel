import json
import os

PASTA = os.path.dirname(__file__)
ARQUIVO = os.path.join(PASTA, "recordes.json")

NOME_PADRAO = "JOGADOR"


def carregar_dados():
    if not os.path.exists(ARQUIVO):
        return {}

    try:
        with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)

    except (json.JSONDecodeError, OSError):
        return {}


def salvar_dados(dados):
    with open(ARQUIVO, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, indent=4, ensure_ascii=False)


# JOGADOR
def carregar_nome_jogador():
    dados = carregar_dados()
    nome = dados.get("configuracoes", {}).get("nome_jogador")
    return nome if nome else NOME_PADRAO


def salvar_nome_jogador(nome):
    nome = nome.strip().upper()
    if not nome:
        nome = NOME_PADRAO

    dados = carregar_dados()
    if "configuracoes" not in dados:
        dados["configuracoes"] = {}
    dados["configuracoes"]["nome_jogador"] = nome
    salvar_dados(dados)


# RANKING
def carregar_ranking(jogo):
    dados = carregar_dados()
    ranking = dados.get(jogo, [])
    if isinstance(ranking, int):
        return [{"nome": "JOGADOR", "pontos": ranking}]
    return ranking


def registrar_pontuacao(jogo, pontuacao, nome=None):
    dados = carregar_dados()
    if nome is None:
        nome = carregar_nome_jogador()
    nome = nome.strip().upper()

    ranking = dados.get(jogo, [])
    if isinstance(ranking, int):
        ranking = [{"nome": "JOGADOR", "pontos": ranking}]

    pontuacoes_anteriores = [
        item["pontos"] for item in ranking
        if item["nome"].strip().upper() == nome
    ]
    if pontuacoes_anteriores:
        maior_pontuacao = max(pontuacoes_anteriores)
        if pontuacao <= maior_pontuacao:
            return

    ranking = [
        item for item in ranking
        if item["nome"].strip().upper() != nome
    ]
    ranking.append({"nome": nome, "pontos": pontuacao})
    ranking.sort(key=lambda item: item["pontos"], reverse=True)
    dados[jogo] = ranking[:10]
    salvar_dados(dados)


def remover_recordista(jogo, indice):
    """Remove do ranking do jogo o registro na posição indicada (índice começa em 0)."""
    dados = carregar_dados()
    ranking = dados.get(jogo, [])

    if isinstance(ranking, int):
        ranking = [{"nome": "JOGADOR", "pontos": ranking}]

    if not isinstance(ranking, list) or not (0 <= indice < len(ranking)):
        return False

    ranking.pop(indice)
    dados[jogo] = ranking
    salvar_dados(dados)
    return True


def carregar_recorde(jogo):
    ranking = carregar_ranking(jogo)
    if not ranking:
        return 0
    return ranking[0]["pontos"]


def salvar_recorde(jogo, pontuacao):
    ranking = carregar_ranking(jogo)
    if pontuacao > (ranking[0]["pontos"] if ranking else 0):
        registrar_pontuacao(jogo, pontuacao)
