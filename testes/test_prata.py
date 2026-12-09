"""Testes da prata, da quarentena e do ouro da base (fase 5, parte 2), sem rede e sem Databricks.

Confere:
- `pipeline/prata.sql` em dia com o contrato, com uma prata e um ouro por
  tabela e a quarentena numa tabela só;
- as expectativas que saem do contrato (tipo, obrigatória, lista, percentual,
  ligação, chave única) e o caminho do `lojista_id` no ouro;
- os arquivos do de-para que sobem ao pouso (texto sem arredondar, manifesto
  por último);
- a conferência linha a linha do ouro contra o Python;
- a leitura tipada da cópia local e o relatório de qualidade.

Os contratos e as linhas daqui são neutros ('a', 'b', 'x.csv'): só a forma
importa, nunca o conteúdo (nenhum lojista é inventado aqui).
"""

import json
import re
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from avaliacao import indicadores_dados
from carga import conferir_prata, ouro_local, pouso, prata
from motor import contrato as modulo_contrato
from motor.contrato import Contrato, Tipo
from pipeline import gerar_prata
from preenchimento.aplicar import Contagem, LinhaEmQuarentena, Resultado, Saida


def coluna(nome, tipo="código", **extra) -> dict:
    return {"nome": nome, "tipo": tipo, "significado": "x", **extra}


def tabela(nome, colunas, grupo="pedido") -> dict:
    return {"nome": nome, "grupo": grupo, "cada_linha": "x.", "o_que_precisa_existir": "x.", "colunas": colunas}


def mini_contrato() -> Contrato:
    """Um contrato pequeno, com um caso de cada regra."""
    return Contrato.model_validate({
        "versao": 1,
        "listas": {"cor": [{"codigo": "a", "significado": "x"}, {"codigo": "b", "significado": "y"}]},
        "tabelas": [
            tabela("lojistas", [coluna("lojista_id", chave=True, unica=True)], "cadastro"),
            tabela("pedidos", [
                coluna("pedido_id", chave=True, unica=True),
                coluna("lojista_id", chave=True, liga_a="lojistas"),
                coluna("valor", "reais", vazio="x"),
            ]),
            tabela("compras", [
                coluna("compra_id", chave=True),
                coluna("lojista_id", chave=True, liga_a="lojistas"),
                coluna("categoria", "lista fechada", lista="cor"),
                coluna("cancelada", "sim ou não"),
                coluna("taxa", "percentual", vazio="x"),
            ], "distribuidora"),
            tabela("itens", [coluna("pedido_id", chave=True, liga_a="pedidos"), coluna("n", "inteiro", vazio="x")]),
            tabela("declaracoes", [coluna("vendedor_id", chave=True), coluna("data", "data")]),
        ],
        "fora_da_base": [],
        "datas_dos_pedidos": {"primeiro_mes": "2012-06", "regra": "x", "conferido_em": "2026-01-01",
                              "ultimo_mes_publicado": {}},
        "pedidos_a_base": [],
    })


@pytest.fixture(scope="module")
def contrato():
    return modulo_contrato.carregar()


@pytest.fixture
def mini():
    return mini_contrato()


def por_nome(contrato: Contrato, nome: str):
    return next(t for t in contrato.tabelas if t.nome == nome)


# ------------------------------------------------------------ o contrato

def test_so_tres_chaves_sao_unicas(contrato):
    # compra_id e titulo_id se repetem por natureza: itens da mesma compra, partes do mesmo título.
    unicas = {f"{t.nome}.{c.nome}" for t in contrato.tabelas for c in t.colunas if c.unica}
    assert unicas == {"lojistas.lojista_id", "pedidos.pedido_id", "creditos_robbin.credito_id"}


@pytest.mark.parametrize("extra", [{"unica": True}, {"chave": True, "liga_a": "t", "unica": True}])
def test_unica_so_na_chave_da_propria_tabela(extra):
    with pytest.raises(ValueError, match="única"):
        modulo_contrato.Coluna.model_validate(coluna("c", **extra))


# ------------------------------------------------------------ pipeline/prata.sql

def test_prata_sql_em_dia_com_o_contrato(contrato):
    assert gerar_prata.DESTINO.read_text(encoding="utf-8") == gerar_prata.gerar(contrato), (
        "pipeline/prata.sql está velho: rode uv run python -m pipeline.gerar_prata")


def test_uma_prata_e_um_ouro_por_tabela_e_uma_quarentena(contrato):
    sql = gerar_prata.gerar(contrato)
    for t in contrato.tabelas:
        assert sql.count(f"MATERIALIZED VIEW prata.{t.nome} (") == 1
        assert sql.count(f"MATERIALIZED VIEW ouro.{t.nome} (") == 1
        assert sql.count(f"TEMPORARY VIEW conferida_{t.nome} AS") == 1
    # Só as visões materializadas contam na cota; as temporárias não.
    assert sql.count("CREATE OR REFRESH MATERIALIZED VIEW") == 2 * len(contrato.tabelas) + 1
    assert sql.count("MATERIALIZED VIEW quarentena.base") == 1
    assert "STREAMING TABLE" not in sql
    assert sql.count("ON VIOLATION FAIL UPDATE") == len(contrato.tabelas)  # as colunas do contrato


def test_regras_saem_do_contrato(mini):
    nomes = lambda t: [n for n, _ in gerar_prata.regras(por_nome(mini, t), mini)]  # noqa: E731
    assert nomes("pedidos") == ["pedido_id_legivel", "pedido_id_preenchida", "pedido_id_sem_repeticao",
                                "lojista_id_legivel", "lojista_id_preenchida", "lojista_id_liga_a_lojistas",
                                "valor_legivel"]  # valor pode ficar vazio: sem "preenchida"
    compras = dict(gerar_prata.regras(por_nome(mini, "compras"), mini))
    assert "compra_id_sem_repeticao" not in compras  # o código da compra se repete nos itens
    assert compras["categoria_na_lista"] == "categoria IS NULL OR categoria IN ('a', 'b')"
    assert compras["taxa_de_0_a_100"] == "taxa IS NULL OR taxa BETWEEN 0 AND 100"
    sql = gerar_prata.gerar(mini)
    assert ("CONSTRAINT categoria_na_lista EXPECT (NOT array_contains(_motivos, 'categoria_na_lista')) "
            "ON VIOLATION DROP ROW") in sql


def test_a_ligacao_confere_na_prata_do_pai(mini):
    sql = gerar_prata.gerar(mini)
    assert "LEFT JOIN (SELECT DISTINCT pedido_id AS _chave FROM prata.pedidos) l_pedido_id" in sql


def test_chave_unica_repetida_fica_uma_vez_e_conteudo_diferente_vai_para_a_quarentena(mini):
    sql = gerar_prata.gerar(mini)
    inicio = sql.index("CREATE TEMPORARY VIEW conferida_pedidos")
    trecho = sql[inicio:sql.index("CREATE OR REFRESH MATERIALIZED VIEW prata.pedidos")]
    assert "PARTITION BY pedido_id, _conteudo" in trecho and "WHERE _ordem = 1" in trecho
    assert "size(collect_set(_conteudo) OVER (PARTITION BY pedido_id))" in trecho
    inicio = sql.index("CREATE TEMPORARY VIEW conferida_compras")
    assert "_ordem" not in sql[inicio:sql.index("CREATE OR REFRESH MATERIALIZED VIEW prata.compras")]


def test_caminho_do_lojista(mini, contrato):
    caminho = lambda t, c=mini: gerar_prata.caminho_do_lojista(por_nome(c, t), c)  # noqa: E731
    assert caminho("lojistas") == ("lojista_id", "lojistas")
    assert caminho("pedidos") == ("lojista_id", "pedidos")
    assert caminho("itens") == ("pedido_id", "pedidos")
    assert caminho("declaracoes") is None  # do vendedor, sem lojista
    sem_lojista = [t.nome for t in contrato.tabelas if gerar_prata.caminho_do_lojista(t, contrato) is None]
    assert sem_lojista == ["declaracoes"]


def test_ouro_ganha_o_lojista_pela_ligacao(mini):
    sql = gerar_prata.gerar(mini)
    inicio = sql.index("MATERIALIZED VIEW ouro.itens (")
    trecho = sql[inicio:sql.index(";", inicio)]
    assert "lojista_id STRING COMMENT" in trecho
    assert "LEFT JOIN (SELECT DISTINCT pedido_id, lojista_id FROM prata.pedidos) p" in trecho
    assert "lojista_id" not in sql[sql.index("MATERIALIZED VIEW ouro.declaracoes ("):]


@pytest.mark.parametrize("tipo, aceitos, recusados", [
    (Tipo.reais, ["1", "-1.5", "10.25"], ["1.255", "1,5", "1e3", ""]),
    (Tipo.percentual, ["0", "12.345678"], ["1.2345678", "abc"]),
    (Tipo.inteiro, ["0", "-7"], ["1.0", "x"]),
    (Tipo.data, ["2020-01-31"], ["31/01/2020", "2020-1-31"]),
    (Tipo.mes, ["2020-12"], ["2020-13", "2020-1"]),
])
def test_a_forma_de_cada_tipo(tipo, aceitos, recusados):
    forma = re.compile(gerar_prata._FORMA[tipo])
    assert all(forma.search(v) for v in aceitos)
    assert not any(forma.search(v) for v in recusados)


# ------------------------------------------------------------ o que sobe ao pouso

@pytest.mark.parametrize("valor", [Decimal("1.50"), Decimal("100"), Decimal("-0.10"), Decimal("12.345678"),
                                   Decimal("0E-8"), Decimal("1E+2")])
def test_texto_do_decimal_nao_arredonda_e_volta_igual(valor):
    texto = prata.texto(valor)
    assert "E" not in texto and Decimal(texto) == valor


def test_texto_dos_outros_tipos():
    assert prata.texto(True) == "true" and prata.texto(False) == "false"
    assert prata.texto(None) is None and prata.texto(7) == "7" and prata.texto("2020-01-31") == "2020-01-31"
    with pytest.raises(prata.ErroNaPrata):
        prata.texto(1.5)  # float perderia casas


def resultado_neutro() -> Resultado:
    return Resultado(
        tabelas={
            "lojistas": [Saida(1, 2, {"lojista_id": "a"}), Saida(1, 3, {"lojista_id": "b"})],
            "pedidos": [Saida(1, 2, {"pedido_id": "p", "lojista_id": "a", "valor": Decimal("10.5")}),
                        Saida(1, 3, {"pedido_id": "q", "lojista_id": "b", "valor": None})],
            "itens": [Saida(1, 2, {"pedido_id": "p", "n": 3})],
        },
        quarentena=[LinhaEmQuarentena("itens", 1, "i.csv", 3, "n", "não é número")],
        contagens=[Contagem("lojistas", 1, "l.csv", 2, entram=2, saem=2),
                   Contagem("pedidos", 1, "p.csv", 2, entram=2, saem=2),
                   Contagem("itens", 1, "i.csv", 2, entram=2, saem=1, quarentena=1)],
        lidos={}, brutas={("pedidos", 1): {2: {"segredo": "nunca sobe"}}}, erros_de_codigo=[])


def test_arquivos_da_prata(mini):
    arquivos = prata.arquivos(resultado_neutro(), mini)
    assert sorted(arquivos) == ["_quarentena_do_de_para.jsonl", "itens.jsonl", "lojistas.jsonl", "pedidos.jsonl"]
    pedidos = [json.loads(l) for l in arquivos["pedidos.jsonl"].decode("utf-8").splitlines()]
    assert pedidos[0] == {"tabela": "pedidos", "parte": 1, "linha": 2, "arquivo": "p.csv",
                          "valores": {"pedido_id": "p", "lojista_id": "a", "valor": "10.5"}}
    assert pedidos[1]["valores"]["valor"] is None
    [recusada] = [json.loads(l) for l in arquivos["_quarentena_do_de_para.jsonl"].decode("utf-8").splitlines()]
    assert recusada == {"tabela": "itens", "parte": 1, "linha": 3, "arquivo": "i.csv", "coluna": "n",
                        "motivo": "não é número"}
    assert all(b"nunca sobe" not in conteudo for conteudo in arquivos.values())  # as linhas brutas ficam


def test_linha_sem_as_colunas_do_contrato_e_recusada(mini):
    resultado = resultado_neutro()
    resultado.tabelas["itens"][0].valores["sobra"] = "x"
    with pytest.raises(prata.ErroNaPrata, match="sobram"):
        prata.arquivos(resultado, mini)


def test_manifesto_da_prata(mini):
    quando = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    manifesto = prata.manifesto(resultado_neutro(), mini, "b" * 16, "d" * 16, quando)
    assert manifesto["gravado_em"] == "20260102T030405Z"
    assert manifesto["tabelas"] == {"lojistas": 2, "pedidos": 2, "compras": 0, "itens": 1, "declaracoes": 0}
    assert manifesto["quarentena_do_de_para"] == 1 and len(manifesto["contagens"]) == 3


def test_impressao_do_de_para_muda_so_com_o_de_para():
    um = {"de_para": {"a": 1, "b": [1, 2]}, "aprovado_em": "x"}
    outro = {"de_para": {"b": [1, 2], "a": 1}, "aprovado_em": "y"}
    assert prata.impressao_do_de_para(um) == prata.impressao_do_de_para(outro)
    assert prata.impressao_do_de_para(um) != prata.impressao_do_de_para({"de_para": {"a": 2, "b": [1, 2]}})


def test_o_manifesto_da_prata_sobe_por_ultimo(monkeypatch):
    subidos = []
    monkeypatch.setattr(pouso.databricks, "volume", lambda ambiente: f"/Volumes/{ambiente}/pouso/arquivos")
    monkeypatch.setattr(pouso.databricks, "existe", lambda caminho: caminho.endswith("ja.jsonl"))
    monkeypatch.setattr(pouso.databricks, "subir", lambda conteudo, caminho: subidos.append(caminho))
    manifesto = {"impressao_da_base": "b", "impressao_do_de_para": "d", "gravado_em": "20260102T030405Z"}
    raiz = pouso.subir_prata("dev", {"ja.jsonl": b"", "novo.jsonl": b""}, manifesto)
    assert raiz == "/Volumes/dev/pouso/arquivos/prata/b_d"
    assert subidos == ["/Volumes/dev/pouso/arquivos/prata/b_d/novo.jsonl",
                       "/Volumes/dev/pouso/arquivos/manifestos/prata_b_d_20260102T030405Z.json"]


# ------------------------------------------------------------ a cópia local e a conferência

CONTROLE = [("_arquivo", "STRING"), ("_parte", "INT"), ("_linha", "INT"), ("_impressao_da_base", "STRING"),
            ("_impressao_do_de_para", "STRING")]


def origem(arquivo, linha):
    return [arquivo, "1", str(linha), "b" * 16, "d" * 16]


def copia_neutra(destino, pedidos=None, quarentena=None, marcas=None, itens=None):
    """Uma cópia do ouro como o Databricks a devolveria (tudo como texto) para o resultado neutro."""
    tabelas = {
        "lojistas": ([("lojista_id", "STRING")] + CONTROLE,
                     [["a"] + origem("l.csv", 2), ["b"] + origem("l.csv", 3)]),
        "pedidos": ([("pedido_id", "STRING"), ("lojista_id", "STRING"), ("valor", "DECIMAL(18,2)")] + CONTROLE,
                    pedidos if pedidos is not None else [["p", "a", "10.50"] + origem("p.csv", 2),
                                                         ["q", "b", None] + origem("p.csv", 3)]),
        "itens": ([("lojista_id", "STRING"), ("pedido_id", "STRING"), ("n", "BIGINT")] + CONTROLE,
                  itens if itens is not None else [["a", "p", "3"] + origem("i.csv", 2)]),
        "compras": ([("compra_id", "STRING"), ("lojista_id", "STRING"), ("categoria", "STRING"),
                     ("cancelada", "BOOLEAN"), ("taxa", "DECIMAL(18,6)")] + CONTROLE, []),
        "declaracoes": ([("vendedor_id", "STRING"), ("data", "DATE")] + CONTROLE, []),
        "_quarentena_base": ([("tabela", "STRING"), ("onde", "STRING"), ("motivo", "STRING"),
                              ("_valores", "STRING")] + CONTROLE,
                             quarentena if quarentena is not None else [
                                 ["itens", "de-para", "n: não é número", None] + origem("i.csv", 3)]),
        ouro_local.QUALIDADE: ouro_local.tabela_da_qualidade(
            [{"tabela": "pedidos", "expectativa": "valor_legivel", "passaram": 2, "falharam": 0}]),
    }
    ouro_local.gravar(destino, tabelas, marcas or {"impressao_da_base_no_bronze": "b" * 16,
                                                   "impressao_do_de_para": "d" * 16})
    return destino


def test_leitura_tipada_da_copia(tmp_path):
    arquivo = copia_neutra(tmp_path / "ouro.sqlite")
    [p] = ouro_local.linhas("dev", "pedidos", arquivo, pedido_id="p")
    assert p["valor"] == Decimal("10.50") and isinstance(p["valor"], Decimal)
    assert p["_parte"] == 1 and p["lojista_id"] == "a"
    [i] = ouro_local.linhas("dev", "itens", arquivo)
    assert i["n"] == 3
    with pytest.raises(KeyError, match="não tem as colunas"):
        ouro_local.linhas("dev", "pedidos", arquivo, nada="x")
    with pytest.raises(KeyError, match="não tem a tabela"):
        ouro_local.linhas("dev", "sumiu", arquivo)


def test_booleano_volta_como_bool(tmp_path):
    arquivo = tmp_path / "ouro.sqlite"
    ouro_local.gravar(arquivo, {"t": ([("lojista_id", "STRING"), ("ok", "BOOLEAN"), ("d", "DATE")],
                                      [["a", "true", "2020-01-31"], ["a", "false", None]])}, {})
    linhas = ouro_local.linhas("dev", "t", arquivo)
    assert [l["ok"] for l in linhas] == [True, False] and linhas[0]["d"] == "2020-01-31"


def test_do_lojista_traz_so_as_tabelas_com_lojista(tmp_path):
    arquivo = copia_neutra(tmp_path / "ouro.sqlite")
    historico = ouro_local.do_lojista("dev", "a", arquivo)
    assert sorted(historico) == ["compras", "itens", "lojistas", "pedidos"]
    assert [p["pedido_id"] for p in historico["pedidos"]] == ["p"]


def test_copia_inexistente_diz_o_que_rodar(tmp_path):
    with pytest.raises(FileNotFoundError, match="preparar.py dev"):
        ouro_local.linhas("dev", "pedidos", tmp_path / "nada.sqlite")


def test_conferencia_fecha_quando_tudo_bate(tmp_path, mini):
    contas, problemas = conferir_prata.conferir(resultado_neutro(), mini, copia_neutra(tmp_path / "ouro.sqlite"))
    assert problemas == [] and all(not c.problemas for c in contas)
    por_tabela = {c.tabela: c for c in contas}
    assert (por_tabela["pedidos"].do_python, por_tabela["pedidos"].no_ouro) == (2, 2)


def test_conferencia_aponta_valor_diferente_linha_faltando_e_linha_sobrando(tmp_path, mini):
    pedidos = [["p", "a", "10.40"] + origem("p.csv", 2), ["z", "b", None] + origem("p.csv", 9)]
    contas, _ = conferir_prata.conferir(resultado_neutro(), mini, copia_neutra(tmp_path / "o.sqlite", pedidos))
    problemas = next(c for c in contas if c.tabela == "pedidos").problemas
    assert any("chegou diferente em ['valor']" in p for p in problemas)
    assert any("('p.csv', 1, 3) não está no ouro nem na quarentena" in p for p in problemas)
    assert any("1 linha(s) no ouro que o Python não gerou" in p for p in problemas)


def test_conferencia_aceita_a_quarentena_e_a_repetida_por_inteiro(tmp_path, mini):
    resultado = resultado_neutro()
    resultado.tabelas["pedidos"].append(Saida(1, 4, {"pedido_id": "p", "lojista_id": "a",
                                                     "valor": Decimal("10.5")}))  # a linha 2 de novo
    resultado.tabelas["pedidos"].append(Saida(1, 5, {"pedido_id": "r", "lojista_id": "a", "valor": None}))
    recusada = ["pedidos", "expectativa", "pedido_id_sem_repeticao", None] + origem("p.csv", 5)
    de_para = ["itens", "de-para", "n: não é número", None] + origem("i.csv", 3)
    contas, problemas = conferir_prata.conferir(
        resultado, mini, copia_neutra(tmp_path / "o.sqlite", quarentena=[recusada, de_para]))
    pedidos = next(c for c in contas if c.tabela == "pedidos")
    assert pedidos.problemas == [] and problemas == []
    assert (pedidos.do_python, pedidos.no_ouro, pedidos.na_quarentena, pedidos.repetidas) == (4, 2, 1, 1)


def test_conferencia_compara_a_quarentena_do_de_para(tmp_path, mini):
    _, problemas = conferir_prata.conferir(resultado_neutro(), mini,
                                           copia_neutra(tmp_path / "o.sqlite", quarentena=[]))
    assert problemas == ["quarentena do de-para: o Python recusou 1 linha(s), o Databricks tem 0"]


def com_dois_itens_da_mesma_linha() -> Resultado:
    """Uma linha da base que vira duas no de-para (como as atividades de um estabelecimento)."""
    resultado = resultado_neutro()
    resultado.tabelas["itens"].append(Saida(1, 2, {"pedido_id": "p", "n": 4}))
    return resultado


def test_uma_linha_da_base_que_vira_varias_confere_todas(tmp_path, mini):
    duas = [["a", "p", "3"] + origem("i.csv", 2), ["a", "p", "4"] + origem("i.csv", 2)]
    contas, _ = conferir_prata.conferir(com_dois_itens_da_mesma_linha(), mini,
                                        copia_neutra(tmp_path / "o.sqlite", itens=duas))
    itens = next(c for c in contas if c.tabela == "itens")
    assert itens.problemas == [] and (itens.do_python, itens.no_ouro) == (2, 2)
    contas, _ = conferir_prata.conferir(com_dois_itens_da_mesma_linha(), mini,
                                        copia_neutra(tmp_path / "u.sqlite", itens=duas[:1]))
    itens = next(c for c in contas if c.tabela == "itens")
    assert itens.problemas == ["itens: a linha ('i.csv', 1, 2) não está no ouro nem na quarentena"]


def test_a_copia_da_linha_para_cada_lojista_conta_uma_vez(tmp_path, mini):
    para_dois = [["a", "p", "3"] + origem("i.csv", 2), ["b", "p", "3"] + origem("i.csv", 2)]
    contas, _ = conferir_prata.conferir(resultado_neutro(), mini,
                                        copia_neutra(tmp_path / "o.sqlite", itens=para_dois))
    itens = next(c for c in contas if c.tabela == "itens")
    assert itens.problemas == [] and itens.no_ouro == 1


def test_sem_a_copia_por_lojista():
    def linha(lojista, n):
        return {"lojista_id": lojista, "pedido_id": "p", "n": n, "_arquivo": "i.csv", "_parte": 1, "_linha": 2}
    registros = [linha("a", 3), linha("b", 3), linha("a", 4), linha("a", 4)]
    assert [r["n"] for r in ouro_local.sem_a_copia_por_lojista(registros, ["pedido_id", "n"])] == [3, 4, 4]
    # quando o lojista é coluna do contrato, nada é cópia
    assert len(ouro_local.sem_a_copia_por_lojista(registros, ["lojista_id", "pedido_id", "n"])) == 4


# ------------------------------------------------------------ o relatório de qualidade

def test_percentil_pelo_posto_mais_proximo():
    dez = list(range(1, 11))
    assert [indicadores_dados.percentil(dez, p) for p in (10, 50, 90, 95)] == [1, 5, 9, 10]
    assert indicadores_dados.percentil([], 50) is None


def test_relatorio_numa_copia_neutra(tmp_path, mini):
    resultado = resultado_neutro()
    manifesto = prata.manifesto(resultado, mini, "b" * 16, "d" * 16)
    arquivo = copia_neutra(tmp_path / "ouro.sqlite", marcas={
        "impressao_da_base_no_bronze": "b" * 16, "impressao_do_de_para": "d" * 16,
        "manifesto_da_base": json.dumps({"arquivos": [{"nome": "p.csv", "linhas": 2}]}),
        "manifesto_da_prata": json.dumps(manifesto)})
    texto = indicadores_dados.gerar("dev", arquivo, mini)
    for secao in ("## 1. Do arquivo ao ouro", "## 2. Quarentena", "## 3. Expectativas da rodada",
                  "## 4. Perfil da base", "## 5. Os números da política, no perfil"):
        assert secao in texto
    assert "**No de-para (Python):** 1 linha(s)." in texto
    assert "| pedidos | 2 | 0 | 0 | 2 | 2 |" in texto
    assert "- Pedidos neste conjunto: 2." in texto
    assert "| p50 | 10,50 |" in texto
    assert "- Teto por análise em `config/dev.yml`: US$ 0,70." in texto
    destino = indicadores_dados.escrever("dev", arquivo, mini)
    assert destino.name == f"qualidade_{'b' * 16}.md"


def test_compras_na_janela_de_12_meses_antes_do_pedido():
    def compra(codigo, dia, categoria="x", cancelada=False, valor="10"):
        return {"compra_id": codigo, "lojista_id": "a", "data": dia, "categoria": categoria,
                "cancelada": cancelada, "valor_bruto": Decimal(valor)}
    compras = [compra("c1", "2024-03-01"), compra("c1", "2024-03-01"),    # dois itens da mesma compra
               compra("c2", "2024-09-01"), compra("c3", "2024-10-01", cancelada=True),
               compra("c4", "2023-02-28"),                                 # fora: mais de 12 meses antes
               compra("c5", "2024-12-01"),                                 # fora: no dia do pedido
               compra("c6", "2024-06-01", categoria="y", valor="5")]
    pares = indicadores_dados.compras_na_janela([{"lojista_id": "a", "data": "2024-12-01"}], compras)
    assert sorted(pares) == [(1, Decimal("5")), (2, Decimal("30"))]
