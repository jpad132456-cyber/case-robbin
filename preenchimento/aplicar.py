"""Aplica o de-para a todas as linhas da base (D26).

Para cada parte de cada tabela do de-para:
1. pega as linhas do arquivo da parte;
2. faz as junções por chave (mais de uma linha do outro lado: quarentena);
   os filtros de uma junção escolhem as linhas do outro arquivo que entram nela;
3. separa a célula com vários valores em várias linhas, se a parte pede, e
   aplica os filtros (linha fora do filtro é contada, não some);
4. lê cada coluna com a operação escolhida; o código da IA roda uma vez por
   coluna, para todas as linhas, em processo separado (codigo_ia.py);
5. valor que não se lê, valor fora da lista ou coluna obrigatória vazia
   mandam a linha para a quarentena, com o motivo.
Depois, linha cuja chave não liga à tabela de onde vem (o lojista, o pedido,
o crédito...) também vai para a quarentena.

O resultado fica na memória. Como o mesmo de-para roda no Databricks, entre o
bronze e a prata, é decidido na fase 5.

Os totais em reais são somados três vezes: o que foi lido, o que saiu e o que
foi para a quarentena. A checagem "os totais fecham" compara os três.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from motor.contrato import Contrato, Tabela, Tipo
from preenchimento import codigo_ia
from preenchimento import de_para as dp
from preenchimento.perfil import Arquivo


@dataclass
class LinhaEmQuarentena:
    tabela: str
    parte: int
    arquivo: str
    linha: int  # número da linha no arquivo (o cabeçalho é a linha 1)
    coluna: str | None
    motivo: str
    reais: dict[str, Decimal] = field(default_factory=dict)  # valores em reais já lidos


@dataclass
class Contagem:
    tabela: str
    parte: int
    arquivo: str
    linhas_do_arquivo: int
    fora_pelo_filtro: int = 0
    fora_pela_juncao: int = 0  # sem par numa junção "só linhas com par" (dp.Juncao)
    entram: int = 0
    saem: int = 0
    quarentena: int = 0
    agrupadas: int = 0  # linhas que entraram numa linha do mesmo grupo (agrupamento)
    separadas: int = 0  # linhas a mais, nascidas de uma célula com vários valores (dp.Separacao)


@dataclass
class Saida:
    parte: int
    linha: int
    valores: dict


@dataclass
class Resultado:
    tabelas: dict[str, list[Saida]]
    quarentena: list[LinhaEmQuarentena]
    contagens: list[Contagem]
    lidos: dict[str, Decimal]  # <tabela>.<coluna> em reais → total lido das linhas que entraram
    brutas: dict[tuple[str, int], dict[int, dict[str, str]]]  # (tabela, parte) → linha → bruto
    erros_de_codigo: list[str]

    def linhas(self, tabela: str) -> list[dict]:
        return [s.valores for s in self.tabelas.get(tabela, [])]


def _ordem(contrato: Contrato) -> list[Tabela]:
    """As tabelas em ordem de dependência: quem é alvo de ligação vem antes."""
    por_nome = {t.nome: t for t in contrato.tabelas}
    visitadas, ordem = set(), []

    def visitar(t: Tabela):
        if t.nome in visitadas:
            return
        visitadas.add(t.nome)
        for c in t.colunas:
            if c.liga_a and c.liga_a != t.nome:
                visitar(por_nome[c.liga_a])
        ordem.append(t)

    for t in contrato.tabelas:
        visitar(t)
    return ordem


def _passa(filtro: dp.Filtro, valor: str) -> bool:
    v = valor.strip()
    op = filtro.operador
    if op is dp.OperadorFiltro.vazio:
        return v == ""
    if op is dp.OperadorFiltro.nao_vazio:
        return v != ""
    if op is dp.OperadorFiltro.maior_que:  # célula vazia ou que não se lê não passa
        try:
            return v != "" and dp.ler_numero(v, filtro.separador_decimal, filtro.separador_milhar,
                                             dp.Fator.um) > Decimal(filtro.valores[0])
        except (dp.ErroDeValor, InvalidOperation, IndexError, TypeError, KeyError, AttributeError):
            return False
    alvos = {x.strip() for x in filtro.valores}
    if op in (dp.OperadorFiltro.igual, dp.OperadorFiltro.em):
        return v in alvos
    return v not in alvos


def _valor(contexto: dict[tuple[str, str], str], ref: dp.Ref) -> str:
    return contexto.get((ref.arquivo, ref.coluna), "")


def _chave(valores, j: dp.Juncao) -> tuple[str, ...] | None:
    """A chave de uma junção (dp.Juncao); None, que não acha par, quando alguma parte fica vazia."""
    partes = [re.sub(r"[^0-9A-Za-z]", "", v).upper() if j.sem_pontuacao else v.strip() for v in valores]
    if any(not parte for parte in partes):
        return None
    return ("".join(partes),) if j.emendar_colunas else tuple(partes)


_SEPARADORES = {dp.SeparadorDeLista.espaco: " "}


def _separar(contexto: dict, separacao: dp.Separacao) -> list[dict]:
    """A linha, uma vez por valor da célula (dp.Separacao). Célula vazia: a linha como está."""
    chave = (separacao.coluna.arquivo, separacao.coluna.coluna)
    separador = _SEPARADORES.get(separacao.separador, separacao.separador.value)
    pedacos = [p.strip() for p in contexto.get(chave, "").split(separador) if p.strip()]
    if not pedacos:
        return [contexto]
    return [{**contexto, chave: p} for p in pedacos]


def _data(texto: str, formato: dp.FormatoData) -> str | None:
    try:
        return dp.ler_data(texto, formato, Tipo.data)
    except dp.ErroDeValor:
        return None


def _mais_recente(achadas: list[dict], mr: dp.MaisRecente, contexto: dict) -> list[dict]:
    """Das linhas com a mesma chave, as de data mais recente (até a data deste lado, se houver)."""
    limite = _data(_valor(contexto, mr.ate_a_data), mr.formato_ate) if mr.ate_a_data is not None else None
    if mr.ate_a_data is not None and limite is None:
        return []  # sem a data deste lado, nenhuma linha conta
    datadas = [(_data(linha.get(mr.data_de_la, ""), mr.formato_de_la), linha) for linha in achadas]
    validas = [(d, linha) for d, linha in datadas if d is not None and (limite is None or d <= limite)]
    if not validas:
        return []
    maior = max(d for d, _ in validas)
    return [linha for d, linha in validas if d == maior]


def aplicar_parte(tabela: Tabela, indice: int, parte: dp.TabelaDePara, arquivos: dict[str, Arquivo],
                  contrato: Contrato, resultado: Resultado) -> None:
    arquivo = arquivos[parte.arquivo]
    contagem = Contagem(tabela.nome, indice, parte.arquivo, len(arquivo.linhas))
    resultado.contagens.append(contagem)
    saidas = resultado.tabelas.setdefault(tabela.nome, [])
    brutas = resultado.brutas.setdefault((tabela.nome, indice), {})
    indices = {}
    for j in parte.juncoes:
        indice_da_juncao: dict[tuple[str, ...], list[dict[str, str]]] = {}
        for linha in arquivos[j.arquivo].linhas:
            if not all(_passa(f, linha.get(f.coluna.coluna, "")) for f in j.filtros):
                continue  # fora da junção pelos filtros dela
            chave = _chave((linha[nome] for nome in j.chave_de_la), j)
            if chave is not None:
                indice_da_juncao.setdefault(chave, []).append(linha)
        indices[j.arquivo] = indice_da_juncao
    colunas = {c.nome: c for c in tabela.colunas}

    def quarentena(numero, coluna, motivo, lidos=None):
        resultado.quarentena.append(LinhaEmQuarentena(
            tabela.nome, indice, parte.arquivo, numero, coluna, motivo, dict(lidos or {})))
        contagem.quarentena += 1

    # 1 a 3: junções e filtros
    contextos: list[tuple[int, dict]] = []
    for numero, linha in enumerate(arquivo.linhas, start=2):
        contexto = {(parte.arquivo, k): v for k, v in linha.items()}
        ambigua, sem_par = None, False
        for j in parte.juncoes:
            chave = _chave((_valor(contexto, ref) for ref in j.chave_daqui), j)
            achadas = indices[j.arquivo].get(chave, []) if chave is not None else []
            if achadas and j.mais_recente is not None:  # só as de data até a deste lado; fica a mais recente
                achadas = _mais_recente(achadas, j.mais_recente, contexto)
            if len(achadas) > 1:
                ambigua = j.arquivo
                break
            if achadas:
                contexto.update({(j.arquivo, k): v for k, v in achadas[0].items()})
            elif j.so_linhas_com_par:
                sem_par = True
                break
        if sem_par:
            contagem.fora_pela_juncao += 1
            continue
        separadas = _separar(contexto, parte.separar) if parte.separar is not None else [contexto]
        contagem.separadas += len(separadas) - 1
        for um in separadas:
            if not all(_passa(f, _valor(um, f.coluna)) for f in parte.filtros):
                contagem.fora_pelo_filtro += 1
                continue
            contagem.entram += 1
            if ambigua:
                quarentena(numero, None, f"junção com {ambigua}: mais de uma linha com a mesma chave")
                continue
            contextos.append((numero, um))
            # a linha bruta como chegou (com a célula inteira, se ela foi separada)
            brutas[numero] = {f"{a}:{c}": v for (a, c), v in contexto.items()}

    # 4: o código da IA roda uma vez por coluna, para todas as linhas
    do_codigo: dict[str, list[tuple[object, str | None]]] = {}
    for c in parte.colunas:
        if c.operacao is dp.Operacao.codigo_da_ia and c.codigo and c.coluna in colunas:
            entradas = [{r.coluna: _valor(ctx, r) for r in c.origem} for _, ctx in contextos]
            try:
                do_codigo[c.coluna] = codigo_ia.executar(c.codigo, entradas)
            except (codigo_ia.TempoEsgotado, RuntimeError) as erro:
                resultado.erros_de_codigo.append(f"{tabela.nome}.{c.coluna}: {erro}")
                do_codigo[c.coluna] = [(None, str(erro))] * len(entradas)

    # 4 e 5: cada coluna de cada linha
    for posicao, (numero, contexto) in enumerate(contextos):
        valores, falha, lidos = {}, None, {}
        for c in parte.colunas:
            coluna = colunas.get(c.coluna)
            if coluna is None:
                continue
            nome = f"{tabela.nome}.{c.coluna}"
            try:
                if c.situacao is not dp.SituacaoColuna.vem_da_base:
                    valor = None
                elif c.somar_so_quando is not None and not _passa(
                        c.somar_so_quando, _valor(contexto, c.somar_so_quando.coluna)):
                    valor = 0 if coluna.tipo is Tipo.inteiro else Decimal(0)  # a linha não entra nesta soma
                elif c.operacao is dp.Operacao.codigo_da_ia:
                    bruto, erro = do_codigo[c.coluna][posicao]
                    if erro:
                        raise dp.ErroDeValor(f"a expressão da IA falhou ({erro})")
                    valor = dp.converter(bruto, coluna, contrato)
                else:
                    valor = dp.ler([_valor(contexto, r) for r in c.origem], c, coluna, nome, contrato)
            except dp.ErroDeValor as erro:
                falha = falha or (c.coluna, str(erro))
                continue
            if coluna.tipo is Tipo.reais and valor is not None:
                lidos[nome] = valor
            junta = c.operacao in dp.JUNTAM_O_GRUPO  # obrigatória vale para o grupo, não para a linha
            if valor is None and coluna.vazio is None and falha is None and not junta:
                motivo = ("coluna obrigatória sem origem na base" if c.situacao is not dp.SituacaoColuna.vem_da_base
                          else "coluna obrigatória vazia")
                falha = (c.coluna, motivo)
            valores[c.coluna] = valor
        for nome, valor in lidos.items():
            resultado.lidos[nome] = resultado.lidos.get(nome, Decimal(0)) + valor
        if falha:
            quarentena(numero, falha[0], falha[1], lidos)
            continue
        saidas.append(Saida(indice, numero, valores))
        contagem.saem += 1

    if parte.agrupamento is not None:
        obrigatorias = {n for n, c in colunas.items() if c.vazio is None}
        _agrupar(parte, indice, dict(contextos), saidas, contagem, quarentena, obrigatorias)


def _chave_de_ordem(texto: str, formato: dp.FormatoData) -> tuple:
    """A data lida e, se houver, a hora: para pôr as linhas do grupo em ordem."""
    data = dp.ler_data(texto, formato, Tipo.data)
    hora = re.search(r"(\d{2}):(\d{2})(?::(\d{2}))?", texto.split(" ", 1)[-1] if " " in texto else
                     texto.split("T", 1)[-1])
    return (data,) + (tuple(int(g or 0) for g in hora.groups()) if hora else (0, 0, 0))


def _agrupar(parte: dp.TabelaDePara, indice: int, contextos: dict[int, dict], saidas: list[Saida],
             contagem: Contagem, quarentena, obrigatorias: set[str]) -> None:
    """Junta as linhas desta parte com os mesmos valores nas colunas do grupo (dp.Agrupamento)."""
    ag = parte.agrupamento
    juntam = [c.coluna for c in parte.colunas if c.operacao is dp.Operacao.juntar_textos]
    somam = [c.coluna for c in parte.colunas if c.operacao is dp.Operacao.somar]
    minhas = [s for s in saidas if s.parte == indice]
    ordem: dict[int, tuple] = {}
    for s in list(minhas):
        if ag.ordem is None:
            ordem[s.linha] = ()
            continue
        try:
            ordem[s.linha] = _chave_de_ordem(_valor(contextos[s.linha], ag.ordem), ag.formato_ordem)
        except dp.ErroDeValor as erro:
            minhas.remove(s)
            contagem.saem -= 1
            quarentena(s.linha, ag.ordem.coluna, f"a ordem do agrupamento não se lê ({erro})")
    grupos: dict[object, list[Saida]] = {}
    for s in sorted(minhas, key=lambda s: (ordem[s.linha], s.linha)):
        grupos.setdefault(tuple(s.valores[n] for n in ag.colunas_do_grupo), []).append(s)
    juntas = []
    for linhas in grupos.values():
        valores = dict(linhas[0].valores)
        for coluna in juntam:
            textos = [s.valores[coluna] for s in linhas if s.valores.get(coluna)]
            valores[coluna] = "\n".join(textos) if textos else None
        for coluna in somam:  # a soma exata (Decimal) dos números do grupo; nenhum lido, vazio
            numeros = [s.valores[coluna] for s in linhas if s.valores.get(coluna) is not None]
            valores[coluna] = sum(numeros[1:], numeros[0]) if numeros else None
        contagem.agrupadas += len(linhas) - 1
        contagem.saem -= len(linhas)
        vazia = next((c for c in juntam + somam if valores[c] is None and c in obrigatorias), None)
        if vazia:  # o grupo inteiro sem texto: uma linha na quarentena
            quarentena(min(s.linha for s in linhas), vazia, "coluna obrigatória vazia")
            continue
        juntas.append(Saida(indice, min(s.linha for s in linhas), valores))
        contagem.saem += 1
    saidas[:] = [s for s in saidas if s.parte != indice] + juntas


def _ligacoes(contrato: Contrato, resultado: Resultado, declaradas: set[str]) -> None:
    """Linha cuja chave não liga à tabela de onde vem vai para a quarentena.

    Só confere a ligação com tabela que o de-para declara: num pedaço, a
    tabela de um pedaço que ainda não foi pedido não conta como vazia.
    """
    contagens = {(c.tabela, c.parte): c for c in resultado.contagens}
    for tabela in _ordem(contrato):
        for coluna in tabela.colunas:
            if not coluna.liga_a or coluna.liga_a == tabela.nome or coluna.liga_a not in declaradas:
                continue
            existentes = {s.valores.get(coluna.nome) for s in resultado.tabelas.get(coluna.liga_a, [])}
            ficam = []
            for s in resultado.tabelas.get(tabela.nome, []):
                valor = s.valores.get(coluna.nome)
                if valor is None or valor in existentes:
                    ficam.append(s)
                    continue
                lidos = {f"{tabela.nome}.{c.nome}": s.valores[c.nome] for c in tabela.colunas
                         if c.tipo is Tipo.reais and s.valores.get(c.nome) is not None}
                contagem = contagens[(tabela.nome, s.parte)]
                resultado.quarentena.append(LinhaEmQuarentena(
                    tabela.nome, s.parte, contagem.arquivo, s.linha, coluna.nome,
                    f"sem ligação: {coluna.nome} não existe em {coluna.liga_a}", lidos))
                contagem.saem -= 1
                contagem.quarentena += 1
            resultado.tabelas[tabela.nome] = ficam


def aplicar(de_para: dp.DePara, arquivos: dict[str, Arquivo], contrato: Contrato) -> Resultado:
    """Aplica o de-para (já conferido por conferir_referencias) a todas as linhas."""
    resultado = Resultado({}, [], [], {}, {}, [])
    partes: dict[str, list[dp.TabelaDePara]] = {}
    for p in de_para.tabelas:
        partes.setdefault(p.tabela, []).append(p)
    for tabela in _ordem(contrato):
        resultado.tabelas.setdefault(tabela.nome, [])
        for indice, parte in enumerate(partes.get(tabela.nome, []), start=1):
            if parte.situacao is dp.SituacaoTabela.vem_da_base:
                aplicar_parte(tabela, indice, parte, arquivos, contrato, resultado)
    _ligacoes(contrato, resultado, set(partes))
    return resultado
