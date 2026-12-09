"""Relatório de qualidade e perfil da base de um ambiente (fase 5; plano, seção 6.3).

    uv run python -m avaliacao.indicadores_dados dev

Lê só a cópia local do ouro (`lakehouse/<ambiente>/ouro.sqlite`), sem chamar o
Databricks, e grava `lakehouse/<ambiente>/qualidade_<impressão da base>.md`
(fora do git). O relatório tem:

1. Do arquivo ao ouro: quantas linhas cada arquivo tinha, o que o de-para fez
   com elas (filtro, junção, entram, saem, quarentena, agrupadas, separadas)
   e quantas chegaram ao ouro. Nenhuma linha some sem explicação.
2. A quarentena: a taxa e o motivo de cada recusa.
3. As expectativas da rodada: quantas linhas passaram e falharam em cada uma.
4. O perfil: por tabela e por coluna, o que tem e o que falta. Código e texto
   livre não têm os valores mostrados, só a contagem.
5. Os números da política vistos no perfil: o valor dos pedidos, as compras
   por categoria nos 12 meses antes do pedido (D16h) e os tetos de gasto (D3).

Só contagens e distribuições: nenhuma métrica da decisão é calculada aqui.
"""

import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from carga import ouro_local
from ia import configuracao
from motor import contrato as modulo_contrato
from motor.contrato import Contrato, Tipo

PERCENTIS = (10, 25, 50, 75, 90, 95)
CUSTO_TIPICO = (Decimal("0.25"), Decimal("0.50"))  # por análise, estimado antes de medir (D3)
POUCAS_COMPRAS = 10  # D16h revista: até 10 compras na categoria, nos 12 meses antes do pedido
FAIXAS = [("1", 1, 1), ("2", 2, 2), ("3", 3, 3), ("4 e 5", 4, 5), ("6 a 10", 6, 10), ("11 a 20", 11, 20),
          ("mais de 20", 21, None)]


def percentil(ordenados: list, p: int):
    """O percentil pelo posto mais próximo: um valor que existe na lista."""
    if not ordenados:
        return None
    posto = max(1, -(-p * len(ordenados) // 100))  # teto de p% de n
    return ordenados[posto - 1]


def _numero(valor) -> str:
    if valor is None:
        return "—"
    if isinstance(valor, Decimal):
        texto = f"{valor:,.2f}"
    elif isinstance(valor, float):
        texto = f"{valor:,.1f}"
    else:
        texto = f"{valor:,}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def _pct(parte: int, todo: int) -> str:
    return "—" if not todo else _numero(parte * 100 / todo) + "%"


def _tabela_md(cabecalho: list[str], linhas: list[list]) -> list[str]:
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    saida += ["| " + " | ".join(str(c) for c in linha) + " |" for linha in linhas]
    return saida


def _ler_tudo(arquivo: Path) -> tuple[dict, dict[str, list[dict]]]:
    banco = ouro_local._abrir("", arquivo)
    try:
        controle = dict(banco.execute("SELECT chave, valor FROM _controle"))
        tabelas = [t for (t,) in banco.execute("SELECT DISTINCT tabela FROM _colunas ORDER BY tabela")]
        return controle, {t: ouro_local._ler(banco, t, {}) for t in tabelas}
    finally:
        banco.close()


def _do_arquivo_ao_ouro(controle: dict, tabelas: dict[str, list[dict]], contrato: Contrato) -> tuple[list[str], int, int]:
    base = json.loads(controle.get("manifesto_da_base") or "{}")
    prata = json.loads(controle.get("manifesto_da_prata") or "{}")
    quarentena = tabelas.get("_quarentena_base", [])
    linhas = ["## 1. Do arquivo ao ouro", ""]
    arquivos = base.get("arquivos", [])
    linhas += [f"**Bronze:** {len(arquivos)} arquivos, {_numero(sum(a['linhas'] for a in arquivos))} linhas, "
               "todas conferidas contra o que o Python leu (linhas, colunas e células preenchidas).", ""]
    contagens = prata.get("contagens", [])
    if contagens:
        linhas += ["**O de-para (no Python)**, por tabela do contrato e parte:", ""]
        linhas += _tabela_md(
            ["Tabela", "Parte", "Arquivo", "Linhas", "Fora pelo filtro", "Fora pela junção", "Entram", "Saem",
             "Quarentena", "Agrupadas", "A mais (separadas)"],
            [[c["tabela"], c["parte"], c["arquivo"], _numero(c["linhas_do_arquivo"]), _numero(c["fora_pelo_filtro"]),
              _numero(c["fora_pela_juncao"]), _numero(c["entram"]), _numero(c["saem"]), _numero(c["quarentena"]),
              _numero(c["agrupadas"]), _numero(c["separadas"])] for c in contagens])
        linhas += ["", "Entram = saem + quarentena + agrupadas (as que viraram parte de outra linha do mesmo grupo).", ""]
    do_de_para = prata.get("tabelas", {})
    recusadas = Counter(q["tabela"] for q in quarentena if q["onde"] == "expectativa")
    corpo, total, total_recusadas = [], 0, 0
    for tabela in contrato.tabelas:
        nome = tabela.nome
        no_ouro = ouro_local.sem_a_copia_por_lojista(tabelas.get(nome, []), [c.nome for c in tabela.colunas])
        gerou = do_de_para.get(nome, 0)
        repetidas = gerou - recusadas[nome] - len(no_ouro)
        total += gerou
        total_recusadas += recusadas[nome]
        corpo.append([nome, _numero(gerou), _numero(recusadas[nome]), _numero(repetidas), _numero(len(no_ouro)),
                      _numero(len(tabelas.get(nome, [])))])
    linhas += ["**Da prata ao ouro (no Databricks):**", ""]
    linhas += _tabela_md(["Tabela", "Do de-para", "Quarentena (expectativas)", "Repetidas por inteiro",
                          "No ouro", "Linhas no ouro, por lojista"], corpo)
    linhas += ["", "Do de-para = quarentena + repetidas por inteiro (só em tabela de chave única) + no ouro. "
               "Uma linha da base pode virar várias (as atividades de um estabelecimento), e todas contam. Uma "
               "linha ligada a mais de um lojista (a mesma pessoa sócia de dois) conta uma vez em \"No ouro\" e "
               "aparece uma vez para cada lojista na última coluna.", ""]
    return linhas, total, total_recusadas


def _quarentena(tabelas: dict[str, list[dict]], do_de_para: int, recusadas: int, prata: dict) -> list[str]:
    quarentena = tabelas.get("_quarentena_base", [])
    no_de_para = prata.get("quarentena_do_de_para", 0)
    linhas = ["## 2. Quarentena", ""]
    linhas.append(f"- **No de-para (Python):** {_numero(no_de_para)} linha(s).")
    linhas.append(f"- **Nas expectativas da prata (Databricks):** {_numero(recusadas)} de {_numero(do_de_para)} "
                  f"linhas ({_pct(recusadas, do_de_para)}).")
    if not quarentena:
        linhas += ["", "Nenhuma linha foi recusada: tudo o que o de-para gerou passou nas expectativas da prata.", ""]
        return linhas
    motivos = Counter((q["tabela"], q["onde"], q["motivo"]) for q in quarentena)
    linhas += [""] + _tabela_md(["Tabela", "Onde", "Motivo", "Linhas"],
                                [[t, o, m, _numero(n)] for (t, o, m), n in sorted(motivos.items())]) + [""]
    return linhas


def _expectativas(tabelas: dict[str, list[dict]]) -> list[str]:
    qualidade = tabelas.get(ouro_local.QUALIDADE, [])
    linhas = ["## 3. Expectativas da rodada", ""]
    if not qualidade:
        return linhas + ["A cópia não tem as expectativas da rodada.", ""]
    falharam = [q for q in qualidade if q["falharam"]]
    linhas.append(f"{len(qualidade)} expectativas conferidas, {len(falharam)} com alguma linha recusada.")
    linhas += [""] + _tabela_md(["Tabela", "Expectativa", "Passaram", "Falharam"],
                                [[q["tabela"], q["expectativa"], _numero(q["passaram"]), _numero(q["falharam"])]
                                 for q in qualidade]) + [""]
    return linhas


def _perfil(tabelas: dict[str, list[dict]], contrato: Contrato) -> list[str]:
    linhas = ["## 4. Perfil da base (no ouro)", "",
              "Por coluna: quanto está vazio e, conforme o tipo, a distribuição. Código e texto livre mostram só "
              "quantos valores diferentes há.", ""]
    for tabela in contrato.tabelas:
        registros = tabelas.get(tabela.nome, [])
        unicos = ouro_local.sem_a_copia_por_lojista(registros, [c.nome for c in tabela.colunas])
        lojistas = len({r["lojista_id"] for r in registros if r.get("lojista_id")})
        linhas += [f"### `{tabela.nome}`", "",
                   f"{_numero(len(unicos))} linhas" + (f", {_numero(lojistas)} lojistas." if lojistas else ".")]
        if not unicos:
            linhas.append("")
            continue
        corpo = []
        for c in tabela.colunas:
            valores = [r[c.nome] for r in unicos]
            cheios = [v for v in valores if v is not None]
            vazio = _pct(len(valores) - len(cheios), len(valores))
            if c.tipo in (Tipo.inteiro, Tipo.reais, Tipo.percentual):
                ordenados = sorted(cheios)
                resumo = ", ".join(f"p{p} {_numero(percentil(ordenados, p))}" for p in (10, 50, 90))
                resumo += f"; mín {_numero(ordenados[0])}, máx {_numero(ordenados[-1])}" if ordenados else ""
            elif c.tipo is Tipo.lista:
                resumo = ", ".join(f"`{k}` {_numero(n)}" for k, n in Counter(cheios).most_common())
            elif c.tipo in (Tipo.data, Tipo.mes):
                resumo = f"de {min(cheios)} a {max(cheios)}" if cheios else ""
            elif c.tipo is Tipo.sim_ou_nao:
                contagem = Counter(cheios)
                resumo = f"sim {_numero(contagem[True])}, não {_numero(contagem[False])}"
            else:
                resumo = f"{_numero(len(set(cheios)))} valores diferentes"
            corpo.append([f"`{c.nome}`", c.tipo.value, vazio, resumo])
        linhas += [""] + _tabela_md(["Coluna", "Tipo", "Vazio", "Distribuição"], corpo) + [""]
    return linhas


def _um_ano_antes(dia: date) -> date:
    try:
        return dia.replace(year=dia.year - 1)
    except ValueError:  # 29 de fevereiro
        return dia.replace(year=dia.year - 1, day=28)


def compras_na_janela(pedidos: list[dict], compras: list[dict]) -> list[tuple[int, Decimal]]:
    """Para cada pedido e categoria com compra: quantas compras e quanto valor nos 12 meses antes do pedido.

    A mesma janela da métrica `ciclo_de_giro_por_categoria` (D16h): compras não canceladas, contadas pelo
    código da compra; a data do pedido fica fora.
    """
    por_lojista: dict[str, list[dict]] = defaultdict(list)
    for c in compras:
        if not c["cancelada"]:
            por_lojista[c["lojista_id"]].append(c)
    saida = []
    for p in pedidos:
        if not p.get("data"):
            continue
        fim = date.fromisoformat(p["data"])
        inicio = _um_ano_antes(fim)
        codigos: dict[str, set] = defaultdict(set)
        valor: dict[str, Decimal] = defaultdict(Decimal)
        for c in por_lojista[p["lojista_id"]]:
            if inicio <= date.fromisoformat(c["data"]) < fim:
                codigos[c["categoria"]].add(c["compra_id"])
                valor[c["categoria"]] += c["valor_bruto"] or Decimal(0)
        saida += [(len(codigos[cat]), valor[cat]) for cat in codigos]
    return saida


def _politica_no_perfil(ambiente: str, tabelas: dict[str, list[dict]]) -> list[str]:
    linhas = ["## 5. Os números da política, no perfil", ""]
    pedidos = list({r["pedido_id"]: r for r in tabelas.get("pedidos", [])}.values())
    valores = sorted(r["valor"] for r in pedidos if r["valor"] is not None)
    linhas += ["### Valor dos pedidos", "",
               f"{_numero(len(pedidos))} pedidos; {_numero(len(valores))} com valor na base "
               f"(os outros vêm da conversa ou da pergunta ao vendedor). O valor não muda o modelo da análise: "
               f"a escada está desligada (C13b revista).", ""]
    if valores:
        linhas += _tabela_md(["Percentil", "Valor do pedido (R$)"],
                             [[f"p{p}", _numero(percentil(valores, p))] for p in PERCENTIS]
                             + [["máximo", _numero(valores[-1])]]) + [""]
    pares = compras_na_janela(pedidos, tabelas.get("compras", []))
    total = sum(v for _, v in pares)
    linhas += ["### Compras por categoria nos 12 meses antes do pedido (D16h)", "",
               f"Até {POUCAS_COMPRAS} compras numa categoria são poucas: ela usa o intervalo geral do lojista "
               f"(D16h revista). Pares pedido × categoria com ao menos uma compra na janela: "
               f"{_numero(len(pares))}.", ""]
    if pares:
        corpo = []
        for nome, de, ate in FAIXAS:
            na_faixa = sum(1 for n, _ in pares if n >= de and (ate is None or n <= ate))
            ate_aqui = [(n, v) for n, v in pares if ate is None or n <= ate]
            corpo.append([nome, _numero(na_faixa), _pct(len(ate_aqui), len(pares)),
                          f"{100 * sum(v for _, v in ate_aqui) / total:.1f}%".replace(".", ",") if total else "–"])
        linhas += _tabela_md(["Compras na categoria", "Pares pedido × categoria", "Acumulado",
                              "Valor comprado, acumulado"], corpo) + [""]
    orcamento = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / f"{ambiente}.yml").get("orcamento", {})
    por_analise = (orcamento.get("analise") or {}).get("custo_usd")
    rodada = (orcamento.get("rodada") or {}).get("custo_usd")
    n = len(pedidos)
    linhas += ["### Tetos de gasto (D3 revista)", "",
               f"- Pedidos neste conjunto: {_numero(n)}.",
               f"- Custo típico estimado de uma análise (D3, antes de medir): US$ {_numero(CUSTO_TIPICO[0])} a "
               f"{_numero(CUSTO_TIPICO[1])}; uma rodada com todos: US$ {_numero(CUSTO_TIPICO[0] * n)} a "
               f"{_numero(CUSTO_TIPICO[1] * n)}.",
               f"- Teto por análise em `config/{ambiente}.yml`: "
               + (f"US$ {_numero(Decimal(str(por_analise)))}." if por_analise is not None else "não definido."),
               f"- Teto por rodada em `config/{ambiente}.yml`: "
               + (f"US$ {_numero(Decimal(str(rodada)))}." if rodada is not None else "não definido."), ""]
    return linhas


def gerar(ambiente: str, arquivo: Path | None = None, contrato: Contrato | None = None) -> str:
    contrato = contrato or modulo_contrato.carregar()
    controle, tabelas = _ler_tudo(arquivo or ouro_local.caminho(ambiente))
    prata = json.loads(controle.get("manifesto_da_prata") or "{}")
    linhas = [
        f"# Qualidade da base: {ambiente}",
        "",
        f"- Base: `{controle.get('impressao_da_base_no_bronze', '?')}`; de-para: "
        f"`{controle.get('impressao_do_de_para', '?')}`; séries: `{controle.get('consulta_das_series', '?')}`.",
        f"- Catálogo `{controle.get('catalogo', '?')}`, cópia baixada em {controle.get('baixado_em', '?')}.",
        "- Gerado por `avaliacao/indicadores_dados.py` a partir da cópia local do ouro. Só contagens e "
        "distribuições: nenhuma métrica da decisão.",
        "",
    ]
    corpo, do_de_para, recusadas = _do_arquivo_ao_ouro(controle, tabelas, contrato)
    linhas += corpo
    linhas += _quarentena(tabelas, do_de_para, recusadas, prata)
    linhas += _expectativas(tabelas)
    linhas += _perfil(tabelas, contrato)
    linhas += _politica_no_perfil(ambiente, tabelas)
    return "\n".join(linhas) + "\n"


def escrever(ambiente: str, arquivo: Path | None = None, contrato: Contrato | None = None) -> Path:
    arquivo = arquivo or ouro_local.caminho(ambiente)
    controle, _ = _ler_tudo(arquivo)
    destino = arquivo.parent / f"qualidade_{controle.get('impressao_da_base_no_bronze', 'sem_base')}.md"
    destino.write_text(gerar(ambiente, arquivo, contrato), encoding="utf-8")
    return destino


def main() -> int:
    parser = argparse.ArgumentParser(description="Relatório de qualidade e perfil da base (fase 5).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    ambiente = parser.parse_args().ambiente
    try:
        destino = escrever(ambiente)
    except (FileNotFoundError, sqlite3.Error) as erro:
        print(f"Erro: {erro}")
        return 2
    print(f"gravado: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
