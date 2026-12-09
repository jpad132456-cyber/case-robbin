"""O benchmark: os casos-chave rodados com IA (fase 8).

    uv run python -m avaliacao.benchmark <dev|staging>                 # os candidatos e uma sugestão
    uv run python -m avaliacao.benchmark <dev|staging> --gravar PED... # grava a escolha em benchmark.yml

Na entrega, a rodada com IA não cobre os 80 pedidos: cobre uns 20 casos que
mostram o que a IA faz (D8 revista, D18). A escolha é do dono da política, a
partir de uma lista que o Python monta sem IA:

1. o modo de medição (só regras, `motor.medicao`) decide os 80 pedidos;
2. saem os óbvios: categoria 100%, sem alerta e nível alta (4 parcelas), que a
   conta resolve sem a IA ter o que acrescentar;
3. cada um dos outros recebe as etiquetas que o fazem útil (regra dura, dado
   faltando, sinal de fraude, caso de borda, lojista novo etc.);
4. a sugestão cobre cada etiqueta com até 2 pedidos, numa ordem fixa dada
   pela impressão da base (não é uma escolha à mão nem depende de quem roda).

A escolha fica em `avaliacao/benchmark.yml`, com as etiquetas de cada pedido
como o motivo. O motivo de não estar pré-aprovado não entra aqui: quem o dá é a
Triagem (IA), depois.

As taxas do benchmark valem para esses casos, que foram escolhidos, e não para
a carteira: o relatório diz isso (D24 revista).
"""

import argparse
import hashlib
import sys
from pathlib import Path

import yaml

from avaliacao.saidas import passou_pelos_agentes
from fluxo.bandeiras import SINAIS_A_IA_A_FAVOR, SINAIS_A_IA_CONTRA
from motor import limite, medicao

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "avaliacao" / "benchmark.yml"
TAMANHO = 20
POR_ETIQUETA = 2
ESTABILIDADE_PEDIDOS = 8  # D21: 3 execuções em 8 pedidos do benchmark, se a cota der
ESTABILIDADE_DA_CARTEIRA = 4  # D21 revista: mais 4 sorteados fora do benchmark, que diminuem o viés dos casos difíceis
ESTABILIDADE_REPETICOES = 3
SAL_DO_SORTEIO = "estabilidade da carteira"  # uma ordem própria, independente da que montou a sugestão
# Os pedidos da conferência das parcelas que ficou pendente na D29 (o pagamento único com a liberação em partes).
PENDENTES_DA_D29 = ("PED0018502", "PED0018622", "PED0018474", "PED0018436", "PED0018440", "PED0018729")

# As etiquetas, na ordem em que a sugestão as cobre.
ETIQUETAS = {
    "sinal_de_fraude": "sinal de fraude (pagamento único)",
    "sinal_contra": "sinal à IA contra (o que a nota não viu)",
    "sinal_a_favor": "sinal a favor (experiência no setor ou nota baixa por falta de histórico)",
    "caso_de_borda": "caso de borda (perto de um corte)",
    "novo": "novo na distribuidora",
    "extraordinaria": "compra extraordinária",
    "categoria_baixa": "categoria 50%, 25% ou 0",
    "nivel_media": "nível média",
    "nivel_baixa": "nível baixa",
    "saldo_devedor": "saldo devedor na Robbin",
    "pendente_d29": "conferência das parcelas pendente (D29)",
    "dado_faltando": "dado faltando no pedido (a leitura da conversa completa)",
    "analista_pelo_python": "o Python manda ao analista",
    "regra_dura": "regra dura (decide sem IA, como contraste)",
}
CONCEDE = ("aprovar", "aprovar uma parte", "aprovar com condição")
CONTRASTE = ("dado_faltando", "analista_pelo_python", "regra_dura")  # os caminhos sem agentes


def _valor(s: dict, id: str):
    return ((s["rodadas"][-1]["metricas"].get(id)) or {}).get("valor")


def obvio(s: dict) -> bool:
    """100%, sem alerta e nível alta: a conta resolve, e a IA não tem o que acrescentar."""
    return (s["decisao"]["decisao"] in CONCEDE and s["categoria_pct"] == 100 and _valor(s, "sem_alerta") is True
            and s["parcelas"]["nivel_de_confianca"] == limite.ALTA)


def etiquetas(s: dict) -> list[str]:
    """O que faz o pedido útil para o benchmark, na ordem de ETIQUETAS.

    As etiquetas do que a IA pesa só valem para quem chega aos agentes (o
    Python concede de partida): num pedido que a regra dura recusa, a IA nunca
    vê o sinal. As três últimas são os caminhos sem agentes, como contraste.
    """
    d = s["decisao"]
    chega = d["decisao"] in CONCEDE
    tem = {
        "sinal_de_fraude": chega and bool(s["parcelas"]["sinais_de_fraude"]),
        "sinal_contra": chega and any(_valor(s, id) is True for id in SINAIS_A_IA_CONTRA),
        "sinal_a_favor": chega and any(_valor(s, id) is True
                                       for id in (*SINAIS_A_IA_A_FAVOR, "nota_baixa_por_falta_de_historico")),
        "caso_de_borda": chega and bool(s["caso_de_borda"]),
        "novo": chega and _valor(s, "novo_na_distribuidora") is True,
        "extraordinaria": chega and _valor(s, "tipo_de_compra") == "extraordinária",
        "categoria_baixa": chega and s["categoria_pct"] in (50, 25, 0),
        "nivel_media": chega and s["parcelas"]["nivel_de_confianca"] == limite.MEDIA,
        "nivel_baixa": chega and s["parcelas"]["nivel_de_confianca"] == limite.BAIXA,
        "saldo_devedor": chega and float(_valor(s, "saldo_devedor") or 0) > 0,
        "pendente_d29": s["pedido_id"] in PENDENTES_DA_D29,
        "dado_faltando": d["decisao"] == "pedir dado",
        "analista_pelo_python": d["decisao"] == "mandar para analista",
        "regra_dura": d["por"] == "regra dura",
    }
    return [e for e in ETIQUETAS if tem[e]]


def _ordem(pedido_id: str, impressao_da_base: str) -> str:
    return hashlib.sha256(f"{impressao_da_base}:{pedido_id}".encode()).hexdigest()


def candidatos(saidas: list[dict]) -> list[dict]:
    """Os pedidos não óbvios, cada um com a decisão só com regras e as etiquetas."""
    lista = []
    for s in sorted(saidas, key=lambda s: s["pedido_id"]):
        if obvio(s):
            continue
        d = s["decisao"]
        lista.append({"pedido_id": s["pedido_id"], "decisao": d["decisao"], "por": d["por"],
                      "categoria_pct": s["categoria_pct"], "nivel_de_confianca": s["parcelas"]["nivel_de_confianca"],
                      "etiquetas": etiquetas(s)})
    return lista


def _meta(etiqueta: str, rodada: int) -> int:
    if etiqueta in CONTRASTE:
        return min(rodada, POR_ETIQUETA)
    if etiqueta == "pendente_d29":
        return len(PENDENTES_DA_D29)  # todos os que não são óbvios: fecham a conferência da D29
    return rodada


def sugerir(lista: list[dict], impressao_da_base: str, tamanho: int = TAMANHO) -> list[str]:
    """Cobre cada etiqueta com POR_ETIQUETA pedidos e vai subindo a meta até `tamanho`.

    Os caminhos sem agentes (CONTRASTE) ficam em POR_ETIQUETA. Em cada passo,
    prefere quem cobre mais etiquetas abaixo da meta; o empate segue a ordem
    fixa dada pela impressão da base.
    """
    ordem = sorted(lista, key=lambda c: _ordem(c["pedido_id"], impressao_da_base))
    escolhidos: list[str] = []
    contagem = dict.fromkeys(ETIQUETAS, 0)
    rodada = POR_ETIQUETA
    while len(escolhidos) < tamanho:
        antes = len(escolhidos)
        for etiqueta in ETIQUETAS:
            while contagem[etiqueta] < _meta(etiqueta, rodada) and len(escolhidos) < tamanho:
                opcoes = [c for c in ordem if etiqueta in c["etiquetas"] and c["pedido_id"] not in escolhidos
                          and not any(e in CONTRASTE and contagem[e] >= POR_ETIQUETA for e in c["etiquetas"])]
                if not opcoes:
                    break
                melhor = max(opcoes, key=lambda c: sum(contagem[e] < _meta(e, rodada) for e in c["etiquetas"]))
                escolhidos.append(melhor["pedido_id"])
                for e in melhor["etiquetas"]:
                    contagem[e] += 1
        if len(escolhidos) == antes and rodada > len(lista):
            break
        rodada += 1
    return escolhidos


def para_estabilidade(ultimas: dict[str, dict], impressao_da_base: str, quantos: int = ESTABILIDADE_PEDIDOS,
                      por_categoria: int = 2) -> list[str]:
    """Os pedidos repetidos no teste de estabilidade (D21), entre os que passaram pelos agentes.

    `ultimas`: a última execução gravada de cada pedido do benchmark. Pega até
    `por_categoria` de cada categoria de partida (da maior para a menor), na
    ordem fixa da impressão da base, e completa com os que sobrarem.
    """
    com_agentes = sorted((p for p, s in ultimas.items() if passou_pelos_agentes(s)),
                         key=lambda p: _ordem(p, impressao_da_base))
    por_cat: dict[int, list[str]] = {}
    for p in com_agentes:
        por_cat.setdefault((ultimas[p].get("decisao") or {}).get("categoria_de_partida") or 0, []).append(p)
    escolhidos = [p for cat in sorted(por_cat, reverse=True) for p in por_cat[cat][:por_categoria]][:quantos]
    escolhidos += [p for p in com_agentes if p not in escolhidos][:quantos - len(escolhidos)]
    return escolhidos


def da_carteira(ultimas: dict[str, dict], impressao_da_base: str, fora: list[str],
                quantos: int = ESTABILIDADE_DA_CARTEIRA) -> list[str]:
    """Os pedidos sorteados fora do benchmark para a estabilidade (D21 revista).

    `ultimas`: a última execução gravada de cada pedido do ambiente. Entre os que
    passaram pelos agentes e não estão em `fora` (o benchmark), os `quantos`
    primeiros numa ordem fixa dada pela impressão da base, com um sal próprio. É um
    sorteio que qualquer um refaz e chega nos mesmos pedidos. O sal o separa da
    ordem que montou a sugestão do benchmark: com a mesma ordem, os primeiros do
    resto tenderiam a ser os óbvios, que a sugestão pulou.
    """
    resto = [p for p, s in ultimas.items() if p not in set(fora) and passou_pelos_agentes(s)]
    return sorted(resto, key=lambda p: _ordem(p, f"{impressao_da_base}:{SAL_DO_SORTEIO}"))[:quantos]


def carregar(arquivo: Path = ARQUIVO) -> dict:
    """A escolha gravada: {"impressao_da_base", "pedidos": [{"pedido_id", "por_que"}]}."""
    if not arquivo.exists():
        raise FileNotFoundError(f"{arquivo.relative_to(RAIZ)} não existe: rode antes "
                                "`uv run python -m avaliacao.benchmark staging --gravar PED...`")
    return yaml.safe_load(arquivo.read_text(encoding="utf-8"))


def pedidos(arquivo: Path = ARQUIVO) -> list[str]:
    return [p["pedido_id"] for p in carregar(arquivo)["pedidos"]]


def gravar(escolha: list[str], lista_toda: list[dict], impressao_da_base: str, arquivo: Path = ARQUIVO) -> Path:
    por_id = {c["pedido_id"]: c for c in lista_toda}
    faltam = [p for p in escolha if p not in por_id]
    if faltam:
        raise ValueError(f"fora da lista de candidatos (óbvios ou inexistentes): {', '.join(faltam)}")
    dados = {"impressao_da_base": impressao_da_base,
             "pedidos": [{"pedido_id": p, "por_que": [ETIQUETAS[e] for e in por_id[p]["etiquetas"]]} for p in escolha]}
    cabeca = ("# O benchmark da fase 8: os casos-chave rodados com IA, escolhidos pelo dono da política\n"
              "# entre os candidatos de `uv run python -m avaliacao.benchmark` (os óbvios ficam de fora).\n"
              "# Escolhidos, não sorteados: as taxas valem para estes casos, não para a carteira.\n")
    arquivo.write_text(cabeca + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return arquivo


def em_texto(lista: list[dict], sugestao: list[str], total: int, obvios: int) -> str:
    linhas = [f"{total} pedidos; {obvios} óbvios fora (100%, sem alerta, 4 parcelas); {len(lista)} candidatos.", "",
              "| Pedido | Sugerido | Só regras | Categoria | Nível | Por que é útil |", "|---|---|---|---|---|---|"]
    for c in lista:
        linhas.append(f"| {c['pedido_id']} | {'sim' if c['pedido_id'] in sugestao else ''} | {c['decisao']} "
                      f"({c['por']}) | {c['categoria_pct']}% | {c['nivel_de_confianca']} | "
                      f"{'; '.join(ETIQUETAS[e] for e in c['etiquetas']) or '—'} |")
    cobertas = {e: sum(e in c["etiquetas"] for c in lista if c["pedido_id"] in sugestao) for e in ETIQUETAS}
    linhas += ["", f"Sugestão ({len(sugestao)}): " + " ".join(sugestao), "",
               "Cobertura da sugestão: " + "; ".join(f"{ETIQUETAS[e]} {n}" for e, n in cobertas.items())]
    return "\n".join(linhas) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Os candidatos do benchmark (sem IA) e a escolha.")
    parser.add_argument("ambiente", choices=medicao.AMBIENTES)
    parser.add_argument("--gravar", nargs="+", metavar="PED", help="grava estes pedidos em avaliacao/benchmark.yml")
    args = parser.parse_args()
    saidas, versao = medicao.rodar(args.ambiente)
    lista = candidatos(saidas)
    if args.gravar:
        arquivo = gravar(args.gravar, lista, versao["base"])
        print(f"{len(args.gravar)} pedidos gravados em {arquivo.relative_to(RAIZ)}")
        return 0
    sugestao = sugerir(lista, versao["base"])
    print(em_texto(lista, sugestao, len(saidas), len(saidas) - len(lista)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
