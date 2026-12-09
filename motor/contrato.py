"""Lê o contrato interno (semantica/contrato.yml) e gera os dois documentos.

O contrato diz como são as tabelas que o motor lê (decisão D26): cada
coluna com tipo, significado e, quando pode ficar vazia, o que o vazio
quer dizer. A base chega no padrão de quem a fez; a camada de
preenchimento (fase 4) leva o dado bruto até este formato.

Do contrato saem dois documentos:
- docs/formato_dos_dados.md: o formato interno, com as métricas e os
  indicadores que usam cada coluna (calculado da semântica, nunca à mão);
- docs/o_que_a_base_precisa_ter.md: só o conteúdo, sem nomes de coluna,
  tipos nem layout. É o único documento que vai para quem monta a base.

Para gerar os dois: uv run python -m motor.contrato
O contrato é lido com `yaml.safe_load` (decisão D5).
"""

from datetime import date
from enum import Enum
from pathlib import Path

import yaml
from pydantic import Field, model_validator

from motor import semantica
from motor.semantica import Modelo

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "semantica" / "contrato.yml"
FORMATO = RAIZ / "docs" / "formato_dos_dados.md"
O_QUE_PRECISA = RAIZ / "docs" / "o_que_a_base_precisa_ter.md"


class Tipo(str, Enum):
    codigo = "código"  # identificador, sem significado próprio
    texto = "texto"
    inteiro = "inteiro"
    reais = "reais"
    percentual = "percentual"
    data = "data"
    mes = "mês"
    sim_ou_nao = "sim ou não"
    lista = "lista fechada"


class Grupo(str, Enum):
    cadastro = "cadastro"
    distribuidora = "distribuidora"
    bureau_e_robbin = "bureau_e_robbin"
    pedido = "pedido"
    autorizados = "autorizados"
    avaliacao = "avaliacao"


TITULO_DO_GRUPO = {
    Grupo.cadastro: "Cadastro e sócios",
    Grupo.distribuidora: "Relação com a distribuidora",
    Grupo.bureau_e_robbin: "Bureau e Robbin",
    Grupo.pedido: "Pedido e vendedor",
    Grupo.autorizados: "Dados que só existem com autorização do lojista",
    Grupo.avaliacao: "Avaliação",
}


class Valor(Modelo):
    codigo: str
    significado: str


class Coluna(Modelo):
    nome: str
    tipo: Tipo
    significado: str
    unidade: str | None = None
    vazio: str | None = None  # sem texto: não pode ficar vazia
    lista: str | None = None  # nome da lista fechada, se o tipo é lista
    chave: bool = False  # liga linhas e tabelas; não precisa de métrica
    liga_a: str | None = None  # a tabela de onde a chave vem
    unica: bool = False  # a chave identifica a linha: não se repete na tabela (fase 5, expectativa da prata)
    codigo_calculado: bool = False  # o Python calcula o código do valor bruto (D26)
    da_conversa: bool = False  # a camada de entrada (porta A) pode preencher pela conversa (D26)
    pergunta_ao_vendedor: str | None = None  # a pergunta fixa, quando a conversa não traz (D13)

    @model_validator(mode="after")
    def coerente(self):
        if (self.tipo is Tipo.lista) != (self.lista is not None):
            raise ValueError(f"{self.nome}: 'lista' vale só para o tipo lista fechada, e ele precisa dela")
        if self.liga_a and not self.chave:
            raise ValueError(f"{self.nome}: só uma chave liga a outra tabela")
        if self.unica and (not self.chave or self.liga_a):
            raise ValueError(f"{self.nome}: só a chave da própria tabela (sem liga_a) pode ser única")
        if self.codigo_calculado and self.tipo is not Tipo.codigo:
            raise ValueError(f"{self.nome}: código calculado precisa ser do tipo código")
        if self.da_conversa != (self.pergunta_ao_vendedor is not None):
            raise ValueError(f"{self.nome}: coluna da conversa precisa de pergunta ao vendedor, e só ela tem")
        return self


class Tabela(Modelo):
    nome: str
    grupo: Grupo
    cada_linha: str
    o_que_precisa_existir: str
    arquivo_separado: bool = False
    colunas: list[Coluna] = Field(min_length=1)


class OrigemFora(Modelo):
    prefixo: str
    de_onde_vem: str


class DatasDosPedidos(Modelo):
    primeiro_mes: str
    regra: str
    conferido_em: date
    ultimo_mes_publicado: dict[str, str]


class Contrato(Modelo):
    versao: int = Field(ge=1)
    listas: dict[str, list[Valor]]
    tabelas: list[Tabela]
    fora_da_base: list[OrigemFora]
    datas_dos_pedidos: DatasDosPedidos
    pedidos_a_base: list[str]

    @model_validator(mode="after")
    def referencias_existem(self):
        nomes = [t.nome for t in self.tabelas]
        repetidas = {n for n in nomes if nomes.count(n) > 1}
        if repetidas:
            raise ValueError(f"tabelas repetidas: {sorted(repetidas)}")
        por_nome = {t.nome: t for t in self.tabelas}
        for t in self.tabelas:
            colunas = [c.nome for c in t.colunas]
            if len(colunas) != len(set(colunas)):
                raise ValueError(f"{t.nome}: coluna repetida")
            for c in t.colunas:
                if c.lista and c.lista not in self.listas:
                    raise ValueError(f"{t.nome}.{c.nome}: a lista '{c.lista}' não existe")
                if c.liga_a:
                    alvo = por_nome.get(c.liga_a)
                    if alvo is None or c.nome not in {x.nome for x in alvo.colunas}:
                        raise ValueError(f"{t.nome}.{c.nome}: liga a '{c.liga_a}', que não tem essa coluna")
        return self

    def colunas(self) -> dict[str, Coluna]:
        """Todas as colunas, pelo nome completo <tabela>.<coluna>."""
        return {f"{t.nome}.{c.nome}": c for t in self.tabelas for c in t.colunas}


def carregar() -> Contrato:
    """Lê o contrato e o confere. Erro de campo ou de referência para aqui."""
    with ARQUIVO.open(encoding="utf-8") as arquivo:
        return Contrato(**yaml.safe_load(arquivo))


def usos(sem: semantica.Semantica) -> dict[str, list[str]]:
    """Para cada campo de origem, as métricas e os indicadores que o usam."""
    resultado: dict[str, list[str]] = {}
    for item in (*sem.metricas, *sem.indicadores):
        for campo in item.campos_de_origem:
            resultado.setdefault(campo, []).append(item.id)
    return resultado


# --- Geração dos documentos -------------------------------------------------

AVISO = "> Gerado de `semantica/contrato.yml` por `uv run python -m motor.contrato`. Não edite à mão."


def _celula(texto: str) -> str:
    return texto.replace("|", "\\|").replace("\n", " ")


def _tipo(c: Coluna) -> str:
    if c.tipo is Tipo.lista:
        return f"lista `{c.lista}`"
    if c.unidade:
        return f"{c.tipo.value} ({c.unidade})"
    return c.tipo.value


def _usado_por(nome_completo: str, c: Coluna, uso: dict[str, list[str]]) -> str:
    partes = []
    if c.chave:
        partes.append(f"chave; liga a `{c.liga_a}`" if c.liga_a else ("chave única" if c.unica else "chave"))
    partes += [f"`{i}`" for i in uso.get(nome_completo, [])]
    return ", ".join(partes)


def gerar_formato(contrato: Contrato, sem: semantica.Semantica) -> str:
    """O formato interno do produto, com o uso de cada coluna."""
    uso = usos(sem)
    linhas = [
        "# Formato dos dados: o formato interno do produto",
        "",
        AVISO,
        "",
        "Este é o formato em que o produto guarda e lê os dados: as tabelas da prata e do ouro (plano, seção 4) e a ficha de cada pedido. **A base não precisa seguir este formato.** Ela chega no padrão de quem a fez, e a camada de preenchimento leva o dado bruto até aqui (decisão D26). Para quem monta a base, o documento é `docs/o_que_a_base_precisa_ter.md`.",
        "",
        "## Como ler",
        "- **Nome:** cada coluna é `tabela.coluna`, o mesmo nome usado em `semantica/metricas.yml` e `semantica/indicadores.yml`.",
        "- **Tipos:** código (identificador sem significado próprio), texto, inteiro, reais (com centavos), percentual (de 0 a 100), data (AAAA-MM-DD), mês (AAAA-MM), sim ou não, e lista fechada (um dos códigos da lista, no fim deste documento).",
        "- **Vazio:** sem texto na coluna \"Se vazio\", o valor não pode faltar, e a linha sem ele vai para a quarentena. Com texto, ele diz o que o vazio quer dizer.",
        "- **Chave:** liga linhas e tabelas. É a única coluna que pode não ser usada por nenhuma métrica. A **chave única** identifica a linha e não se repete na tabela: duas linhas com a mesma chave e conteúdo diferente vão para a quarentena.",
        "- **Código calculado:** telefone, conta, documento do sócio e endereço viram um código calculado pelo Python a partir do valor bruto. O mesmo valor dá o mesmo código, e nenhum número, CEP, bairro ou nome passa do bronze (D17, D16q, D26).",
        "- **Da conversa:** a camada de entrada pode preencher a coluna a partir da conversa do vendedor (porta A), quando a base não a traz; o valor guarda o trecho de onde saiu, e a fonte fica \"declarado pelo vendedor\". Se a conversa não traz, o vendedor recebe a pergunta fixa, que pede o fato sem indicar que resposta ajudaria (D13, D26).",
        "- **Usado por:** as métricas e os indicadores da camada semântica que leem a coluna. É calculado da semântica, não escrito à mão.",
        "- Nunca há valores de exemplo.",
    ]
    for grupo in Grupo:
        tabelas = [t for t in contrato.tabelas if t.grupo is grupo]
        if not tabelas:
            continue
        linhas += ["", f"## {TITULO_DO_GRUPO[grupo]}"]
        for t in tabelas:
            linhas += ["", f"### `{t.nome}`", "", f"Cada linha: {t.cada_linha[0].lower()}{t.cada_linha[1:]}"]
            if t.arquivo_separado:
                linhas.append("Fica em arquivo separado na base.")
            linhas += ["", "| Coluna | Tipo | Se vazio | Significado | Usado por |", "|---|---|---|---|---|"]
            for c in t.colunas:
                nome = f"{t.nome}.{c.nome}"
                marca = " (código calculado)" if c.codigo_calculado else ""
                if c.da_conversa:
                    marca += f" (da conversa; pergunta: \"{c.pergunta_ao_vendedor}\")"
                linhas.append(
                    f"| `{c.nome}` | {_tipo(c)}{marca} | {_celula(c.vazio or 'não pode')} "
                    f"| {_celula(c.significado)} | {_usado_por(nome, c, uso)} |"
                )
    linhas += ["", "## Listas fechadas"]
    for nome, valores in contrato.listas.items():
        linhas += ["", f"### `{nome}`", "", "| Código | Significado |", "|---|---|"]
        linhas += [f"| `{v.codigo}` | {_celula(v.significado)} |" for v in valores]
    linhas += [
        "",
        "## O que as métricas usam e não vem da base",
        "",
        "| Prefixo | De onde vem |",
        "|---|---|",
    ]
    linhas += [f"| `{o.prefixo}` | {_celula(o.de_onde_vem)} |" for o in contrato.fora_da_base]
    linhas += _datas(contrato)
    return "\n".join(linhas) + "\n"


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _mes_por_extenso(texto: str) -> str:
    """'2012-06' vira 'junho de 2012'."""
    ano, mes = texto.split("-")
    return f"{MESES[int(mes) - 1]} de {ano}"


def _datas(contrato: Contrato) -> list[str]:
    d = contrato.datas_dos_pedidos
    return [
        "",
        "## Datas dos pedidos",
        "",
        f"Primeiro mês possível: {_mes_por_extenso(d.primeiro_mes)}. {d.regra}",
        "",
        f"Conferido em {d.conferido_em.strftime('%d/%m/%Y')}.",
    ]


def gerar_o_que_precisa(contrato: Contrato) -> str:
    """Só o conteúdo que a base precisa ter, sem formato."""
    linhas = [
        "# O que a base precisa ter",
        "",
        AVISO,
        "",
        "Este documento diz **o que precisa existir** na base de dados do case, e não como ela deve ser organizada. Nomes de colunas, ordem, formatos de data e de número, unidades e a divisão em arquivos ficam a critério de quem monta a base, como numa exportação real de sistema. O produto tem uma camada que lê a base do jeito que ela vier e a leva ao formato que ele usa.",
        "",
        "## O que se pede sobre o formato",
        "- Arquivos CSV (texto, com cabeçalho), com qualquer organização.",
        "- Os dados que só existiriam com autorização do lojista ficam em arquivos separados do resto.",
        "- A lista dos pares gêmeos fica num arquivo separado.",
        "- Tudo fictício: nenhuma pessoa ou empresa real.",
        "",
        "## O que precisa existir",
    ]
    for grupo in Grupo:
        tabelas = [t for t in contrato.tabelas if t.grupo is grupo]
        if not tabelas:
            continue
        linhas += ["", f"### {TITULO_DO_GRUPO[grupo]}", ""]
        linhas += [f"- {t.o_que_precisa_existir}" for t in tabelas]
    linhas += ["", "## Regras da base", ""]
    linhas += [f"- {p}" for p in contrato.pedidos_a_base]
    d = contrato.datas_dos_pedidos
    linhas += [
        "",
        "## Janela das datas dos pedidos",
        "",
        f"De {_mes_por_extenso(d.primeiro_mes)} até hoje, com datas reais. {d.regra}",
    ]
    return "\n".join(linhas) + "\n"


def gerar_tudo() -> dict[Path, str]:
    """Os dois documentos, com o texto de cada um."""
    contrato = carregar()
    sem = semantica.carregar()
    return {FORMATO: gerar_formato(contrato, sem), O_QUE_PRECISA: gerar_o_que_precisa(contrato)}


if __name__ == "__main__":
    for caminho, texto in gerar_tudo().items():
        caminho.write_text(texto, encoding="utf-8")
        print(f"gravado: {caminho.relative_to(RAIZ)}")
