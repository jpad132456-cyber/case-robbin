"""A ficha de um pedido: o que se sabia dele e do lojista na data do pedido (D9).

A cópia local do ouro (`lakehouse/<ambiente>/ouro.sqlite`) tem o histórico
inteiro de cada lojista, já no formato interno (porta B). Para analisar um
pedido, o motor precisa só do que se sabia **até a data dele**. A ficha é esse
recorte:

- `Base` lê a cópia uma vez por rodada (todas as tabelas do contrato e as
  séries públicas), com as datas já como `date`. É só leitura: várias análises
  ao mesmo tempo usam a mesma `Base` sem trava.
- `montar` pega um pedido e corta cada tabela na data dele, pela regra de
  `CORTES` (uma regra para cada coluna de data do contrato; um teste confere):
  o fato registrado depois some; o pagamento feito depois vira "não pago";
  o vencimento futuro fica, porque já era sabido.
- O que é de outros lojistas (negócios parecidos, lojistas ligados, carteira
  do vendedor) passa pelo mesmo corte, em `Ficha.de_outro`.

Os campos declarados pelo vendedor na porta A (valor, prazo, produtos e
compras totais) entram por `declarados`, com a fonte "declarado pelo
vendedor"; a fase 7 liga a porta A ao fluxo. Na medição, nada é declarado.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from carga import ouro_local
from motor import contrato as modulo_contrato
from motor.contrato import Tipo

RAIZ = Path(__file__).resolve().parent.parent

BASE, DECLARADO = "base", "declarado pelo vendedor"

# Regra de corte de cada coluna de data do contrato (D9):
#   corte  - é a própria data do pedido;
#   fica   - data futura já era sabida na data do pedido (vencimento, abertura);
#   some   - a linha some se a data é depois do pedido;
#   antes  - a linha some se a data não é anterior ao pedido;
#   vazio  - se a data é depois do pedido, a data e as colunas listadas ficam
#            vazias (o fato ainda não tinha acontecido).
CORTES: dict[str, tuple] = {
    "pedidos.data": ("corte", "é a data de corte"),
    "lojistas.data_abertura": ("fica", "a abertura do CNPJ é fato do cadastro"),
    "alteracoes_cadastrais.data": ("some", "alteração depois do pedido ainda não existia"),
    "socios.data_entrada": ("some", "quem entrou depois do pedido não era sócio na data"),
    "socios.data_saida": ("vazio", ["data_saida"], "quem saiu depois do pedido ainda era sócio na data"),
    "empresas_dos_socios.data_abertura": ("some", "empresa aberta depois do pedido ainda não existia"),
    "empresas_dos_socios.data_fechamento": ("vazio", ["data_fechamento", "fechou_devendo"],
                                            "empresa fechada depois do pedido estava aberta na data"),
    "compras.data": ("some", "compra depois do pedido ainda não existia"),
    "devolucoes.data": ("some", "devolução depois do pedido ainda não existia"),
    "pagamentos_distribuidora.vencimento": ("fica", "o vencimento futuro já era sabido"),
    "pagamentos_distribuidora.data_pagamento": ("vazio", ["data_pagamento", "valor_pago"],
                                                "pago depois do pedido: na data, não estava pago"),
    "renegociacoes.data": ("some", "renegociação depois do pedido ainda não existia"),
    "consultas_de_bureau.data": ("some", "consulta depois do pedido ainda não existia"),
    "creditos_robbin.data_concessao": ("some", "crédito concedido depois do pedido ainda não existia"),
    "parcelas_robbin.vencimento": ("fica", "o vencimento futuro de um crédito já dado era sabido"),
    "parcelas_robbin.data_pagamento": ("vazio", ["data_pagamento"], "paga depois do pedido: na data, não estava paga"),
    "declaracoes.data": ("antes", "só os pedidos anteriores do vendedor contam"),
    "autorizados_recebiveis.mes": ("some", "mês depois do pedido ainda não existia"),
    "autorizados_open_finance.data": ("some", "saldo de dia depois do pedido ainda não existia"),
    "autorizados_notas_fiscais.data": ("some", "nota fiscal depois do pedido ainda não existia"),
}

# Tabelas ligadas ao pedido (pelo pedido_id), e não só ao lojista.
DO_PEDIDO = ("pedido_produtos", "conversas", "dependencia", "bureau_empresa", "bureau_socios", "limites_robbin",
             "autorizados_recebiveis", "autorizados_scr", "autorizados_open_finance", "autorizados_notas_fiscais")
AUTORIZADOS = ("autorizados_recebiveis", "autorizados_scr", "autorizados_open_finance", "autorizados_notas_fiscais")
SEM_LOJISTA = ("declaracoes", "pares_gemeos")  # lidas por outra chave (ou não lidas pelo motor)


def _como_data(valor):
    return date.fromisoformat(valor) if isinstance(valor, str) else valor


def _passou(valor, dia: date) -> bool:
    """A data (ou o mês AAAA-MM) é depois do dia do pedido?"""
    if isinstance(valor, str):  # mês
        return valor > dia.isoformat()[:7]
    return valor > dia


def cortar(tabela: str, linhas: list[dict], dia: date) -> list[dict]:
    """As linhas de uma tabela como eram na data do pedido, pela regra de CORTES."""
    regras = [(c.split(".", 1)[1], r) for c, r in CORTES.items() if c.startswith(tabela + ".")]
    if not regras:
        return list(linhas)
    saida = []
    for linha in linhas:
        nova = dict(linha)
        fora = False
        for coluna, regra in regras:
            valor = nova.get(coluna)
            if valor is None:
                continue
            if regra[0] == "some" and _passou(valor, dia):
                fora = True
            elif regra[0] == "antes" and valor >= dia:
                fora = True
            elif regra[0] == "vazio" and _passou(valor, dia):
                for c in regra[1]:
                    nova[c] = None
        if not fora:
            saida.append(nova)
    return saida


@dataclass
class Base:
    """A cópia local do ouro inteira, lida uma vez por rodada."""

    ambiente: str
    controle: dict[str, str]
    tabelas: dict[str, list[dict]]
    series: dict[str, list[tuple[date, object]]]
    por_lojista: dict[str, dict[str, list[dict]]] = field(default_factory=dict)
    por_pedido: dict[str, dict[str, list[dict]]] = field(default_factory=dict)

    @classmethod
    def carregar(cls, ambiente: str, arquivo: Path | None = None) -> "Base":
        contrato = modulo_contrato.carregar()
        tabelas: dict[str, list[dict]] = {}
        for t in contrato.tabelas:
            datas = [c.nome for c in t.colunas if c.tipo is Tipo.data]
            try:
                linhas = ouro_local.linhas(ambiente, t.nome, arquivo)
            except KeyError:
                linhas = []  # a cópia não tem a tabela: fica vazia (a falta segue o quando_falta)
            for linha in linhas:
                for c in datas:
                    linha[c] = _como_data(linha.get(c))
            tabelas[t.nome] = linhas
        series: dict[str, list[tuple[date, object]]] = {}
        controle = ouro_local.ler_controle(ambiente, arquivo)
        try:
            consulta = controle.get("consulta_das_series")
            for s in ouro_local.linhas(ambiente, "series_publicas", arquivo):
                if consulta and s.get("consulta") != consulta:
                    continue
                series.setdefault(s["serie"], []).append((_como_data(s["data"]), s["valor"]))
        except KeyError:
            pass
        for valores in series.values():
            valores.sort(key=lambda par: par[0])
        base = cls(ambiente, controle, tabelas, series)
        for nome, linhas in tabelas.items():
            for linha in linhas:
                if linha.get("lojista_id") is not None and nome not in SEM_LOJISTA:
                    base.por_lojista.setdefault(linha["lojista_id"], {}).setdefault(nome, []).append(linha)
                if nome in DO_PEDIDO and linha.get("pedido_id") is not None:
                    base.por_pedido.setdefault(linha["pedido_id"], {}).setdefault(nome, []).append(linha)
        return base

    def lojista(self, lojista_id: str) -> dict | None:
        linhas = self.por_lojista.get(lojista_id, {}).get("lojistas", [])
        return linhas[0] if linhas else None

    def pedidos(self) -> list[dict]:
        return sorted(self.tabelas.get("pedidos", []), key=lambda p: p["pedido_id"])

    def do_lojista(self, lojista_id: str, tabela: str) -> list[dict]:
        """As linhas do lojista numa tabela, inteiras (sem corte). Use `Ficha.de_outro` para cortar."""
        return self.por_lojista.get(lojista_id, {}).get(tabela, [])


@dataclass
class Ficha:
    """O pedido, o lojista e o que se sabia deles na data do pedido."""

    pedido: dict
    dia: date
    lojista: dict | None
    tabelas: dict[str, list[dict]]
    base: Base
    fontes: dict[str, str] = field(default_factory=dict)
    # Porta A (fase 7): o que o vendedor afirmou sobre os três fatos da lista fechada
    # (D16r revista), aceito pelo Python e pelo revisor; a métrica compara com a base.
    afirmacoes: list[dict] = field(default_factory=list)
    porta_a: bool = False

    def t(self, tabela: str) -> list[dict]:
        return self.tabelas.get(tabela, [])

    def de_outro(self, lojista_id: str, tabela: str) -> list[dict]:
        """As linhas de outro lojista, cortadas na data deste pedido (parecidos, ligados, carteira)."""
        linhas = cortar(tabela, self.base.do_lojista(lojista_id, tabela), self.dia)
        if tabela == "parcelas_robbin":
            creditos = {c["credito_id"] for c in self.de_outro(lojista_id, "creditos_robbin")}
            linhas = [p for p in linhas if p["credito_id"] in creditos]
        return linhas

    def serie(self, nome: str) -> list[tuple[date, object]]:
        """Uma série pública até a data do pedido."""
        return [(d, v) for d, v in self.base.series.get(nome, []) if d <= self.dia]

    def autorizados(self) -> dict[str, list[dict]]:
        return {t: self.t(t) for t in AUTORIZADOS}


def montar(base: Base, pedido_id: str, declarados: dict | None = None) -> Ficha:
    """A ficha de um pedido da cópia, cortada na data dele (D9).

    `declarados` (porta A): "pedidos.valor", "pedidos.prazo_dias",
    "dependencia.denominador" e "pedido_produtos" (lista de {categoria, valor}).
    Cada um só preenche o que a base deixou vazio, com a fonte "declarado pelo vendedor".
    "afirmacoes": [{tipo, valor, trecho}] da lista fechada das contradições (D16r).
    Com `declarados` (mesmo vazio, {"porta_a": True}), a conversa foi lida pela porta A.
    """
    achados = [p for p in base.tabelas.get("pedidos", []) if p["pedido_id"] == pedido_id]
    if not achados:
        raise KeyError(f"o pedido {pedido_id} não está na cópia do ouro")
    pedido = dict(achados[0])
    dia = pedido["data"]
    lojista_id = pedido["lojista_id"]
    tabelas: dict[str, list[dict]] = {}
    for nome in base.tabelas:
        if nome in ("pedidos", "pares_gemeos", "declaracoes"):
            continue
        if nome in DO_PEDIDO:
            linhas = base.por_pedido.get(pedido_id, {}).get(nome, [])
        else:
            linhas = base.do_lojista(lojista_id, nome)
        tabelas[nome] = cortar(nome, linhas, dia)
    creditos = {c["credito_id"] for c in tabelas.get("creditos_robbin", [])}
    tabelas["parcelas_robbin"] = [p for p in tabelas.get("parcelas_robbin", []) if p["credito_id"] in creditos]
    compras = {c["compra_id"] for c in tabelas.get("compras", [])}
    tabelas["devolucoes"] = [d for d in tabelas.get("devolucoes", []) if d["compra_id"] in compras]
    vendedor = pedido.get("vendedor_id")
    tabelas["declaracoes"] = cortar(
        "declaracoes", [d for d in base.tabelas.get("declaracoes", []) if vendedor and d["vendedor_id"] == vendedor], dia)
    lojista = base.lojista(lojista_id)
    fontes = {}
    for campo in ("valor", "prazo_dias"):
        if pedido.get(campo) is not None:
            fontes[f"pedidos.{campo}"] = BASE
    declarados = dict(declarados or {})
    for campo in ("valor", "prazo_dias"):
        chave = f"pedidos.{campo}"
        if pedido.get(campo) is None and declarados.get(chave) is not None:
            pedido[campo] = declarados[chave]
            fontes[chave] = DECLARADO
    if declarados.get("dependencia.denominador") is not None and not any(
            d.get("denominador") is not None for d in tabelas.get("dependencia", [])):
        tabelas["dependencia"] = [{"pedido_id": pedido_id, "lojista_id": lojista_id,
                                   "denominador": declarados["dependencia.denominador"], "fonte": "declarada"}]
        fontes["dependencia.denominador"] = DECLARADO
    if declarados.get("pedido_produtos") and not tabelas.get("pedido_produtos"):
        tabelas["pedido_produtos"] = [{"pedido_id": pedido_id, "lojista_id": lojista_id, **p}
                                      for p in declarados["pedido_produtos"]]
        fontes["pedido_produtos"] = DECLARADO
    porta_a = bool(declarados.pop("porta_a", False)) or bool(declarados)
    return Ficha(pedido=pedido, dia=dia, lojista=lojista, tabelas=tabelas, base=base, fontes=fontes,
                 afirmacoes=list(declarados.get("afirmacoes", [])), porta_a=porta_a)


# --- A versão da cópia ---------------------------------------------------------

def pasta_da_base(ambiente: str) -> Path:
    """A pasta do conjunto do ambiente, pelo config/<ambiente>.yml (D8), sem passar pela porta de IA."""
    with (RAIZ / "config" / f"{ambiente}.yml").open(encoding="utf-8") as f:
        relativo = ((yaml.safe_load(f) or {}).get("caminhos") or {}).get("base")
    if not relativo:
        raise ouro_local.CopiaDeOutraVersao(f"config/{ambiente}.yml não diz a pasta da base (caminhos.base)")
    pasta = (RAIZ / relativo).resolve()
    if not pasta.is_relative_to((RAIZ / "dados").resolve()) or not pasta.is_dir():
        raise ouro_local.CopiaDeOutraVersao(f"a pasta da base não existe dentro de dados/: {relativo}")
    return pasta


def conferir_copia(ambiente: str, arquivo: Path | None = None) -> dict[str, str]:
    """A cópia local é da base atual e do de-para aprovado? Devolve as marcas; senão, CopiaDeOutraVersao."""
    from carga.prata import impressao_do_de_para
    from preenchimento.perfil import impressao_do_conjunto, ler_conjunto

    arquivos, _ = ler_conjunto(pasta_da_base(ambiente))
    impressao = impressao_do_conjunto(arquivos)
    caminho = RAIZ / "lakehouse" / ambiente / f"de_para_{impressao}.json"
    if not caminho.exists():
        raise ouro_local.CopiaDeOutraVersao(f"não há de-para para a base {impressao}")
    gravado = json.loads(caminho.read_text(encoding="utf-8"))
    if gravado.get("estado") != "aprovado":
        raise ouro_local.CopiaDeOutraVersao(f"o de-para da base {impressao} não está aprovado")
    controle = ouro_local.ler_controle(ambiente, arquivo)
    ouro_local.conferir_versao(controle, impressao, impressao_do_de_para(gravado))
    return controle
