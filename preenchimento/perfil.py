"""O perfil bruto da base: o que existe em cada arquivo, sem IA (D26).

Para cada CSV do conjunto: nome, impressão digital, codificação, separador e
número de linhas. Para cada coluna: quantos vazios, quantos valores distintos,
os valores (todos, numa coluna de categoria; senão uma amostra) e os formatos
encontrados (padrões de data e de número).

Coluna de categoria é a que tem até LIMITE_DE_DISTINTOS valores distintos e
pouca variedade: até POUCOS_SEMPRE valores, ou cada valor repetido em média
REPETICAO_MINIMA vezes ou mais. Coluna só de datas e números só é categoria
até POUCOS_NUMEROS valores (um código de situação, por exemplo): datas e
quantias não se traduzem. É na categoria que o de-para traduz e filtra.

Nas outras colunas (nome, CPF, CNPJ, endereço, telefone, texto livre), a
amostra mostra só o FORMATO de cada valor: letra vira "a" ou "A", dígito vira
"9" ("123.456.789-00" → "999.999.999-99"). Datas e números curtos ficam como
estão, porque o preenchedor precisa ver como estão escritos. Coluna com algum
documento (parece_documento: 8 dígitos ou mais, ou CPF e CNPJ escritos com a
pontuação) nunca é categoria, por poucos valores que tenha. Assim nenhum dado
que identifique alguém vai à IA, e o filtro de segurança do provedor não
confunde a preparação com coleta de dados pessoais (D26 revista, item 8).

A exceção é a lista do dono dos dados (D26 revista em 2026-12-08): as colunas
que a configuração do ambiente manda mostrar inteiras (`perfil.mostrar_inteiras`,
como as descrições de produto) mostram os valores de verdade, todos até
LIMITE_DA_LISTA_DO_DONO. Coluna da lista com CPF ou CNPJ escrito é recusada.

É o que o preenchedor lê para montar o de-para, e é contra o perfil que o
Python confere cada referência do de-para: coluna, arquivo e valor citados
precisam existir aqui.

A impressão digital do conjunto (todos os arquivos juntos) identifica a versão
da base: o de-para aprovado fica gravado com ela.
"""

import csv
import hashlib
import json
import io
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict

LIMITE_DE_DISTINTOS = 60  # acima disto, nunca lista todos os valores da coluna
DIGITOS_DE_IDENTIFICADOR = 8  # número com 8 dígitos ou mais (CPF, CNPJ, telefone, conta) só vai como formato
POUCOS_SEMPRE = 20  # até aqui, lista todos (tabelas de códigos pequenas)
REPETICAO_MINIMA = 2  # acima de POUCOS_SEMPRE, lista todos só se cada valor aparece, em média, 2 vezes ou mais
TAMANHO_DA_AMOSTRA = 3  # fora das categorias, só uma amostra: três valores já mostram o formato
POUCOS_NUMEROS = 10  # coluna só de datas ou números lista todos só até aqui (códigos de situação)
TAMANHO_MAXIMO_DO_VALOR = 80  # valor mais longo que isto é texto longo: só entra na amostra, cortado
LIMITE_DA_LISTA_DO_DONO = 500  # coluna da lista do dono dos dados: lista todos os valores até aqui
CODIFICACOES = ("utf-8-sig", "cp1252")  # a ordem em que se tenta ler
SEPARADORES = ",;\t|"

# Formatos reconhecidos no perfil. Servem só para informar o preenchedor; quem
# lê de fato é a operação escolhida no de-para (de_para.py).
FORMATOS = [
    ("data dd/mm/aaaa", r"\d{2}/\d{2}/\d{4}"),
    ("data dd-mm-aaaa", r"\d{2}-\d{2}-\d{4}"),
    ("data dd.mm.aaaa", r"\d{2}\.\d{2}\.\d{4}"),
    ("data aaaa-mm-dd", r"\d{4}-\d{2}-\d{2}"),
    ("data aaaa/mm/dd", r"\d{4}/\d{2}/\d{2}"),
    ("data aaaammdd", r"(19|20)\d{2}(0[1-9]|1[0-2])\d{2}"),
    ("data e hora", r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?.*|\d{2}/\d{2}/\d{4} \d{2}:\d{2}(:\d{2})?"),
    ("mês mm/aaaa", r"\d{2}/\d{4}"),
    ("mês aaaa-mm", r"\d{4}-\d{2}"),
    ("inteiro", r"-?\d+"),
    ("decimal com ponto", r"-?\d+\.\d+"),
    ("decimal com vírgula", r"-?\d+,\d+"),
    ("milhar com ponto e decimal com vírgula", r"-?\d{1,3}(\.\d{3})+(,\d+)?"),
    ("milhar com vírgula e decimal com ponto", r"-?\d{1,3}(,\d{3})+(\.\d+)?"),
    ("número com R$", r"R\$\s?-?[\d.,]+"),
]
_FORMATOS = [(nome, re.compile(padrao)) for nome, padrao in FORMATOS]

# Documento escrito com a pontuação: CNPJ (também o com letras, de 2026) e CPF.
_DOCUMENTO_ESCRITO = re.compile(
    r"[A-Z0-9]{2}\.[A-Z0-9]{3}\.[A-Z0-9]{3}/[A-Z0-9]{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}")
# Só dígitos e a pontuação de documento, telefone e conta.
_SO_DIGITOS_E_PONTUACAO = re.compile(r"\+?[\d.\-/() ]+")  # "+55 16 3333-4444"


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PerfilColuna(Modelo):
    nome: str
    # Na lista do dono dos dados (perfil.mostrar_inteiras): os valores de verdade, fora da regra de privacidade.
    da_lista_do_dono: bool = False
    vazios: int
    distintos: int
    todos_os_valores: bool  # true: `valores` traz todos os valores distintos
    so_o_formato: bool = False  # true: `valores` mostra só o formato (letra → a/A, dígito → 9), não o valor
    valores: list[str]
    formatos: dict[str, int]  # formato → quantas linhas
    # Os formatos da lista fechada do de-para que leem TODOS os valores da coluna (testados pelo
    # Python): o preenchedor copia daqui, em vez de adivinhar pelo formato. Só nomes de formato.
    le_como: list[str] = []


class PerfilArquivo(Modelo):
    nome: str  # caminho dentro da pasta do conjunto
    impressao: str
    codificacao: str
    separador: str
    linhas: int
    colunas: list[PerfilColuna]

    def coluna(self, nome: str) -> PerfilColuna | None:
        return next((c for c in self.colunas if c.nome == nome), None)


class Perfil(Modelo):
    impressao: str  # do conjunto inteiro: a versão da base
    arquivos: list[PerfilArquivo]
    ignorados: list[str]  # arquivos da pasta que não são CSV

    def arquivo(self, nome: str) -> PerfilArquivo | None:
        return next((a for a in self.arquivos if a.nome == nome), None)


class ErroDeLeitura(Exception):
    """O arquivo não pôde ser lido como CSV (cabeçalho repetido, vazio...)."""


class Arquivo:
    """Um CSV lido: o cabeçalho e as linhas, cada uma um dicionário de textos."""

    def __init__(self, nome: str, cabecalho: list[str], linhas: list[dict[str, str]],
                 codificacao: str, separador: str, impressao: str):
        self.nome = nome
        self.cabecalho = cabecalho
        self.linhas = linhas
        self.codificacao = codificacao
        self.separador = separador
        self.impressao = impressao


def impressao_de_bytes(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()[:16]


def _decodificar(conteudo: bytes) -> tuple[str, str]:
    for codificacao in CODIFICACOES:
        try:
            return conteudo.decode(codificacao), codificacao
        except UnicodeDecodeError:
            continue
    raise ErroDeLeitura(f"codificação desconhecida (tentadas: {', '.join(CODIFICACOES)})")


def _separador(texto: str) -> str:
    try:
        return csv.Sniffer().sniff(texto[:65536], delimiters=SEPARADORES).delimiter
    except csv.Error:
        return ","


def ler_csv(caminho: Path, nome: str | None = None) -> Arquivo:
    """Lê um CSV como chegou: textos, sem converter nada."""
    conteudo = caminho.read_bytes()
    texto, codificacao = _decodificar(conteudo)
    separador = _separador(texto)
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter=separador)
    linhas_brutas = [linha for linha in leitor if any(campo.strip() for campo in linha)]
    nome = nome or caminho.name
    if not linhas_brutas:
        raise ErroDeLeitura(f"{nome}: arquivo vazio")
    cabecalho = [c.strip() for c in linhas_brutas[0]]
    if any(not c for c in cabecalho):
        raise ErroDeLeitura(f"{nome}: coluna sem nome no cabeçalho")
    repetidas = sorted({c for c in cabecalho if cabecalho.count(c) > 1})
    if repetidas:
        raise ErroDeLeitura(f"{nome}: colunas repetidas no cabeçalho: {repetidas}")
    linhas = []
    for numero, linha in enumerate(linhas_brutas[1:], start=2):
        if len(linha) != len(cabecalho):
            raise ErroDeLeitura(
                f"{nome}, linha {numero}: {len(linha)} campos, e o cabeçalho tem {len(cabecalho)}")
        linhas.append(dict(zip(cabecalho, linha)))
    return Arquivo(nome, cabecalho, linhas, codificacao, separador, impressao_de_bytes(conteudo))


def ler_conjunto(pasta: Path) -> tuple[dict[str, Arquivo], list[str]]:
    """Todos os CSV da pasta (e subpastas), pelo caminho relativo; e os que não são CSV."""
    arquivos, ignorados = {}, []
    for caminho in sorted(p for p in pasta.rglob("*") if p.is_file()):
        relativo = caminho.relative_to(pasta).as_posix()
        if caminho.name.startswith("."):
            continue
        if caminho.suffix.lower() != ".csv":
            ignorados.append(relativo)
            continue
        arquivos[relativo] = ler_csv(caminho, relativo)
    if not arquivos:
        raise ErroDeLeitura(f"nenhum CSV em {pasta}")
    return arquivos, ignorados


def formato(valor: str) -> str:
    """O primeiro formato da lista que o valor segue, ou "texto"."""
    valor = valor.strip()
    for nome, padrao in _FORMATOS:
        if padrao.fullmatch(valor):
            return nome
    return "texto"


def forma(valor: str) -> str:
    """Só o formato do valor: letra vira "a" ou "A", dígito vira "9", o resto fica."""
    return "".join("9" if ch.isdigit() else ("A" if ch.isupper() else "a") if ch.isalpha() else ch
                   for ch in valor)


def identifica(valor: str) -> bool:
    """O valor pode identificar alguém? Texto com letras, ou número com muitos dígitos."""
    f = formato(valor)
    if f.startswith("data") or f.startswith("mês"):
        return False
    if f == "texto":
        return True
    return sum(ch.isdigit() for ch in valor) >= DIGITOS_DE_IDENTIFICADOR


def parece_documento(valor: str) -> bool:
    """Documento, telefone ou conta: número com 8 dígitos ou mais (escrito ou não com a pontuação deles),
    ou um CPF ou CNPJ escrito com a pontuação. Datas não."""
    v = valor.strip()
    if _DOCUMENTO_ESCRITO.fullmatch(v.upper()):
        return True
    f = formato(v)
    if f.startswith("data") or f.startswith("mês"):
        return False
    if sum(ch.isdigit() for ch in v) < DIGITOS_DE_IDENTIFICADOR:
        return False
    if f != "texto":
        return True
    # "(16) 3333-4444", "+55 16 93333-4444", "123.456.789-00"; "021/042/063" (só barras) é código, não documento
    return bool(_SO_DIGITOS_E_PONTUACAO.fullmatch(v)) and any(ch in v for ch in ".-()")


def perfil_da_coluna(nome: str, valores: list[str], da_lista_do_dono: bool = False) -> PerfilColuna:
    preenchidos = [v for v in valores if v.strip()]
    distintos = sorted(set(preenchidos))
    if da_lista_do_dono:
        return _perfil_da_lista_do_dono(nome, valores, preenchidos, distintos)
    # Texto longo (como uma conversa) nunca é listado inteiro: não é valor de
    # tradução nem de filtro, e encheria o perfil.
    longo = any(len(v) > TAMANHO_MAXIMO_DO_VALOR for v in distintos)
    so_numeros_e_datas = all(formato(v) != "texto" for v in distintos)
    if so_numeros_e_datas:  # datas e quantias não se traduzem: só códigos curtos (como uma situação)
        categoria = len(distintos) <= POUCOS_NUMEROS
    else:
        categoria = (len(distintos) <= POUCOS_SEMPRE
                     or len(distintos) * REPETICAO_MINIMA <= len(preenchidos))
    documento = any(parece_documento(v) for v in distintos)  # CPF, CNPJ, telefone, conta
    todos = len(distintos) <= LIMITE_DE_DISTINTOS and categoria and not longo and not documento
    mostrados = distintos if todos else distintos[:: max(1, len(distintos) // TAMANHO_DA_AMOSTRA)][:TAMANHO_DA_AMOSTRA]
    so_o_formato = not todos and (documento or any(identifica(v) for v in mostrados))
    if so_o_formato:
        mostrados = list(dict.fromkeys(forma(v) for v in mostrados))
    return PerfilColuna(
        nome=nome, vazios=len(valores) - len(preenchidos), distintos=len(distintos),
        todos_os_valores=todos, so_o_formato=so_o_formato, valores=[v[:TAMANHO_MAXIMO_DO_VALOR] for v in mostrados],
        formatos=_formatos(preenchidos), le_como=leituras(distintos))


_SO_DIGITOS = re.compile(r"-?\d+")


def leituras(distintos: list[str]) -> list[str]:
    """Os formatos da lista fechada do de-para que leem todos os valores distintos da coluna.

    O preenchedor escolhe o formato de data e os separadores de número pelo nome, de uma lista
    fechada; olhando só o formato do valor, ele pode errar (por exemplo, não saber que
    "aaaa-mm-dd hh:mm" também lê "2025-12-08T15:26:29-03:00"). Aqui o Python roda a própria
    leitura do de-para, com cada formato da lista, em cada valor, e diz quais leem todos.
    Mostra só nomes de formato, nunca valor.
    """
    # Importado aqui dentro: o de_para importa este módulo (o Perfil).
    from motor.contrato import Tipo
    from preenchimento import de_para as dp

    if not distintos:
        return []

    def le_todos(ler) -> bool:
        for v in distintos:
            try:
                ler(v)
            except dp.ErroDeValor:
                return False
        return True

    achadas = [f"data {f.value}" for f in dp.FormatoData
               if le_todos(lambda v, f=f: dp.ler_data(v, f, Tipo.mes if f in dp.FORMATOS_DE_MES else Tipo.data))]
    if le_todos(lambda v: dp.ler_cnpj([v])):
        achadas.append("cnpj")
    if all(_SO_DIGITOS.fullmatch(v.strip()) for v in distintos):
        achadas.append("número só com dígitos")  # qualquer separador lê
    else:
        for d in dp.SeparadorDecimal:
            milhares = [m.value if len(m.value) > 1 else f"'{m.value}'" for m in dp.SeparadorMilhar
                        if le_todos(lambda v, d=d, m=m: dp.ler_numero(v, d, m, dp.Fator.um))]
            if milhares:
                achadas.append(f"número decimal '{d.value}' (milhar: {', '.join(milhares)})")
    return achadas


def _formatos(preenchidos: list[str]) -> dict[str, int]:
    contagem: dict[str, int] = {}
    for v in preenchidos:
        f = formato(v)
        contagem[f] = contagem.get(f, 0) + 1
    return dict(sorted(contagem.items(), key=lambda par: -par[1]))


def _perfil_da_lista_do_dono(nome: str, valores: list[str], preenchidos: list[str], distintos: list[str]
                             ) -> PerfilColuna:
    """Coluna que o dono dos dados mandou mostrar: os valores de verdade, todos até o limite."""
    longo = any(len(v) > TAMANHO_MAXIMO_DO_VALOR for v in distintos)
    todos = len(distintos) <= LIMITE_DA_LISTA_DO_DONO and not longo
    mostrados = distintos if todos else distintos[:: max(1, len(distintos) // TAMANHO_DA_AMOSTRA)][:TAMANHO_DA_AMOSTRA]
    return PerfilColuna(
        nome=nome, da_lista_do_dono=True, vazios=len(valores) - len(preenchidos), distintos=len(distintos),
        todos_os_valores=todos, so_o_formato=False, valores=[v[:TAMANHO_MAXIMO_DO_VALOR] for v in mostrados],
        formatos=_formatos(preenchidos), le_como=leituras(distintos))


def texto_do_perfil(perfil: "Perfil") -> str:
    """O perfil em texto compacto, uma linha por coluna, para a IA ler.

    O JSON repetiria os nomes dos campos em cada coluna; em texto, a mesma
    informação ocupa cerca de metade. Os valores vão em lista JSON, para que
    um ponto e vírgula dentro de um valor não confunda nada.
    """
    linhas = []
    for a in perfil.arquivos:
        linhas.append(f"arquivo {a.nome} | {a.linhas} linhas")
        for c in a.colunas:
            tipo = "todos" if c.todos_os_valores else ("só o formato" if c.so_o_formato else "amostra")
            formatos = ", ".join(f"{f} {n}" for f, n in c.formatos.items()) or "nenhum"
            le_como = f" | lê como: {'; '.join(c.le_como)}" if c.le_como else ""
            linhas.append(f"  - {c.nome} | vazios {c.vazios} | distintos {c.distintos} | formatos: {formatos}{le_como}"
                          f" | {tipo}: {json.dumps(c.valores, ensure_ascii=False)}")
    if perfil.ignorados:
        linhas.append("ignorados (não são CSV): " + ", ".join(perfil.ignorados))
    return "\n".join(linhas)


def perfil_do_arquivo(arquivo: Arquivo, inteiras: set[str] = frozenset()) -> PerfilArquivo:
    """`inteiras`: as colunas deste arquivo na lista do dono dos dados."""
    return PerfilArquivo(
        nome=arquivo.nome, impressao=arquivo.impressao, codificacao=arquivo.codificacao,
        separador=arquivo.separador, linhas=len(arquivo.linhas),
        colunas=[perfil_da_coluna(c, [linha[c] for linha in arquivo.linhas], c in inteiras)
                 for c in arquivo.cabecalho])


def impressao_do_conjunto(arquivos: dict[str, Arquivo]) -> str:
    partes = "\n".join(f"{nome}:{a.impressao}" for nome, a in sorted(arquivos.items()))
    return hashlib.sha256(partes.encode("utf-8")).hexdigest()[:16]


def conferir_lista_do_dono(arquivos: dict[str, Arquivo], mostrar_inteiras: set[tuple[str, str]]) -> None:
    """Cada coluna da lista existe na base e não traz CPF nem CNPJ escrito. Senão, ErroDeLeitura."""
    erros = []
    for arquivo, coluna in sorted(mostrar_inteiras):
        if arquivo not in arquivos or coluna not in arquivos[arquivo].cabecalho:
            erros.append(f"{arquivo}:{coluna} não existe na base")
        elif any(_DOCUMENTO_ESCRITO.fullmatch(linha[coluna].strip().upper()) for linha in arquivos[arquivo].linhas):
            erros.append(f"{arquivo}:{coluna} tem CPF ou CNPJ; a lista é para descrições e códigos de produto")
    if erros:
        raise ErroDeLeitura("a lista de colunas que o perfil mostra inteiras (perfil.mostrar_inteiras, na "
                            "configuração do ambiente) tem problemas: " + "; ".join(erros))


def fazer_perfil(arquivos: dict[str, Arquivo], ignorados: list[str],
                 mostrar_inteiras: set[tuple[str, str]] = frozenset()) -> Perfil:
    """O perfil do conjunto. `mostrar_inteiras`: (arquivo, coluna) da lista do dono dos dados."""
    conferir_lista_do_dono(arquivos, mostrar_inteiras)
    return Perfil(impressao=impressao_do_conjunto(arquivos),
                  arquivos=[perfil_do_arquivo(a, {c for arq, c in mostrar_inteiras if arq == nome})
                            for nome, a in arquivos.items()],
                  ignorados=ignorados)
