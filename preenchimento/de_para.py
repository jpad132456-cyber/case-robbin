"""O de-para (D26): o formato da resposta do preenchedor e as operações da lista fechada.

O de-para diz, para cada tabela do contrato interno, de qual arquivo bruto ela
vem (ou que não existe na base), com junções e filtros; e, para cada coluna,
de qual coluna bruta ela vem e com qual operação, ou que "não existe", ou que
"não dá" com as operações que existem.

A IA escolhe; quem lê os valores é o Python, com as operações daqui. A resposta
não tem lugar para valor: todo texto dela é
- uma referência (arquivo, coluna, valor bruto, código de lista), conferida
  contra o perfil e o contrato por `conferir_referencias`;
- uma explicação, que só pessoas leem e o programa nunca aplica;
- ou o código da exceção (codigo_ia.py), que só entra com prova.
Um teste confere essa divisão campo a campo (CAMPOS_DE_TEXTO).

Uma tabela pode aparecer mais de uma vez: cada aparição é uma parte, e as
partes são somadas (por exemplo, dois arquivos com o mesmo tipo de linha).

Uma parte pode mudar a forma das linhas: o agrupamento junta várias linhas
numa (juntar textos, somar), e a separação faz de uma célula com vários
valores várias linhas. Quem junta, soma e separa é o Python.
"""

import hashlib
import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum

from pydantic import BaseModel, ConfigDict

from motor.contrato import Contrato, Coluna, Tipo
from preenchimento.perfil import Perfil


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- A lista fechada ---------------------------------------------------------

class Operacao(str, Enum):
    copiar = "copiar"
    ler_data = "ler_data"
    ler_numero = "ler_numero"  # com separadores e um fator
    traduzir = "traduzir"  # para uma lista fechada do contrato, ou sim/não
    codigo_calculado = "codigo_calculado"  # telefone, conta, sócio, endereço (D26)
    codigo_da_ia = "codigo_da_ia"  # a exceção: expressão escrita pela IA, com prova
    juntar_textos = "juntar_textos"  # numa tabela agrupada: os textos do grupo, em ordem, um por linha
    somar = "somar"  # numa tabela agrupada: a soma dos números do grupo (lidos como em ler_numero)
    ler_cnpj = "ler_cnpj"  # o CNPJ em qualquer forma, ou nas três partes da Receita (D26 revista, item 20)


class FormatoData(str, Enum):
    dd_mm_aaaa = "dd/mm/aaaa"
    dd_mm_aaaa_hifen = "dd-mm-aaaa"
    dd_mm_aaaa_ponto = "dd.mm.aaaa"
    aaaa_mm_dd = "aaaa-mm-dd"
    aaaa_mm_dd_barra = "aaaa/mm/dd"
    aaaammdd = "aaaammdd"
    aaaa_mm_dd_hora = "aaaa-mm-dd hh:mm"  # aceita "T" no lugar do espaço, segundos e fuso
    dd_mm_aaaa_hora = "dd/mm/aaaa hh:mm"  # aceita segundos
    mm_aaaa = "mm/aaaa"  # só para colunas do tipo mês
    aaaa_mm = "aaaa-mm"  # só para colunas do tipo mês


class SeparadorDecimal(str, Enum):
    virgula = ","
    ponto = "."


class SeparadorMilhar(str, Enum):
    nenhum = "nenhum"
    ponto = "."
    virgula = ","
    espaco = "espaço"


class Fator(str, Enum):
    centesimo = "0.01"
    decimo = "0.1"
    um = "1"
    dez = "10"
    cem = "100"
    mil = "1000"


class SituacaoColuna(str, Enum):
    vem_da_base = "vem_da_base"
    nao_existe = "nao_existe"
    nao_da = "nao_da"  # existe, mas nenhuma operação serve e não há código aceito


class SituacaoTabela(str, Enum):
    vem_da_base = "vem_da_base"
    nao_existe = "nao_existe"


class SeparadorDeLista(str, Enum):
    """O que separa os valores de uma célula que traz vários (Separacao)."""

    virgula = ","
    ponto_e_virgula = ";"
    barra_vertical = "|"
    barra = "/"
    espaco = "espaço"


class OperadorFiltro(str, Enum):
    igual = "igual"
    diferente = "diferente"
    em = "em"
    fora_de = "fora_de"
    vazio = "vazio"
    nao_vazio = "nao_vazio"
    # O único que não compara texto: o valor é um número (o corte), lido da coluna com os
    # separadores do filtro. Exceção à regra de que o valor do filtro está no perfil (D26 revista, item 22).
    maior_que = "maior_que"


# --- O formato da resposta -----------------------------------------------------

class Ref(Modelo):
    arquivo: str
    coluna: str


class Traducao(Modelo):
    # Um valor bruto, que precisa estar no perfil. "" é a célula vazia: só vale
    # se o perfil mostra vazios na coluna (por exemplo, sem marca = não cancelada).
    de: str
    para: str  # um código da lista do contrato, ou "sim"/"nao"


class Tentativa(Modelo):
    """Uma operação da lista que o preenchedor tentou antes de escrever código."""

    operacao: Operacao
    formato_data: FormatoData | None
    separador_decimal: SeparadorDecimal | None
    separador_milhar: SeparadorMilhar | None
    fator: Fator | None
    por_que_falhou: str


class Filtro(Modelo):
    """Só as linhas em que a coluna passa no filtro.

    "maior_que" leva um valor só, um número escrito com dígitos e, se houver, ponto
    decimal (1000 ou 1000.50); a coluna é lida como em ler_numero, com
    `separador_decimal` e `separador_milhar`, e a célula vazia ou que não se lê não
    passa. Nos outros operadores, os dois separadores são nulos.
    """

    coluna: Ref
    operador: OperadorFiltro
    valores: list[str]
    separador_decimal: SeparadorDecimal | None
    separador_milhar: SeparadorMilhar | None


class ColunaDePara(Modelo):
    coluna: str
    situacao: SituacaoColuna
    origem: list[Ref]
    operacao: Operacao | None
    formato_data: FormatoData | None
    separador_decimal: SeparadorDecimal | None
    separador_milhar: SeparadorMilhar | None
    fator: Fator | None
    traducao: list[Traducao]
    valores_vazios: list[str]  # valores brutos que querem dizer "vazio" (ex.: um traço)
    codigo: str | None  # só na operação codigo_da_ia
    prova: list[Tentativa]  # só na operação codigo_da_ia
    # Só na operação somar: as linhas que não passam neste filtro somam zero
    # (por exemplo, só a dívida vencida há 30 dias ou mais).
    somar_so_quando: Filtro | None
    explicacao: str | None


class MaisRecente(Modelo):
    """Quando o outro arquivo tem mais de uma linha com a mesma chave, fica a de data mais recente.

    `data_de_la` é a coluna de data do outro arquivo, lida com `formato_de_la`.
    Com `ate_a_data` (uma coluna de data deste lado, como a do pedido, lida com
    `formato_ate`), só contam as linhas de data até ela, inclusive o mesmo dia.
    Linha com data que não se lê não conta. Duas linhas empatadas na data mais
    recente continuam ambíguas (quarentena); nenhuma linha que conte: sem par.
    """

    data_de_la: str
    formato_de_la: FormatoData
    ate_a_data: Ref | None
    formato_ate: FormatoData | None


class Juncao(Modelo):
    """Liga outro arquivo por uma chave de uma ou mais colunas, na mesma ordem dos dois lados.

    Mais de uma coluna quando só a combinação é única do outro lado (por
    exemplo, código do cliente + loja num ERP).

    - `sem_pontuacao`: a chave é comparada só pelas letras e dígitos, sem
      diferença de maiúsculas (um documento com pontuação de um lado e sem do
      outro; vale também para o CNPJ com letras, de 2026).
    - `emendar_colunas`: as colunas da chave de cada lado são emendadas num
      valor só, na ordem, antes de comparar; os dois lados podem ter números
      diferentes de colunas (o CNPJ em três colunas de um lado e em uma do outro).
    - `so_linhas_com_par`: a linha que não acha par do outro lado fica fora da
      tabela, contada à parte (por exemplo, o bureau de lojistas que não têm
      pedido nesta base).
    - `filtros`: só as linhas do outro arquivo que passam neles entram na
      junção (por exemplo, sem as linhas apagadas de um ERP). Olham só colunas
      do outro arquivo.
    - `mais_recente`: fica a linha de data mais recente do outro lado (até a
      data deste lado, se dada), em vez de a linha ir para a quarentena por
      ter mais de uma (MaisRecente).
    Chave com uma parte vazia (ou, sem pontuação, sem letra nem dígito) não acha par.
    """

    arquivo: str
    chave_daqui: list[Ref]
    chave_de_la: list[str]
    sem_pontuacao: bool
    emendar_colunas: bool
    so_linhas_com_par: bool
    filtros: list[Filtro]
    mais_recente: MaisRecente | None


class Separacao(Modelo):
    """Uma célula que traz vários valores vira uma linha por valor (como os CNAEs secundários "a,b").

    Feita depois das junções e antes dos filtros: os filtros já veem cada
    valor separado. Pedaço vazio não vira linha; célula vazia fica uma linha
    só, com a coluna vazia.
    """

    coluna: Ref
    separador: SeparadorDeLista



class Agrupamento(Modelo):
    """Várias linhas da base viram uma só no formato interno (como as mensagens de um pedido).

    As linhas com os mesmos valores em `colunas_do_grupo` (colunas do formato
    interno, lidas como as outras; por exemplo, o pedido, ou o pedido e o mês)
    viram uma linha. As colunas "juntar_textos" juntam os textos do grupo, em
    ordem, um por linha; as colunas "somar" somam os números do grupo. A ordem
    é a da coluna `ordem` (uma data, lida com `formato_ordem`); sem ela, a do
    arquivo.
    """

    colunas_do_grupo: list[str]
    ordem: Ref | None
    formato_ordem: FormatoData | None


class TabelaDePara(Modelo):
    tabela: str
    situacao: SituacaoTabela
    arquivo: str | None
    juncoes: list[Juncao]
    separar: Separacao | None  # uma célula com vários valores vira várias linhas
    filtros: list[Filtro]
    agrupamento: Agrupamento | None
    colunas: list[ColunaDePara]
    explicacao: str | None


class DePara(Modelo):
    tabelas: list[TabelaDePara]
    observacoes: str


# Todo campo de texto da resposta, pelo caminho no esquema, e o que ele é.
# Um teste confere que não existe outro: assim a resposta não tem onde
# escrever um valor que o Python aplicaria sem conferir.
CAMPOS_DE_TEXTO = {
    "referencia": {
        "tabelas[].tabela", "tabelas[].arquivo",
        "tabelas[].juncoes[].arquivo", "tabelas[].juncoes[].chave_daqui[].arquivo",
        "tabelas[].juncoes[].chave_daqui[].coluna", "tabelas[].juncoes[].chave_de_la[]",
        "tabelas[].juncoes[].filtros[].coluna.arquivo", "tabelas[].juncoes[].filtros[].coluna.coluna",
        "tabelas[].juncoes[].filtros[].valores[]", "tabelas[].juncoes[].mais_recente.data_de_la",
        "tabelas[].juncoes[].mais_recente.ate_a_data.arquivo", "tabelas[].juncoes[].mais_recente.ate_a_data.coluna",
        "tabelas[].separar.coluna.arquivo", "tabelas[].separar.coluna.coluna",
        "tabelas[].filtros[].coluna.arquivo", "tabelas[].filtros[].coluna.coluna",
        "tabelas[].filtros[].valores[]",
        "tabelas[].agrupamento.colunas_do_grupo[]", "tabelas[].agrupamento.ordem.arquivo",
        "tabelas[].agrupamento.ordem.coluna",
        "tabelas[].colunas[].coluna", "tabelas[].colunas[].origem[].arquivo",
        "tabelas[].colunas[].origem[].coluna", "tabelas[].colunas[].traducao[].de",
        "tabelas[].colunas[].traducao[].para", "tabelas[].colunas[].valores_vazios[]",
        "tabelas[].colunas[].somar_so_quando.coluna.arquivo", "tabelas[].colunas[].somar_so_quando.coluna.coluna",
        "tabelas[].colunas[].somar_so_quando.valores[]",
    },
    "explicacao": {
        "observacoes", "tabelas[].explicacao", "tabelas[].colunas[].explicacao",
        "tabelas[].colunas[].prova[].por_que_falhou",
    },
    "codigo": {"tabelas[].colunas[].codigo"},
}


# --- As operações -------------------------------------------------------------

class ErroDeValor(Exception):
    """Um valor bruto que a operação não consegue ler."""


_PADROES_DE_DATA = {
    FormatoData.dd_mm_aaaa: (r"(\d{2})/(\d{2})/(\d{4})", "dma"),
    FormatoData.dd_mm_aaaa_hifen: (r"(\d{2})-(\d{2})-(\d{4})", "dma"),
    FormatoData.dd_mm_aaaa_ponto: (r"(\d{2})\.(\d{2})\.(\d{4})", "dma"),
    FormatoData.aaaa_mm_dd: (r"(\d{4})-(\d{2})-(\d{2})", "amd"),
    FormatoData.aaaa_mm_dd_barra: (r"(\d{4})/(\d{2})/(\d{2})", "amd"),
    FormatoData.aaaammdd: (r"(\d{4})(\d{2})(\d{2})", "amd"),
    FormatoData.aaaa_mm_dd_hora: (r"(\d{4})-(\d{2})-(\d{2})[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?", "amd"),
    FormatoData.dd_mm_aaaa_hora: (r"(\d{2})/(\d{2})/(\d{4}) \d{2}:\d{2}(?::\d{2})?", "dma"),
    FormatoData.mm_aaaa: (r"(\d{2})/(\d{4})", "ma"),
    FormatoData.aaaa_mm: (r"(\d{4})-(\d{2})", "am"),
}
FORMATOS_DE_MES = {FormatoData.mm_aaaa, FormatoData.aaaa_mm}


def ler_data(texto: str, formato: FormatoData, tipo: Tipo) -> str:
    """Data no formato do contrato: AAAA-MM-DD (data) ou AAAA-MM (mês)."""
    padrao, ordem = _PADROES_DE_DATA[formato]
    achado = re.fullmatch(padrao, texto.strip())
    if not achado:
        raise ErroDeValor(f"data fora do formato {formato.value}")
    partes = dict(zip(ordem, (int(g) for g in achado.groups()[: len(ordem)])))
    dia = partes.get("d", 1)
    try:
        lida = date(partes["a"], partes["m"], dia)
    except ValueError as erro:
        raise ErroDeValor(f"data impossível ({erro})") from None
    if tipo is Tipo.mes:
        return f"{lida.year:04d}-{lida.month:02d}"
    if formato in FORMATOS_DE_MES:
        raise ErroDeValor("formato de mês numa coluna de data")
    return lida.isoformat()


def ler_numero(texto: str, decimal: SeparadorDecimal, milhar: SeparadorMilhar, fator: Fator) -> Decimal:
    """Número exato (Decimal). Ignora "R$" e espaços nas pontas; confere o agrupamento do milhar."""
    valor = texto.strip()
    if valor.startswith("R$"):
        valor = valor[2:].strip()
    sinal = ""
    if valor.startswith("-"):
        sinal, valor = "-", valor[1:].strip()
    sep_milhar = {SeparadorMilhar.nenhum: None, SeparadorMilhar.ponto: ".",
                  SeparadorMilhar.virgula: ",", SeparadorMilhar.espaco: " "}[milhar]
    if sep_milhar == decimal.value:
        raise ErroDeValor("separador de milhar igual ao decimal")
    inteiro, _, fracao = valor.partition(decimal.value)
    if decimal.value in fracao:
        raise ErroDeValor("mais de um separador decimal")
    if sep_milhar and sep_milhar in inteiro:
        if not re.fullmatch(r"\d{1,3}(" + re.escape(sep_milhar) + r"\d{3})+", inteiro):
            raise ErroDeValor("agrupamento de milhar inválido")
        inteiro = inteiro.replace(sep_milhar, "")
    if not re.fullmatch(r"\d+", inteiro) or (fracao and not re.fullmatch(r"\d+", fracao)):
        raise ErroDeValor("não é um número no formato escolhido")
    try:
        numero = Decimal(f"{sinal}{inteiro}.{fracao}" if fracao else f"{sinal}{inteiro}")
    except InvalidOperation:
        raise ErroDeValor("não é um número") from None
    return numero * Decimal(fator.value)


_CNPJ = re.compile(r"[0-9A-Z]{12}[0-9]{2}")  # 12 letras ou dígitos e os 2 dígitos verificadores
PARTES_DO_CNPJ = (8, 4, 2)  # básico, ordem e dígito, como a Receita divide


def ler_cnpj(textos: list[str]) -> str:
    """O CNPJ no formato interno: 14 caracteres, letras e dígitos, em maiúsculas (D26 revista, item 20).

    Com uma coluna, tira a pontuação; se o valor só tem dígitos e perdeu um ou dois zeros à
    esquerda (12 ou 13 dígitos, como num número inteiro), completa. Com três colunas (básico,
    ordem e dígito), completa cada parte só de dígitos (8, 4 e 2) e junta. O que não vira
    um CNPJ vai para a quarentena com o motivo. Os dígitos verificadores não são conferidos.
    """
    partes = [re.sub(r"[^0-9A-Za-z]", "", t).upper() for t in textos]
    if len(partes) == 1:
        valor = partes[0]
        if valor.isdigit() and 12 <= len(valor) < 14:
            valor = valor.zfill(14)
    elif len(partes) == len(PARTES_DO_CNPJ):
        if not all(partes):
            raise ErroDeValor("CNPJ com uma das três partes vazia")
        valor = "".join(p.zfill(n) if p.isdigit() else p for p, n in zip(partes, PARTES_DO_CNPJ))
    else:
        raise ErroDeValor("ler_cnpj usa uma coluna, ou as três partes da Receita")
    if not _CNPJ.fullmatch(valor):
        raise ErroDeValor("não é um CNPJ (14 letras e dígitos, os dois últimos dígitos)")
    return valor


def traduzir(texto: str, mapa: dict[str, str]) -> str:
    if texto not in mapa:
        raise ErroDeValor("valor sem tradução no de-para")
    return mapa[texto]


def _normalizar_para_codigo(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


# Ligações com normalização própria (D26 revista em 2026-12-08, item 16), pelo nome da coluna.
TELEFONE = "telefone_ref"
CONTA = "conta_ref"
ENDERECO = "endereco_entrega_ref"  # só pelo CEP (D26 revista, item 21)
DDI_DO_BRASIL = "55"


def _normalizar_telefone(partes: list[str]) -> str:
    """Só os dígitos, de todas as colunas emendadas (o DDD pode vir numa coluna à parte), sem zeros à
    esquerda e sem o 55 do país: "+55 (16) 99999-0000", "016 99999 0000" e "16" + "999990000" dão o mesmo."""
    digitos = "".join(re.sub(r"\D", "", p) for p in partes).lstrip("0")
    if len(digitos) in (12, 13) and digitos.startswith(DDI_DO_BRASIL):
        digitos = digitos[len(DDI_DO_BRASIL):]
    return digitos


def _normalizar_cep(partes: list[str]) -> str:
    """O CEP com 8 dígitos: "01310-100", "01310100" e o número 1310100 dão o mesmo."""
    digitos = "".join(re.sub(r"\D", "", p) for p in partes)
    if not digitos:
        return ""
    if len(digitos) == 7:  # perdeu o zero à esquerda (lido como número)
        digitos = digitos.zfill(8)
    if len(digitos) != 8:
        raise ErroDeValor("CEP fora do formato (8 dígitos)")
    return digitos


def codigo_calculado(textos: list[str], coluna: str) -> str | None:
    """Código de uma ligação (D26): o mesmo valor dá o mesmo código.

    O valor bruto é normalizado (sem acento, espaço nem pontuação, em minúsculas),
    para "(11) 2345-6789" e "1123456789" darem o mesmo código. No telefone, valem
    só os dígitos, emendados e sem o 55 do país; na conta, cada parte (banco,
    agência, número, dígito) perde os zeros à esquerda; no endereço de entrega,
    vale só o CEP, com 8 dígitos (a rua e o número vêm escritos de jeitos
    diferentes em cada arquivo e nunca bateriam). O nome da coluna entra
    no cálculo, para um telefone e uma conta com os mesmos dígitos não se
    confundirem. O valor bruto nunca sai daqui.
    """
    partes = [_normalizar_para_codigo(t) for t in textos]
    if coluna == TELEFONE:
        normalizado = _normalizar_telefone(partes)
    elif coluna == CONTA:
        normalizado = "|".join(p.lstrip("0") for p in partes)
    elif coluna == ENDERECO:
        normalizado = _normalizar_cep(partes)
    else:
        normalizado = "|".join(partes)
    if not normalizado.strip("|"):
        return None
    return hashlib.sha256(f"{coluna}:{normalizado}".encode("utf-8")).hexdigest()[:16]


def converter(valor, coluna: Coluna, contrato: Contrato):
    """Leva o resultado de uma expressão da IA ao tipo do contrato, ou recusa."""
    if valor is None or valor == "":
        return None
    tipo = coluna.tipo
    if tipo in (Tipo.reais, Tipo.percentual, Tipo.inteiro):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ErroDeValor(f"a expressão devolveu {type(valor).__name__}, e a coluna é {tipo.value}")
        numero = Decimal(str(valor))
        if tipo is Tipo.inteiro:
            if numero != numero.to_integral_value():
                raise ErroDeValor("a coluna é inteira")
            return int(numero)
        return numero
    if tipo in (Tipo.data, Tipo.mes):
        formato = FormatoData.aaaa_mm_dd if tipo is Tipo.data else FormatoData.aaaa_mm
        return ler_data(str(valor), formato, tipo)
    if tipo is Tipo.sim_ou_nao:
        if not isinstance(valor, bool):
            raise ErroDeValor("a coluna é sim ou não")
        return valor
    if tipo is Tipo.lista:
        codigos = {v.codigo for v in contrato.listas[coluna.lista]}
        if valor not in codigos:
            raise ErroDeValor("código fora da lista")
        return valor
    if not isinstance(valor, str):
        raise ErroDeValor(f"a coluna é {tipo.value}")
    return valor.strip()


# --- O que cada tipo aceita --------------------------------------------------

OPERACOES_DO_TIPO = {
    Tipo.codigo: {Operacao.copiar, Operacao.ler_cnpj, Operacao.codigo_da_ia},
    Tipo.texto: {Operacao.copiar, Operacao.codigo_da_ia, Operacao.juntar_textos},
    Tipo.inteiro: {Operacao.ler_numero, Operacao.codigo_da_ia, Operacao.somar},
    Tipo.reais: {Operacao.ler_numero, Operacao.codigo_da_ia, Operacao.somar},
    Tipo.percentual: {Operacao.ler_numero, Operacao.codigo_da_ia},
    Tipo.data: {Operacao.ler_data, Operacao.codigo_da_ia},
    Tipo.mes: {Operacao.ler_data, Operacao.codigo_da_ia},
    Tipo.sim_ou_nao: {Operacao.traduzir, Operacao.codigo_da_ia},
    Tipo.lista: {Operacao.traduzir, Operacao.codigo_da_ia},
}

PARAMETROS = ("formato_data", "separador_decimal", "separador_milhar", "fator")
PARAMETROS_DA_OPERACAO = {
    Operacao.ler_data: {"formato_data"},
    Operacao.ler_numero: {"separador_decimal", "separador_milhar", "fator"},
    Operacao.somar: {"separador_decimal", "separador_milhar", "fator"},
}
JUNTAM_O_GRUPO = (Operacao.juntar_textos, Operacao.somar)  # só existem numa tabela agrupada
SIM_OU_NAO = {"sim": True, "nao": False}


def e_ligacao_calculada(nome_completo: str, contrato: Contrato) -> bool:
    """A coluna é um código calculado, ou liga a um (o mesmo cálculo dos dois lados)."""
    colunas = contrato.colunas()
    coluna = colunas[nome_completo]
    if coluna.codigo_calculado:
        return True
    if coluna.liga_a:
        alvo = colunas.get(f"{coluna.liga_a}.{coluna.nome}")
        return bool(alvo and alvo.codigo_calculado)
    return False


def codigos_aceitos(coluna: Coluna, contrato: Contrato) -> set[str]:
    if coluna.tipo is Tipo.sim_ou_nao:
        return set(SIM_OU_NAO)
    return {v.codigo for v in contrato.listas[coluna.lista]}


def ler(valores: list[str], c: ColunaDePara, coluna: Coluna, nome_completo: str, contrato: Contrato):
    """Aplica a operação de uma coluna aos valores brutos de uma linha (um por origem)."""
    op = c.operacao
    if op is Operacao.traduzir and len(valores) == 1 and valores[0].strip() == "":
        vazio = next((t.para for t in c.traducao if t.de == ""), None)
        if vazio is not None:  # a célula vazia tem tradução própria (só se o perfil mostra vazios)
            return SIM_OU_NAO[vazio] if coluna.tipo is Tipo.sim_ou_nao else vazio
    if all(v.strip() == "" or v in c.valores_vazios for v in valores):
        return None
    if op is Operacao.codigo_calculado:
        # Só o nome da coluna, sem a tabela: o mesmo sócio (pessoa_ref) tem o
        # mesmo código em socios, empresas_dos_socios e bureau_socios.
        return codigo_calculado(valores, nome_completo.split(".")[-1])
    if op is Operacao.ler_cnpj:
        return ler_cnpj(valores)
    texto = valores[0]
    if op in (Operacao.copiar, Operacao.juntar_textos):  # juntar_textos lê como copiar; o grupo junta depois
        return texto.strip()
    if op is Operacao.ler_data:
        return ler_data(texto, c.formato_data, coluna.tipo)
    if op in (Operacao.ler_numero, Operacao.somar):  # somar lê cada linha; o grupo soma depois
        numero = ler_numero(texto, c.separador_decimal, c.separador_milhar, c.fator)
        if coluna.tipo is Tipo.inteiro:
            if numero != numero.to_integral_value():
                raise ErroDeValor("a coluna é inteira")
            return int(numero)
        return numero
    if op is Operacao.traduzir:
        codigo = traduzir(texto, {t.de: t.para for t in c.traducao})
        return SIM_OU_NAO[codigo] if coluna.tipo is Tipo.sim_ou_nao else codigo
    raise ValueError(f"operação sem leitura por linha: {op}")


# --- A conferência das referências -------------------------------------------

def _valores_listados(perfil: Perfil, ref: Ref) -> tuple[set[str], bool]:
    arquivo = perfil.arquivo(ref.arquivo)
    coluna = arquivo.coluna(ref.coluna) if arquivo else None
    if coluna is None or coluna.so_o_formato:  # formato não é valor: nada a citar
        return set(), False
    return set(coluna.valores), coluna.todos_os_valores


def _conferir_ref(ref: Ref, permitidos: set[str], perfil: Perfil, onde: str, erros: list[str]) -> bool:
    if ref.arquivo not in permitidos:
        erros.append(f"{onde}: o arquivo {ref.arquivo!r} não é o da tabela nem de uma junção dela")
        return False
    arquivo = perfil.arquivo(ref.arquivo)
    if arquivo is None or arquivo.coluna(ref.coluna) is None:
        erros.append(f"{onde}: a coluna {ref.coluna!r} não existe em {ref.arquivo!r}")
        return False
    return True


CORTE = re.compile(r"\d+(\.\d+)?")  # o valor do maior_que: dígitos e, se houver, ponto decimal


def le_como_numero(info, decimal: SeparadorDecimal, milhar: SeparadorMilhar) -> bool:
    """O perfil diz que os separadores dados leem todos os valores da coluna ("lê como")?"""
    if "número só com dígitos" in info.le_como:
        return True
    prefixo = f"número decimal '{decimal.value}' (milhar: "
    rotulo = milhar.value if len(milhar.value) > 1 else f"'{milhar.value}'"
    return any(e.startswith(prefixo) and rotulo in e[len(prefixo):-1].split(", ") for e in info.le_como)


def _conferir_maior_que(f: Filtro, perfil: Perfil, onde: str, erros: list[str]) -> None:
    if len(f.valores) != 1:
        erros.append(f"{onde}: filtro maior_que leva um valor só")
    elif not CORTE.fullmatch(f.valores[0]):
        erros.append(f"{onde}: o valor do filtro maior_que precisa ser um número com dígitos e ponto decimal "
                     f"(como 1000 ou 1000.50), não {f.valores[0]!r}")
    if f.separador_decimal is None or f.separador_milhar is None:
        erros.append(f"{onde}: filtro maior_que precisa dos dois separadores, para ler a coluna como número")
        return
    info = perfil.arquivo(f.coluna.arquivo).coluna(f.coluna.coluna)
    if not le_como_numero(info, f.separador_decimal, f.separador_milhar):
        erros.append(f"{onde}: os separadores do filtro maior_que não leem todos os valores de "
                     f"{f.coluna.coluna!r} (veja o \"lê como\" do perfil)")


def _conferir_filtro(f: Filtro, permitidos: set[str], perfil: Perfil, onde: str, erros: list[str]) -> None:
    if not _conferir_ref(f.coluna, permitidos, perfil, onde, erros):
        return
    if f.operador is OperadorFiltro.maior_que:
        _conferir_maior_que(f, perfil, onde, erros)
        return
    if f.separador_decimal is not None or f.separador_milhar is not None:
        erros.append(f"{onde}: só o filtro maior_que leva separadores")
    sem_valor = f.operador in (OperadorFiltro.vazio, OperadorFiltro.nao_vazio)
    um_valor = f.operador in (OperadorFiltro.igual, OperadorFiltro.diferente)
    if sem_valor and f.valores:
        erros.append(f"{onde}: filtro {f.operador.value} não leva valores")
    if not sem_valor and not f.valores:
        erros.append(f"{onde}: filtro {f.operador.value} sem valores")
    if um_valor and len(f.valores) > 1:
        erros.append(f"{onde}: filtro {f.operador.value} leva um valor só")
    listados, _ = _valores_listados(perfil, f.coluna)
    for v in f.valores:
        if v not in listados:
            erros.append(f"{onde}: o valor de filtro {v!r} não está entre os valores do perfil")


def _conferir_coluna(c: ColunaDePara, coluna: Coluna, nome: str, permitidos: set[str], perfil: Perfil,
                     contrato: Contrato, erros: list[str], sem_par_possivel: frozenset[str] = frozenset()) -> None:
    """`sem_par_possivel`: os arquivos ligados por uma junção em que a linha sem par segue (com as colunas vazias)."""
    onde = nome
    usados = {p for p in PARAMETROS if getattr(c, p) is not None}
    if c.situacao is not SituacaoColuna.vem_da_base:
        if c.origem or c.operacao or usados or c.traducao or c.valores_vazios or c.codigo or c.prova \
                or c.somar_so_quando:
            erros.append(f"{onde}: coluna '{c.situacao.value}' não pode ter origem, operação nem parâmetro")
        return
    if not c.origem:
        erros.append(f"{onde}: vem da base, mas sem origem")
        return
    if c.operacao is None:
        erros.append(f"{onde}: vem da base, mas sem operação")
        return
    refs_ok = all(_conferir_ref(r, permitidos, perfil, onde, erros) for r in c.origem)
    calculada = e_ligacao_calculada(nome, contrato)
    if calculada and c.operacao is not Operacao.codigo_calculado:
        erros.append(f"{onde}: ligação (telefone, conta, sócio, endereço) só entra como código calculado (D26)")
        return
    if c.operacao is Operacao.codigo_calculado and not calculada:
        erros.append(f"{onde}: código calculado só vale para as colunas de ligação do contrato")
        return
    if not calculada and c.operacao not in OPERACOES_DO_TIPO[coluna.tipo]:
        erros.append(f"{onde}: a operação {c.operacao.value} não serve para o tipo {coluna.tipo.value}")
        return
    if c.operacao is Operacao.ler_cnpj and len(c.origem) not in (1, len(PARTES_DO_CNPJ)):
        erros.append(f"{onde}: ler_cnpj usa uma coluna, ou as três partes da Receita (básico, ordem e dígito)")
    elif len(c.origem) > 1 and c.operacao not in (Operacao.codigo_calculado, Operacao.codigo_da_ia,
                                                    Operacao.ler_cnpj):
        erros.append(f"{onde}: só código calculado, ler_cnpj e código da IA usam mais de uma coluna de origem")
    if calculada and nome.split(".")[-1] == ENDERECO and len(c.origem) != 1:
        erros.append(f"{onde}: o endereço de entrega entra só pelo CEP: uma coluna de origem (D26 revista, item 21)")
    esperados = PARAMETROS_DA_OPERACAO.get(c.operacao, set())
    if usados != esperados:
        erros.append(f"{onde}: a operação {c.operacao.value} usa os parâmetros {sorted(esperados) or 'nenhum'}, "
                     f"e vieram {sorted(usados) or 'nenhum'}")
    if c.operacao is Operacao.ler_data and c.formato_data in FORMATOS_DE_MES and coluna.tipo is not Tipo.mes:
        erros.append(f"{onde}: formato de mês numa coluna de data")
    if (c.operacao is Operacao.codigo_da_ia) != (c.codigo is not None):
        erros.append(f"{onde}: o código só existe na operação codigo_da_ia, e ela precisa dele")
    if (c.operacao is Operacao.codigo_da_ia) != bool(c.prova):
        erros.append(f"{onde}: a prova só existe na operação codigo_da_ia, e ela precisa dela")
    if c.somar_so_quando is not None:
        if c.operacao is not Operacao.somar:
            erros.append(f"{onde}: somar_so_quando só existe na operação somar")
        else:
            _conferir_filtro(c.somar_so_quando, permitidos, perfil, onde, erros)
    if not refs_ok:
        return
    listados, todos = _valores_listados(perfil, c.origem[0])
    if c.operacao is Operacao.traduzir:
        if not c.traducao:
            erros.append(f"{onde}: traduzir sem tradução")
        if not todos:
            erros.append(f"{onde}: a coluna tem valores demais para traduzir um a um; use a exceção do código")
        aceitos = codigos_aceitos(coluna, contrato)
        des = [t.de for t in c.traducao]
        if len(des) != len(set(des)):
            erros.append(f"{onde}: valor bruto traduzido duas vezes")
        for t in c.traducao:
            if t.de == "":
                perfil_da_coluna = perfil.arquivo(c.origem[0].arquivo).coluna(c.origem[0].coluna)
                if not perfil_da_coluna.vazios and c.origem[0].arquivo not in sem_par_possivel:
                    erros.append(f"{onde}: tradução do vazio, e a coluna não fica vazia: o perfil não mostra "
                                 "vazios nela, e ela não vem de uma junção em que a linha sem par segue")
                if "" in c.valores_vazios:
                    erros.append(f"{onde}: o vazio não pode ser traduzido e, ao mesmo tempo, valor vazio")
            elif todos and t.de not in listados:
                erros.append(f"{onde}: o valor bruto {t.de!r} não está no perfil")
            if t.para not in aceitos:
                erros.append(f"{onde}: {t.para!r} não está na lista do contrato")
    elif c.traducao:
        erros.append(f"{onde}: tradução só na operação traduzir")
    if c.valores_vazios:
        if len(c.origem) > 1:
            erros.append(f"{onde}: valores vazios só com uma coluna de origem")
        for v in c.valores_vazios:
            if v not in listados:
                erros.append(f"{onde}: o valor vazio {v!r} não está entre os valores do perfil")


def conferir_referencias(de_para: DePara, perfil: Perfil, contrato: Contrato,
                         tabelas: list[str] | None = None) -> list[str]:
    """Tudo o que o de-para cita existe? Devolve a lista de erros (vazia: passou).

    Com `tabelas`, confere um pedaço do de-para: só essas tabelas, todas elas.
    """
    erros: list[str] = []
    por_nome = {t.nome: t for t in contrato.tabelas if tabelas is None or t.nome in tabelas}
    vistas: dict[str, list[TabelaDePara]] = {}
    for parte in de_para.tabelas:
        if parte.tabela not in por_nome:
            erros.append(f"tabela {parte.tabela!r} não existe no contrato" if tabelas is None
                         else f"tabela {parte.tabela!r} não é deste pedaço (só {', '.join(tabelas)})")
            continue
        vistas.setdefault(parte.tabela, []).append(parte)
    for nome in por_nome:
        partes = vistas.get(nome, [])
        if not partes:
            erros.append(f"{nome}: a tabela não aparece no de-para (diga de onde vem ou que não existe)")
        elif any(p.situacao is SituacaoTabela.nao_existe for p in partes) and len(partes) > 1:
            erros.append(f"{nome}: 'não existe' e, ao mesmo tempo, com partes")
    for parte in de_para.tabelas:
        tabela = por_nome.get(parte.tabela)
        if tabela is None:
            continue
        onde = parte.tabela
        if parte.situacao is SituacaoTabela.nao_existe:
            if parte.arquivo or parte.juncoes or parte.filtros or parte.colunas or parte.agrupamento \
                    or parte.separar:
                erros.append(f"{onde}: tabela que não existe não tem arquivo, junção, separação, filtro, "
                             "agrupamento nem colunas")
            continue
        if parte.arquivo is None or perfil.arquivo(parte.arquivo) is None:
            erros.append(f"{onde}: o arquivo {parte.arquivo!r} não existe no conjunto")
            continue
        permitidos = {parte.arquivo}
        sem_par_possivel = set()
        for j in parte.juncoes:
            if perfil.arquivo(j.arquivo) is None or j.arquivo in permitidos:
                erros.append(f"{onde}: junção com {j.arquivo!r}, que não existe ou já está na tabela")
                continue
            if not j.chave_daqui or not j.chave_de_la:
                erros.append(f"{onde}: a junção com {j.arquivo!r} precisa de ao menos uma coluna de chave "
                             "dos dois lados")
            elif len(j.chave_daqui) != len(j.chave_de_la) and not j.emendar_colunas:
                erros.append(f"{onde}: a junção com {j.arquivo!r} precisa do mesmo número de colunas de chave "
                             "dos dois lados (ou emendar_colunas, para comparar as colunas emendadas)")
            # a chave sai do arquivo da tabela ou de um já ligado antes (junção em cadeia, na ordem da lista)
            for ref in j.chave_daqui:
                if ref.arquivo not in permitidos:
                    erros.append(f"{onde}: a chave da junção precisa estar no arquivo da tabela ou num já ligado "
                                 "antes")
                else:
                    _conferir_ref(ref, permitidos, perfil, onde, erros)
            for coluna_de_la in j.chave_de_la:
                if perfil.arquivo(j.arquivo).coluna(coluna_de_la) is None:
                    erros.append(f"{onde}: a coluna {coluna_de_la!r} não existe em {j.arquivo!r}")
            if j.mais_recente is not None:
                mr = j.mais_recente
                if perfil.arquivo(j.arquivo).coluna(mr.data_de_la) is None:
                    erros.append(f"{onde}: a coluna de data {mr.data_de_la!r} não existe em {j.arquivo!r}")
                if (mr.ate_a_data is None) != (mr.formato_ate is None):
                    erros.append(f"{onde}: 'ate_a_data' precisa da coluna e do formato, ou de nenhum")
                elif mr.ate_a_data is not None:
                    _conferir_ref(mr.ate_a_data, permitidos, perfil, f"{onde} (mais recente até a data)", erros)
                if mr.formato_de_la in FORMATOS_DE_MES or mr.formato_ate in FORMATOS_DE_MES:
                    erros.append(f"{onde}: a data mais recente é uma data, não um mês")
            for f in j.filtros:  # filtram o outro arquivo antes da junção: só colunas dele
                if f.coluna.arquivo != j.arquivo:
                    erros.append(f"{onde}: o filtro da junção com {j.arquivo!r} só olha colunas de {j.arquivo!r}")
                else:
                    _conferir_filtro(f, {j.arquivo}, perfil, f"{onde} (junção com {j.arquivo})", erros)
            permitidos.add(j.arquivo)
            if not j.so_linhas_com_par:
                sem_par_possivel.add(j.arquivo)
        if parte.separar is not None:
            _conferir_ref(parte.separar.coluna, permitidos, perfil, f"{onde} (separar)", erros)
            if parte.agrupamento is not None:
                erros.append(f"{onde}: separar e agrupar na mesma parte não: use partes diferentes")
        for f in parte.filtros:
            _conferir_filtro(f, permitidos, perfil, onde, erros)
        colunas = {c.nome: c for c in tabela.colunas}
        nomes = [c.coluna for c in parte.colunas]
        for n in sorted(set(nomes)):
            if nomes.count(n) > 1:
                erros.append(f"{onde}.{n}: coluna repetida no de-para")
        for n in sorted(set(colunas) - set(nomes)):
            erros.append(f"{onde}.{n}: a coluna não aparece no de-para (diga de onde vem ou que não existe)")
        for c in parte.colunas:
            if c.coluna not in colunas:
                erros.append(f"{onde}.{c.coluna}: a coluna não existe no contrato")
                continue
            _conferir_coluna(c, colunas[c.coluna], f"{onde}.{c.coluna}", permitidos, perfil, contrato, erros,
                             frozenset(sem_par_possivel))
        _conferir_agrupamento(parte, permitidos, perfil, onde, erros)
    return erros


def _conferir_agrupamento(parte: TabelaDePara, permitidos: set[str], perfil: Perfil, onde: str,
                          erros: list[str]) -> None:
    """Numa tabela agrupada, cada coluna é do grupo, junta textos ou soma; fora dela, ninguém junta nem soma."""
    ag = parte.agrupamento
    juntam = [c for c in parte.colunas if c.operacao in JUNTAM_O_GRUPO]
    if ag is None:
        for c in juntam:
            erros.append(f"{onde}.{c.coluna}: {c.operacao.value} só existe numa tabela com agrupamento")
        return
    if not ag.colunas_do_grupo or len(set(ag.colunas_do_grupo)) != len(ag.colunas_do_grupo):
        erros.append(f"{onde}: o agrupamento precisa de ao menos uma coluna do grupo, sem repetir")
    for nome in ag.colunas_do_grupo:
        do_grupo = next((c for c in parte.colunas if c.coluna == nome), None)
        if do_grupo is None or do_grupo.situacao is not SituacaoColuna.vem_da_base:
            erros.append(f"{onde}: a coluna do grupo {nome!r} precisa vir da base nesta tabela")
        elif do_grupo.operacao in JUNTAM_O_GRUPO:
            erros.append(f"{onde}: a coluna do grupo {nome!r} não junta textos nem soma")
    for c in parte.colunas:
        if c.coluna not in ag.colunas_do_grupo and c.situacao is SituacaoColuna.vem_da_base \
                and c.operacao not in JUNTAM_O_GRUPO:
            erros.append(f"{onde}.{c.coluna}: numa tabela agrupada, a coluna é do grupo, junta textos ou soma")
    for c in juntam:
        if len(c.origem) != 1:
            erros.append(f"{onde}.{c.coluna}: {c.operacao.value} usa uma coluna de origem")
    if (ag.ordem is None) != (ag.formato_ordem is None):
        erros.append(f"{onde}: a ordem do agrupamento precisa da coluna e do formato, ou de nenhum")
    elif ag.ordem is not None:
        _conferir_ref(ag.ordem, permitidos, perfil, onde, erros)
        if ag.formato_ordem in FORMATOS_DE_MES:
            erros.append(f"{onde}: a ordem do agrupamento é uma data, não um mês")
