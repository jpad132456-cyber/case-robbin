"""As checagens do Python sobre o resultado inteiro do de-para (D26).

Rodam sobre todas as linhas, e não sobre uma amostra, porque um de-para errado
contamina a base toda. Cada checagem tem nome, passou ou não, um detalhe com
as contagens e até EXEMPLOS exemplos (arquivo, linha, coluna e motivo).

- referencias: tudo o que o de-para cita existe, e o código da IA passou na
  conferência e na prova;
- cobertura: toda coluna do contrato vem da base ou está declarada "não existe";
- obrigatorias_com_origem: nenhuma coluna que não pode ficar vazia ficou sem origem;
- datas_e_numeros_lidos, valores_na_lista, obrigatorias_preenchidas,
  juncoes, ligacao: nenhuma linha foi para a quarentena por esse motivo;
- juncoes: também falha se uma junção "só linhas com par" deixou uma parte
  inteira sem linhas (sinal de chave em formatos diferentes dos dois lados);
- balanco: em cada parte, linhas que entram = linhas que saem + quarentena (+ as que se juntaram
  a outra do mesmo grupo, numa tabela agrupada)
  (as que ficam fora pelo filtro ou sem par numa junção são contadas à parte; as que nasceram
  de uma célula separada em várias entram, e o detalhe diz quantas a mais);
- totais: em cada coluna em reais, o total lido = o total que saiu + o da quarentena;
- codigo_executado: o código da IA rodou sem passar do tempo.
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from motor.contrato import Contrato, Tipo
from preenchimento import de_para as dp
from preenchimento.aplicar import LinhaEmQuarentena, Resultado

EXEMPLOS = 5


class Checagem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str
    passou: bool
    detalhe: str
    exemplos: list[str]


class Relatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    checagens: list[Checagem]

    @property
    def passou(self) -> bool:
        return all(c.passou for c in self.checagens)

    def falhas(self) -> list[Checagem]:
        return [c for c in self.checagens if not c.passou]


def quarentena_por_coluna(resultado: Resultado, tabelas: list[str] | None = None, limite: int = 15
                          ) -> list[str]:
    """A quarentena contada por tabela, coluna e motivo, da maior para a menor (sem valores da base)."""
    contas: dict[tuple, int] = {}
    entram = {}
    for c in resultado.contagens:
        entram[c.tabela] = entram.get(c.tabela, 0) + c.entram
    for q in resultado.quarentena:
        if tabelas is None or q.tabela in tabelas:
            chave = (q.tabela, q.coluna or "(linha inteira)", q.motivo)
            contas[chave] = contas.get(chave, 0) + 1
    ordem = sorted(contas.items(), key=lambda item: -item[1])
    return [f"{t}.{c}: {n} de {entram.get(t, 0)} linhas, {m}" for (t, c, m), n in ordem[:limite]]


def _exemplo(q: LinhaEmQuarentena) -> str:
    coluna = f", coluna {q.coluna}" if q.coluna else ""
    return f"{q.arquivo}, linha {q.linha}{coluna} ({q.tabela}): {q.motivo}"


def _motivo(q: LinhaEmQuarentena, contrato: Contrato) -> str:
    """Em qual checagem cai cada linha da quarentena."""
    if q.motivo.startswith("sem ligação"):
        return "ligacao"
    if q.motivo.startswith("junção"):
        return "juncoes"
    if q.motivo.startswith("coluna obrigatória"):
        return "obrigatorias_preenchidas"
    coluna = contrato.colunas().get(f"{q.tabela}.{q.coluna}")
    if coluna is not None and coluna.tipo in (Tipo.lista, Tipo.sim_ou_nao):
        return "valores_na_lista"
    return "datas_e_numeros_lidos"


def _por_quarentena(nome: str, linhas: list[LinhaEmQuarentena], o_que: str) -> Checagem:
    return Checagem(nome=nome, passou=not linhas,
                    detalhe=f"{len(linhas)} linhas na quarentena: {o_que}" if linhas else f"nenhuma linha: {o_que}",
                    exemplos=[_exemplo(q) for q in linhas[:EXEMPLOS]])


def checar(de_para: dp.DePara, resultado: Resultado, contrato: Contrato, erros_de_referencia: list[str],
           tabelas: list[str] | None = None) -> Relatorio:
    """Confere o resultado. Com `tabelas`, só essas (as de um pedaço do de-para)."""
    if tabelas is not None:
        so = set(tabelas)
        de_para = dp.DePara(tabelas=[p for p in de_para.tabelas if p.tabela in so],
                            observacoes=de_para.observacoes)
        contrato = contrato.model_copy(update={"tabelas": [t for t in contrato.tabelas if t.nome in so]})
        resultado = Resultado(
            tabelas={t: linhas for t, linhas in resultado.tabelas.items() if t in so},
            quarentena=[q for q in resultado.quarentena if q.tabela in so],
            contagens=[c for c in resultado.contagens if c.tabela in so],
            lidos={n: v for n, v in resultado.lidos.items() if n.split(".")[0] in so},
            brutas={k: v for k, v in resultado.brutas.items() if k[0] in so},
            erros_de_codigo=[e for e in resultado.erros_de_codigo if e.split(".")[0] in so])
    checagens = [Checagem(
        nome="referencias", passou=not erros_de_referencia,
        detalhe=f"{len(erros_de_referencia)} erros" if erros_de_referencia else "tudo o que o de-para cita existe",
        exemplos=erros_de_referencia[:EXEMPLOS])]

    descobertas, sem_origem = [], []
    declaradas = {}
    for parte in de_para.tabelas:
        if parte.situacao is dp.SituacaoTabela.nao_existe:
            declaradas.setdefault(parte.tabela, set()).add("*")
        for c in parte.colunas:
            declaradas.setdefault(parte.tabela, set()).add(c.coluna)
            if c.situacao is dp.SituacaoColuna.nao_da:
                descobertas.append(f"{parte.tabela}.{c.coluna}: não dá ({c.explicacao or 'sem explicação'})")
            elif c.situacao is dp.SituacaoColuna.nao_existe:
                coluna = contrato.colunas().get(f"{parte.tabela}.{c.coluna}")
                if coluna is not None and coluna.vazio is None:
                    sem_origem.append(f"{parte.tabela}.{c.coluna}")
    for tabela in contrato.tabelas:
        vistas = declaradas.get(tabela.nome, set())
        if "*" in vistas:
            continue
        descobertas += [f"{tabela.nome}.{c.nome}: não aparece" for c in tabela.colunas if c.nome not in vistas]
    checagens.append(Checagem(
        nome="cobertura", passou=not descobertas,
        detalhe=(f"{len(descobertas)} colunas sem origem nem 'não existe'" if descobertas
                 else "toda coluna do contrato vem da base ou está declarada 'não existe'"),
        exemplos=descobertas[:EXEMPLOS]))
    checagens.append(Checagem(
        nome="obrigatorias_com_origem", passou=not sem_origem,
        detalhe=(f"{len(sem_origem)} colunas obrigatórias declaradas 'não existe': as linhas dessas tabelas vão todas para a quarentena"
                 if sem_origem else "toda coluna obrigatória tem origem (ou a tabela inteira não existe)"),
        exemplos=sem_origem[:EXEMPLOS]))

    grupos: dict[str, list[LinhaEmQuarentena]] = {}
    for q in resultado.quarentena:
        grupos.setdefault(_motivo(q, contrato), []).append(q)
    for nome, o_que in [
        ("datas_e_numeros_lidos", "data, número ou texto que não foi lido"),
        ("valores_na_lista", "valor fora da lista fechada ou sem tradução"),
        ("obrigatorias_preenchidas", "coluna obrigatória vazia"),
        ("juncoes", "junção com mais de uma linha do outro lado"),
        ("ligacao", "chave que não liga à tabela de onde vem"),
    ]:
        checagens.append(_por_quarentena(nome, grupos.get(nome, []), o_que))
    vazias = [f"{c.tabela} (parte {c.parte}, {c.arquivo}): todas as {c.fora_pela_juncao} linhas ficaram sem par "
              "numa junção só com par; a chave pode estar em formatos diferentes dos dois lados"
              for c in resultado.contagens if c.fora_pela_juncao and not c.entram]
    if vazias:
        juncoes = next(c for c in checagens if c.nome == "juncoes")
        juncoes.passou = False
        juncoes.detalhe += f"; {len(vazias)} partes esvaziadas por junção só com par"
        juncoes.exemplos = (vazias + juncoes.exemplos)[:EXEMPLOS]

    desequilibradas = [
        f"{c.tabela} (parte {c.parte}, {c.arquivo}): entram {c.entram}, saem {c.saem}, quarentena {c.quarentena}"
        + (f", juntadas {c.agrupadas}" if c.agrupadas else "")
        for c in resultado.contagens if c.entram != c.saem + c.quarentena + c.agrupadas]
    entram = sum(c.entram for c in resultado.contagens)
    saem = sum(c.saem for c in resultado.contagens)
    em_quarentena = sum(c.quarentena for c in resultado.contagens)
    filtradas = sum(c.fora_pelo_filtro for c in resultado.contagens)
    sem_par = sum(c.fora_pela_juncao for c in resultado.contagens)
    juntadas = sum(c.agrupadas for c in resultado.contagens)
    separadas = sum(c.separadas for c in resultado.contagens)
    checagens.append(Checagem(
        nome="balanco", passou=not desequilibradas,
        detalhe=(f"entram {entram} = saem {saem} + quarentena {em_quarentena}"
                 + (f" + juntadas {juntadas}" if juntadas else "") + "; "
                 f"{filtradas} ficaram fora pelos filtros"
                 + (f"; {sem_par} fora por não ter par numa junção" if sem_par else "")
                 + (f"; {separadas} linhas a mais vieram de células separadas" if separadas else "")),
        exemplos=desequilibradas[:EXEMPLOS]))

    saida: dict[str, Decimal] = {}
    for tabela, linhas in resultado.tabelas.items():
        for s in linhas:
            for coluna, valor in s.valores.items():
                if isinstance(valor, Decimal) and contrato.colunas()[f"{tabela}.{coluna}"].tipo is Tipo.reais:
                    saida[f"{tabela}.{coluna}"] = saida.get(f"{tabela}.{coluna}", Decimal(0)) + valor
    na_quarentena: dict[str, Decimal] = {}
    for q in resultado.quarentena:
        for nome, valor in q.reais.items():
            na_quarentena[nome] = na_quarentena.get(nome, Decimal(0)) + valor
    nao_fecham = []
    for nome in sorted(set(resultado.lidos) | set(saida) | set(na_quarentena)):
        lido = resultado.lidos.get(nome, Decimal(0))
        s, q = saida.get(nome, Decimal(0)), na_quarentena.get(nome, Decimal(0))
        if lido != s + q:
            nao_fecham.append(f"{nome}: lido {lido}, saiu {s}, quarentena {q}")
    checagens.append(Checagem(
        nome="totais", passou=not nao_fecham,
        detalhe=(f"{len(nao_fecham)} colunas em reais não fecham" if nao_fecham
                 else f"{len(resultado.lidos)} colunas em reais: lido = saiu + quarentena"),
        exemplos=nao_fecham[:EXEMPLOS]))

    checagens.append(Checagem(
        nome="codigo_executado", passou=not resultado.erros_de_codigo,
        detalhe=(f"{len(resultado.erros_de_codigo)} códigos da IA não rodaram" if resultado.erros_de_codigo
                 else "nenhum código da IA passou do tempo"),
        exemplos=resultado.erros_de_codigo[:EXEMPLOS]))
    return Relatorio(checagens=checagens)
