"""Porta da fase 4, porta B (D26): perfil, de-para, aplicação, checagens, código da IA e preparação.

Sem rede e sem dado de negócio: os testes usam um contrato abstrato, montado
aqui (tabelas t1 e t2, colunas de uma letra), e textos neutros, como
'01/02/2020' ou '1.234,56'. Nenhum lojista, pedido ou conversa é inventado.
O teste com a base de verdade é a rodada no conjunto de desenvolvimento.
"""

import json
from datetime import date
from decimal import Decimal

import pytest

from ia import configuracao
from ia.porta import Porta, esquema_comum
from ia.tipos import NAO_INFORMADO, Adaptador, Categoria, ErroProvedor, RespostaBruta
from motor.contrato import Contrato, Tipo
from preenchimento import codigo_ia, registro
from preenchimento import de_para as dp
from preenchimento.aplicar import aplicar
from preenchimento.checagens import checar
from preenchimento.perfil import fazer_perfil, ler_conjunto, ler_csv
from preenchimento.preparacao import (APROVADO, JA_APROVADO, PARADO, SEM_IA, Interacao,
                                      carregar_aprovado, preparar_de_para)

# --- Um contrato abstrato, só para os testes ---------------------------------

CONTRATO = Contrato(**{
    "versao": 1,
    "listas": {"l": [{"codigo": "a", "significado": "a"}, {"codigo": "b", "significado": "b"}]},
    "tabelas": [
        {"nome": "t1", "grupo": "cadastro", "cada_linha": "x", "o_que_precisa_existir": "x", "colunas": [
            {"nome": "k", "tipo": "código", "chave": True, "significado": "x"},
            {"nome": "d", "tipo": "data", "significado": "x", "vazio": "x"},
            {"nome": "n", "tipo": "reais", "significado": "x"},
            {"nome": "e", "tipo": "lista fechada", "lista": "l", "significado": "x", "vazio": "x"},
            {"nome": "s", "tipo": "sim ou não", "significado": "x", "vazio": "x"},
            {"nome": "h_ref", "tipo": "código", "codigo_calculado": True, "significado": "x", "vazio": "x"},
        ]},
        {"nome": "t2", "grupo": "cadastro", "cada_linha": "x", "o_que_precisa_existir": "x", "colunas": [
            {"nome": "k", "tipo": "código", "chave": True, "liga_a": "t1", "significado": "x"},
            {"nome": "m", "tipo": "mês", "significado": "x", "vazio": "x"},
            {"nome": "i", "tipo": "inteiro", "significado": "x", "vazio": "x"},
        ]},
    ],
    "fora_da_base": [],
    "datas_dos_pedidos": {"primeiro_mes": "2012-06", "regra": "x", "conferido_em": date(2026, 12, 7),
                          "ultimo_mes_publicado": {}},
    "pedidos_a_base": [],
})

A_CSV = "K;D;N;E;S;H\n1;01/02/2020;1.234,56;p;x;(11) 2345\n2;-;10,00;q;y;\n3;;5,5;p;x;112345\n"
B_CSV = "K,M,I\n1,02/2020,3\n2,03/2020,4\n9,04/2020,5\n"


def escrever(pasta, a=A_CSV, b=B_CSV):
    (pasta / "a.csv").write_text(a, encoding="utf-8")
    (pasta / "b.csv").write_text(b, encoding="utf-8")
    return pasta


SEM_OPCOES = {"sem_pontuacao": False, "emendar_colunas": False, "so_linhas_com_par": False,
              "filtros": [], "mais_recente": None}  # as opções da junção, desligadas


def coluna(nome, origem=(), operacao=None, situacao="vem_da_base", **extra):
    base = dict(coluna=nome, situacao=situacao, origem=[{"arquivo": a, "coluna": c} for a, c in origem],
                operacao=operacao, formato_data=None, separador_decimal=None, separador_milhar=None, fator=None,
                traducao=[], valores_vazios=[], codigo=None, prova=[], somar_so_quando=None,
                explicacao=None)
    base.update(extra)
    return base


def de_para_valido(**troca) -> dict:
    t1 = [
        coluna("k", [("a.csv", "K")], "copiar"),
        coluna("d", [("a.csv", "D")], "ler_data", formato_data="dd/mm/aaaa", valores_vazios=["-"]),
        coluna("n", [("a.csv", "N")], "ler_numero", separador_decimal=",", separador_milhar=".", fator="1"),
        coluna("e", [("a.csv", "E")], "traduzir", traducao=[{"de": "p", "para": "a"}, {"de": "q", "para": "b"}]),
        coluna("s", [("a.csv", "S")], "traduzir", traducao=[{"de": "x", "para": "sim"}, {"de": "y", "para": "nao"}]),
        coluna("h_ref", [("a.csv", "H")], "codigo_calculado"),
    ]
    t2 = [
        coluna("k", [("b.csv", "K")], "copiar"),
        coluna("m", [("b.csv", "M")], "ler_data", formato_data="mm/aaaa"),
        coluna("i", [("b.csv", "I")], "ler_numero", separador_decimal=",", separador_milhar="nenhum", fator="1"),
    ]
    bruto = {"tabelas": [
        {"tabela": "t1", "situacao": "vem_da_base", "arquivo": "a.csv", "juncoes": [], "separar": None, "filtros": [], "agrupamento": None,
         "colunas": t1, "explicacao": None},
        {"tabela": "t2", "situacao": "vem_da_base", "arquivo": "b.csv", "juncoes": [], "separar": None, "filtros": [], "agrupamento": None,
         "colunas": t2, "explicacao": None},
    ], "observacoes": ""}
    for caminho, valor in troca.items():
        tabela, nome, campo = caminho.split("__")
        parte = next(t for t in bruto["tabelas"] if t["tabela"] == tabela)
        alvo = next(c for c in parte["colunas"] if c["coluna"] == nome)
        alvo[campo] = valor
    return bruto


@pytest.fixture
def base_(tmp_path):
    pasta = tmp_path / "base"
    pasta.mkdir()
    return escrever(pasta)


def lido(pasta):
    arquivos, ignorados = ler_conjunto(pasta)
    return arquivos, fazer_perfil(arquivos, ignorados)


# --- Operações ----------------------------------------------------------------

@pytest.mark.parametrize("texto,formato,tipo,esperado", [
    ("01/02/2020", "dd/mm/aaaa", Tipo.data, "2020-02-01"),
    ("01-02-2020", "dd-mm-aaaa", Tipo.data, "2020-02-01"),
    ("01.02.2020", "dd.mm.aaaa", Tipo.data, "2020-02-01"),
    ("2020-02-01", "aaaa-mm-dd", Tipo.data, "2020-02-01"),
    ("2020/02/01", "aaaa/mm/dd", Tipo.data, "2020-02-01"),
    ("20200201", "aaaammdd", Tipo.data, "2020-02-01"),
    ("2020-02-01T10:30:00Z", "aaaa-mm-dd hh:mm", Tipo.data, "2020-02-01"),
    ("01/02/2020 10:30", "dd/mm/aaaa hh:mm", Tipo.data, "2020-02-01"),
    ("02/2020", "mm/aaaa", Tipo.mes, "2020-02"),
    ("2020-02", "aaaa-mm", Tipo.mes, "2020-02"),
    ("01/02/2020", "dd/mm/aaaa", Tipo.mes, "2020-02"),
])
def test_ler_data(texto, formato, tipo, esperado):
    assert dp.ler_data(texto, dp.FormatoData(formato), tipo) == esperado


@pytest.mark.parametrize("texto,formato,tipo", [
    ("31/02/2020", "dd/mm/aaaa", Tipo.data),  # data impossível
    ("2020-02-01", "dd/mm/aaaa", Tipo.data),  # outro formato
    ("02/2020", "mm/aaaa", Tipo.data),  # mês numa coluna de data
])
def test_ler_data_recusa(texto, formato, tipo):
    with pytest.raises(dp.ErroDeValor):
        dp.ler_data(texto, dp.FormatoData(formato), tipo)


@pytest.mark.parametrize("texto,decimal,milhar,fator,esperado", [
    ("1.234,56", ",", ".", "1", "1234.56"),
    ("R$ 1.234,56", ",", ".", "1", "1234.56"),
    ("1,234.56", ".", ",", "1", "1234.56"),
    ("1 234,56", ",", "espaço", "1", "1234.56"),
    ("12345", ",", "nenhum", "0.01", "123.45"),
    ("0,25", ",", "nenhum", "100", "25"),
    ("-3,5", ",", "nenhum", "1", "-3.5"),
    ("7", ",", ".", "1000", "7000"),
])
def test_ler_numero(texto, decimal, milhar, fator, esperado):
    lido = dp.ler_numero(texto, dp.SeparadorDecimal(decimal), dp.SeparadorMilhar(milhar), dp.Fator(fator))
    assert lido == Decimal(esperado)


@pytest.mark.parametrize("texto,decimal,milhar", [
    ("1.5", ",", "."),  # agrupamento de milhar inválido
    ("1,2,3", ",", "nenhum"),  # dois separadores decimais
    ("1.234,56", ",", "nenhum"),  # milhar sem ser declarado
    ("abc", ",", "."),
    ("", ",", "."),
])
def test_ler_numero_recusa(texto, decimal, milhar):
    with pytest.raises(dp.ErroDeValor):
        dp.ler_numero(texto, dp.SeparadorDecimal(decimal), dp.SeparadorMilhar(milhar), dp.Fator("1"))


def test_codigo_calculado_mesmo_valor_mesmo_codigo():
    assert dp.codigo_calculado(["(11) 2345-6789"], "x_ref") == dp.codigo_calculado(["1123456789"], "x_ref")
    assert dp.codigo_calculado(["Á b"], "x_ref") == dp.codigo_calculado(["a-B"], "x_ref")
    assert dp.codigo_calculado(["1123456789"], "x_ref") != dp.codigo_calculado(["1123456789"], "y_ref")
    assert dp.codigo_calculado(["  "], "x_ref") is None
    codigo = dp.codigo_calculado(["1123456789"], "x_ref")
    assert "1123456789" not in codigo and len(codigo) == 16


# --- Perfil -------------------------------------------------------------------

def test_perfil_le_separador_vazios_e_formatos(base_):
    arquivos, perfil = lido(base_)
    a = perfil.arquivo("a.csv")
    assert (a.separador, a.linhas) == (";", 3)
    assert a.coluna("D").vazios == 1 and a.coluna("D").formatos["data dd/mm/aaaa"] == 1
    assert a.coluna("E").todos_os_valores and a.coluna("E").valores == ["p", "q"]
    assert perfil.arquivo("b.csv").separador == ","
    # a mesma base dá a mesma impressão digital; outra base, outra
    assert lido(base_)[1].impressao == perfil.impressao
    (base_ / "b.csv").write_text(B_CSV + "8,05/2020,6\n", encoding="utf-8")
    assert lido(base_)[1].impressao != perfil.impressao


def test_perfil_lista_inteira_so_coluna_de_categoria():
    from preenchimento.perfil import perfil_da_coluna
    unicos = [f"v{i:03d}" for i in range(30)]  # um valor diferente por linha (como um nome)
    assert not perfil_da_coluna("u", unicos).todos_os_valores
    assert perfil_da_coluna("u", unicos).so_o_formato and perfil_da_coluna("u", unicos).valores == ["a999"]
    datas = [f"{d:02d}/01/2020" for d in range(1, 29)]  # datas sem repetição: amostra, mas com os valores
    assert not perfil_da_coluna("d", datas).so_o_formato and len(perfil_da_coluna("d", datas).valores) == 3
    quantias = [str(i % 30) for i in range(90)]  # números repetidos: não é categoria
    assert not perfil_da_coluna("q", quantias).todos_os_valores
    situacoes = ["100", "101"] * 5  # código curto de situação: lista todos
    assert perfil_da_coluna("s", situacoes).todos_os_valores
    repetidos = [f"c{i % 30:02d}" for i in range(60)]  # 30 valores, cada um duas vezes
    assert perfil_da_coluna("c", repetidos).todos_os_valores
    pequena = [f"k{i}" for i in range(20)]  # até 20 valores, lista sempre
    assert perfil_da_coluna("k", pequena).todos_os_valores
    documentos = [f"{i:011d}" for i in range(5)] * 3  # repetidos, mas com cara de documento
    assert not perfil_da_coluna("c", documentos).todos_os_valores
    assert perfil_da_coluna("c", documentos).valores == ["99999999999"]


def test_perfil_diz_quais_formatos_da_lista_leem_a_coluna_inteira():
    """O Python testa cada formato da lista fechada em todos os valores: o preenchedor copia, não adivinha."""
    from preenchimento.perfil import leituras, perfil_da_coluna, texto_do_perfil, Perfil, PerfilArquivo
    assert leituras(["2025-12-08T15:26:29-03:00", "2026-01-02 10:00"]) == ["data aaaa-mm-dd hh:mm"]
    assert leituras(["2026-07-11", "2026-08-09"]) == ["data aaaa-mm-dd"]  # serve também a coluna de mês
    assert leituras(["07/2026"]) == ["data mm/aaaa"]
    assert leituras(["01/02/2020", "13/02/2020"]) == ["data dd/mm/aaaa"]
    assert leituras(["01/02/2020", "2020-02-13"]) == []  # dois formatos misturados: nenhum lê todos
    assert leituras(["1.234,56", "10,00"]) == ["número decimal ',' (milhar: '.')"]
    assert leituras(["12", "300"]) == ["número só com dígitos"]
    assert leituras(["um", "dois"]) == [] and leituras([]) == []
    # só nomes de formato, também numa coluna que mostra só o formato do valor
    documentos = [f"{i:011d}" for i in range(5)] * 3
    coluna = perfil_da_coluna("doc", documentos)
    assert coluna.so_o_formato and coluna.le_como == ["número só com dígitos"]
    datas = perfil_da_coluna("quando", ["2025-12-08T15:26:29-03:00"] * 3)
    perfil = Perfil(impressao="x", arquivos=[PerfilArquivo(nome="a.csv", impressao="x", codificacao="utf-8",
                                                           separador=";", linhas=3, colunas=[datas])], ignorados=[])
    assert "lê como: data aaaa-mm-dd hh:mm" in texto_do_perfil(perfil)


def test_perfil_le_cp1252_e_recusa_cabecalho_repetido(tmp_path):
    (tmp_path / "c.csv").write_bytes("X,Y\nã,1\n".encode("cp1252"))
    assert ler_csv(tmp_path / "c.csv").linhas == [{"X": "ã", "Y": "1"}]
    (tmp_path / "d.csv").write_text("X,X\n1,2\n", encoding="utf-8")
    with pytest.raises(Exception, match="repetidas"):
        ler_csv(tmp_path / "d.csv")


# --- O esquema do de-para não tem lugar para valor ----------------------------

def _textos(no, caminho=""):
    """Todos os campos de texto livre (string sem lista fechada) do esquema, pelo caminho."""
    if "anyOf" in no:
        for opcao in no["anyOf"]:
            yield from _textos(opcao, caminho)
        return
    tipo = no.get("type")
    if tipo == "object":
        for nome, sub in no["properties"].items():
            yield from _textos(sub, f"{caminho}.{nome}" if caminho else nome)
    elif tipo == "array":
        yield from _textos(no["items"], caminho + "[]")
    elif tipo == "string" and "enum" not in no:
        yield caminho


def test_portao_o_de_para_nao_tem_lugar_para_valor():
    """Todo texto livre da resposta é referência conferida, explicação ou o código da exceção."""
    textos = set(_textos(esquema_comum(dp.DePara)))
    conhecidos = set().union(*dp.CAMPOS_DE_TEXTO.values())
    assert textos == conhecidos, f"campos de texto sem classificação: {sorted(textos ^ conhecidos)}"


def test_explicacoes_nunca_sao_aplicadas(base_):
    """Mudar só as explicações não muda nenhum valor do resultado."""
    arquivos, _ = lido(base_)
    um = dp.DePara.model_validate(de_para_valido())
    outro_bruto = de_para_valido()
    outro_bruto["observacoes"] = "qualquer coisa"
    for parte in outro_bruto["tabelas"]:
        parte["explicacao"] = "qualquer coisa"
        for c in parte["colunas"]:
            c["explicacao"] = "99"
    outro = dp.DePara.model_validate(outro_bruto)
    assert aplicar(um, arquivos, CONTRATO).tabelas == aplicar(outro, arquivos, CONTRATO).tabelas


# --- Conferência das referências ---------------------------------------------

def test_de_para_valido_passa(base_):
    _, perfil = lido(base_)
    assert dp.conferir_referencias(dp.DePara.model_validate(de_para_valido()), perfil, CONTRATO) == []


@pytest.mark.parametrize("troca,trecho_do_erro", [
    ({"t1__n__origem": [{"arquivo": "a.csv", "coluna": "Z"}]}, "não existe em"),
    ({"t1__e__traducao": [{"de": "inexistente", "para": "a"}]}, "não está no perfil"),
    ({"t1__e__traducao": [{"de": "p", "para": "fora"}, {"de": "q", "para": "b"}]}, "não está na lista"),
    ({"t1__h_ref__operacao": "copiar"}, "código calculado"),
    ({"t1__k__operacao": "codigo_calculado"}, "colunas de ligação"),
    ({"t1__n__fator": None}, "parâmetros"),
    ({"t1__n__operacao": "ler_data"}, "não serve para o tipo"),
    ({"t1__d__valores_vazios": ["nao_existe"]}, "valor vazio"),
    ({"t1__k__codigo": "col('K')"}, "operação codigo_da_ia"),
])
def test_referencia_que_nao_existe_e_recusada(base_, troca, trecho_do_erro):
    _, perfil = lido(base_)
    erros = dp.conferir_referencias(dp.DePara.model_validate(de_para_valido(**troca)), perfil, CONTRATO)
    assert any(trecho_do_erro in e for e in erros), erros


def test_tabela_e_coluna_faltando_e_filtro_fora_do_perfil(base_):
    _, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][0]["colunas"].pop()  # h_ref some
    bruto["tabelas"][0]["filtros"] = [{"coluna": {"arquivo": "a.csv", "coluna": "E"}, "operador": "igual",
                                      "valores": ["r"], "separador_decimal": None, "separador_milhar": None}]
    del bruto["tabelas"][1]  # t2 some
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, CONTRATO)
    assert any("t2: a tabela não aparece" in e for e in erros)
    assert any("h_ref: a coluna não aparece" in e for e in erros)
    assert any("valor de filtro 'r'" in e for e in erros)


# --- Aplicação e checagens -----------------------------------------------------

def test_aplicar_le_cada_tipo_e_fecha_balanco_e_totais(base_):
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(de_para_valido())
    resultado = aplicar(de_para, arquivos, CONTRATO)
    t1 = resultado.linhas("t1")
    assert t1[0] == {"k": "1", "d": "2020-02-01", "n": Decimal("1234.56"), "e": "a", "s": True,
                     "h_ref": dp.codigo_calculado(["(11) 2345"], "h_ref")}
    assert t1[1]["d"] is None and t1[1]["s"] is False and t1[1]["h_ref"] is None
    assert t1[0]["h_ref"] == t1[2]["h_ref"]  # "(11) 2345" e "112345": o mesmo código
    # a linha com chave 9 em t2 não liga a t1: quarentena
    assert [l["k"] for l in resultado.linhas("t2")] == ["1", "2"]
    assert resultado.linhas("t2")[0] == {"k": "1", "m": "2020-02", "i": 3}
    relatorio = checar(de_para, resultado, CONTRATO, [])
    por_nome = {c.nome: c for c in relatorio.checagens}
    assert por_nome["balanco"].passou and por_nome["totais"].passou
    assert not por_nome["ligacao"].passou and "1 linhas" in por_nome["ligacao"].detalhe
    assert por_nome["datas_e_numeros_lidos"].passou and por_nome["cobertura"].passou


def test_linhas_que_entram_saem_ou_vao_para_quarentena(base_):
    a = A_CSV + "4;99/99/2020;1,00;p;x;\n5;01/01/2020;abc;p;x;\n6;01/01/2020;2,00;r;x;\n7;01/01/2020;;p;x;\n"
    escrever(base_, a=a)
    arquivos, perfil = lido(base_)
    bruto = de_para_valido(**{"t1__e__traducao": [{"de": "p", "para": "a"}, {"de": "q", "para": "b"},
                                                  {"de": "r", "para": "zz"}]})
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO)  # "zz" não está na lista
    bruto = de_para_valido()  # sem tradução para "r": a linha 6 vai para a quarentena
    de_para = dp.DePara.model_validate(bruto)
    resultado = aplicar(de_para, arquivos, CONTRATO)
    relatorio = checar(de_para, resultado, CONTRATO, [])
    por_nome = {c.nome: c for c in relatorio.checagens}
    contagem = next(c for c in resultado.contagens if c.tabela == "t1")
    assert (contagem.entram, contagem.saem, contagem.quarentena) == (7, 3, 4)
    assert por_nome["balanco"].passou
    assert not por_nome["datas_e_numeros_lidos"].passou  # data impossível e número que não se lê
    assert not por_nome["valores_na_lista"].passou  # "r" sem tradução
    assert not por_nome["obrigatorias_preenchidas"].passou  # n vazio
    assert por_nome["totais"].passou  # o que foi lido = o que saiu + o da quarentena
    assert not relatorio.passou


def test_filtro_conta_as_linhas_de_fora_e_juncao_ambigua_vai_para_quarentena(base_):
    (base_ / "c.csv").write_text("K,Z\n1,u\n2,v\n2,w\n", encoding="utf-8")
    arquivos, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][0]["filtros"] = [{"coluna": {"arquivo": "a.csv", "coluna": "E"}, "operador": "igual",
                                      "valores": ["p"], "separador_decimal": None, "separador_milhar": None}]
    bruto["tabelas"][0]["juncoes"] = [{"arquivo": "c.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"}],
                                      "chave_de_la": ["K"], **SEM_OPCOES}]
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    resultado = aplicar(de_para, arquivos, CONTRATO)
    contagem = next(c for c in resultado.contagens if c.tabela == "t1")
    assert (contagem.fora_pelo_filtro, contagem.entram, contagem.saem) == (1, 2, 2)
    bruto["tabelas"][0]["filtros"] = []
    resultado = aplicar(dp.DePara.model_validate(bruto), arquivos, CONTRATO)
    assert any("mais de uma linha" in q.motivo for q in resultado.quarentena)  # a chave 2 aparece duas vezes


def test_tabela_e_coluna_obrigatoria_nao_existe(base_):
    arquivos, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][1] = {"tabela": "t2", "situacao": "nao_existe", "arquivo": None, "juncoes": [], "separar": None,
                           "filtros": [], "agrupamento": None, "colunas": [], "explicacao": None}
    n = next(c for c in bruto["tabelas"][0]["colunas"] if c["coluna"] == "n")
    n.update(coluna("n", situacao="nao_existe"))
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    resultado = aplicar(de_para, arquivos, CONTRATO)
    relatorio = checar(de_para, resultado, CONTRATO, [])
    por_nome = {c.nome: c for c in relatorio.checagens}
    assert por_nome["cobertura"].passou  # declarado "não existe" conta como coberto
    assert not por_nome["obrigatorias_com_origem"].passou
    assert resultado.linhas("t1") == [] and resultado.linhas("t2") == []


# --- Código da IA ---------------------------------------------------------------

@pytest.mark.parametrize("codigo", [
    "__import__('os').system('x')",
    "open('x').read()",
    "col('N').__class__",
    "[x for x in col('N')]",
    "(lambda: col('N'))()",
    "col('N') * 1000",
    "'%s' % col('N')",
    "col('N').replace('', 'x')",
    "col('N').zfill(int(col('N')))",
    "2 ** 10",
    "float(col('Z'))",
    "max(col('N'), key=len)",
    "1234.5",
    "col",
    "col('N') if x else 1",
])
def test_expressao_proibida_e_recusada(codigo):
    assert codigo_ia.conferir_expressao(codigo, {"N"}), codigo


@pytest.mark.parametrize("codigo", [
    "float(col('N').replace('R$', '').replace('.', '').replace(',', '.'))",
    "'a' if col('N').strip().lower().startswith('p') else 'b'",
    "int(col('N')[:4]) * 100 + int(col('N')[5:7])",
    "None if col('N') in ('', '-') else round(float(col('N')), 2)",
])
def test_expressao_permitida_passa(codigo):
    assert codigo_ia.conferir_expressao(codigo, {"N"}) == []


def test_expressao_roda_em_processo_separado():
    saida = codigo_ia.executar("float(col('N').replace(',', '.'))", [{"N": "1,5"}, {"N": "x"}])
    assert saida[0] == (1.5, None)
    assert saida[1][0] is None and "ValueError" in saida[1][1]


def test_expressao_que_passa_do_tempo_e_interrompida():
    with pytest.raises(codigo_ia.TempoEsgotado):
        codigo_ia.executar("col('N')", [{"N": "1"}], tempo_maximo_s=0.001)


def _com_codigo(codigo="float(col('N').replace('.', '').replace(',', '.'))", prova=None):
    tentativa = {"operacao": "ler_numero", "formato_data": None, "separador_decimal": ".",
                 "separador_milhar": "nenhum", "fator": "1", "por_que_falhou": "x"}
    return de_para_valido(**{"t1__n__operacao": "codigo_da_ia", "t1__n__separador_decimal": None,
                             "t1__n__separador_milhar": None, "t1__n__fator": None, "t1__n__codigo": codigo,
                             "t1__n__prova": [tentativa] if prova is None else prova})


def test_codigo_com_prova_verdadeira_passa(base_):
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_com_codigo())
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    erros, conferencias = codigo_ia.conferir_codigos(de_para, arquivos, perfil, CONTRATO)
    assert erros == []
    assert conferencias[0]["conferencia_do_python"][0]["falhas"] == 3  # "1.234,56", "10,00", "5,5"
    # o revisor vê como o perfil lê a coluna de origem: formatos e "lê como", sem nenhum valor
    origem = conferencias[0]["colunas_de_origem"]
    assert [(o["arquivo"], o["coluna"]) for o in origem] == [("a.csv", "N")]
    info = perfil.arquivo("a.csv").coluna("N")
    assert origem[0]["formatos"] == info.formatos and origem[0]["le_como"] == info.le_como
    assert "1.234,56" not in json.dumps(origem, ensure_ascii=False)
    resultado = aplicar(de_para, arquivos, CONTRATO)
    assert [l["n"] for l in resultado.linhas("t1")] == [Decimal("1234.56"), Decimal("10.0"), Decimal("5.5")]


def test_codigo_sem_prova_ou_com_prova_falsa_e_recusado(base_):
    arquivos, perfil = lido(base_)
    sem_prova = dp.DePara.model_validate(_com_codigo(prova=[]))
    assert any("prova" in e for e in dp.conferir_referencias(sem_prova, perfil, CONTRATO))
    falsa = {"operacao": "ler_numero", "formato_data": None, "separador_decimal": ",",
             "separador_milhar": ".", "fator": "1", "por_que_falhou": "x"}
    de_para = dp.DePara.model_validate(_com_codigo(prova=[falsa]))
    erros, _ = codigo_ia.conferir_codigos(de_para, arquivos, perfil, CONTRATO)
    assert any("prova falsa" in e for e in erros)


def test_codigo_que_nao_usa_coluna_e_recusado(base_):
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_com_codigo(codigo="1234.56"))
    erros, _ = codigo_ia.conferir_codigos(de_para, arquivos, perfil, CONTRATO)
    assert any("não usa nenhuma coluna" in e for e in erros)


def test_codigo_nunca_vale_para_ligacao(base_):
    _, perfil = lido(base_)
    bruto = de_para_valido(**{"t1__h_ref__operacao": "codigo_da_ia", "t1__h_ref__codigo": "col('H')"})
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, CONTRATO)
    assert any("código calculado" in e for e in erros)


# --- A preparação, com um provedor de mentira -------------------------------------

SONNET, OPUS = "claude-sonnet-5-5", "claude-opus-5-5"


def bruta(texto):
    return RespostaBruta(texto=texto, modelo_efetivo="de-mentira", stop_reason="end_turn", id_requisicao="r",
                         versao_api=NAO_INFORMADO, tokens_entrada=1000, tokens_saida=500,
                         tokens_raciocinio=NAO_INFORMADO, tokens_cache_leitura=0, tokens_cache_escrita=0,
                         tentativas_sdk_usadas=0, parametros_enviados={}, parametros_efetivos={})


class Roteiro(Adaptador):
    nome = "roteiro"

    def __init__(self, reacoes):
        self.reacoes = {m: list(r) for m, r in reacoes.items()}
        self.entradas: list[str] = []

    def gerar(self, pedido):
        self.entradas.append(pedido.entrada)
        reacao = self.reacoes[pedido.modelo].pop(0)
        if isinstance(reacao, ErroProvedor):
            raise reacao
        return bruta(reacao if isinstance(reacao, str) else json.dumps(reacao))


def porta_de_teste(tmp_path, reacoes, chamadas=10):
    catalogo = configuracao.ler_yaml(configuracao.CATALOGO)
    amb = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / "dev.yml")
    amb["caminhos"] = {"telemetria": str(tmp_path / "telemetria.jsonl"),
                       "orcamento": str(tmp_path / "orcamento.jsonl")}
    amb["orcamento"]["preparacao"] = {"custo_usd": 100.0, "chamadas": chamadas}
    roteiro = Roteiro(reacoes)
    return Porta("dev", adaptadores={"anthropic": roteiro}, configuracao=configuracao.montar(catalogo, amb)), roteiro


def revisao(apontamentos=(), codigos=()):
    return {"apontamentos": list(apontamentos), "codigos": list(codigos), "resumo": "x"}


APONTAMENTO = {"tabela": "t1", "coluna": "n", "problema": "x", "gravidade": "alta", "sugestao": "x"}


class Dono:
    """O dono dos dados de mentira: responde, em ordem, as escolhas do roteiro."""

    def __init__(self, *escolhas):
        self.escolhas = list(escolhas)
        self.perguntas: list[str] = []

    def interacao(self):
        def perguntar(pergunta, opcoes):
            self.perguntas.append(pergunta)
            escolha = self.escolhas.pop(0)
            assert escolha in opcoes
            return escolha
        return Interacao(perguntar=perguntar, mostrar=lambda texto: None)


def preparar(tmp_path, base, reacoes, dono, chamadas=10, sem_modelos=frozenset()):
    porta, roteiro = porta_de_teste(tmp_path, reacoes, chamadas)
    if sem_modelos:
        porta = Porta("dev", adaptadores={"anthropic": roteiro}, configuracao=porta.config,
                      sem_modelos=sem_modelos)
    desfecho = preparar_de_para("dev", porta, dono.interacao(), pasta=base, contrato=CONTRATO,
                                pasta_lakehouse=tmp_path / "lakehouse",
                                arquivo_do_registro=tmp_path / "codigo_da_ia.sqlite")
    return desfecho, roteiro


def test_sem_apontamento_e_checagens_certas_aprova_sozinho(tmp_path, base_):
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")  # sem linha sem ligação
    dono = Dono()
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: [revisao()]}, dono)
    assert desfecho.estado == APROVADO and dono.perguntas == []
    gravado = json.loads(desfecho.caminho.read_text(encoding="utf-8"))
    assert gravado["escolha"]["quem"] == "automática" and gravado["origem"] == "api"
    assert [p["estado"] for p in gravado["passos"]] == ["PERFIL_BRUTO", "DE_PARA", "CHECAGENS", "REVISAO", "APROVADO"]
    assert "<perfil_da_base_bruta>" in roteiro.entradas[0] and "<de_para>" in roteiro.entradas[1]
    # a mesma versão da base não é preparada de novo
    de_novo, _ = preparar(tmp_path, base_, {SONNET: [], OPUS: []}, Dono())
    assert de_novo.estado == JA_APROVADO
    assert carregar_aprovado("dev", gravado["impressao_da_base"], tmp_path / "lakehouse") is not None


def test_apontamento_vai_ao_dono_e_a_escolha_fica_gravada(tmp_path, base_):
    dono = Dono("seguir", "aprovar")  # a base de teste tem uma linha sem ligação: a checagem do pedaço falha
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: [revisao([APONTAMENTO])]}, dono)
    assert desfecho.estado == APROVADO and len(dono.perguntas) == 2
    gravado = json.loads(desfecho.caminho.read_text(encoding="utf-8"))
    assert gravado["escolha"]["quem"] == "dono dos dados"
    assert "DUVIDA_DO_DONO" in [p["estado"] for p in gravado["passos"]]


def test_refazer_manda_a_nota_do_revisor_ao_preenchedor(tmp_path, base_):
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    dono = Dono("refazer")
    reacoes = {SONNET: [de_para_valido(), de_para_valido()], OPUS: [revisao([APONTAMENTO]), revisao()]}
    desfecho, roteiro = preparar(tmp_path, base_, reacoes, dono)
    assert desfecho.estado == APROVADO
    assert "<nota_da_rodada_anterior>" in roteiro.entradas[2] and "Revisor (alta)" in roteiro.entradas[2]


def test_parar_grava_e_nao_aprova(tmp_path, base_):
    dono = Dono("parar")
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: [revisao([APONTAMENTO])]}, dono)
    assert desfecho.estado == PARADO and "parado" in desfecho.caminho.name
    impressao = json.loads(desfecho.caminho.read_text(encoding="utf-8"))["impressao_da_base"]
    assert carregar_aprovado("dev", impressao, tmp_path / "lakehouse") is None


def test_erro_de_referencia_volta_uma_vez_ao_preenchedor_e_depois_ao_dono(tmp_path, base_):
    errado = de_para_valido(**{"t1__n__origem": [{"arquivo": "a.csv", "coluna": "Z"}]})
    dono = Dono("parar")
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [errado, errado], OPUS: []}, dono)
    assert desfecho.estado == PARADO
    assert "O Python recusou" in roteiro.entradas[1] and len(dono.perguntas) == 1


def test_orcamento_estourado_pergunta_e_libera(tmp_path, base_):
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    dono = Dono("liberar")
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: [revisao()]}, dono, chamadas=1)
    assert desfecho.estado == APROVADO and "orçamento" in dono.perguntas[0]


def test_orcamento_estourado_e_parar(tmp_path, base_):
    dono = Dono("parar")
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: [revisao()]}, dono, chamadas=1)
    assert desfecho.estado == PARADO


def test_sem_ia_a_base_espera(tmp_path, base_):
    fora = ErroProvedor(Categoria.trocar, "fora do ar")
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [fora, fora], OPUS: [fora, fora]}, Dono())
    assert desfecho.estado == SEM_IA and desfecho.caminho is None
    assert not (tmp_path / "lakehouse").exists() or not list((tmp_path / "lakehouse").glob("de_para_*"))


def test_codigo_aceito_pelo_revisor_vai_para_o_registro(tmp_path, base_):
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    veredito = {"tabela": "t1", "parte": 1, "coluna": "n", "aceito": True, "motivo": "a prova convence"}
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [_com_codigo()], OPUS: [revisao(codigos=[veredito])]},
                                 Dono())
    assert desfecho.estado == APROVADO
    assert "<codigos_da_ia>" in roteiro.entradas[1] and "prova" in roteiro.entradas[1]
    casos = registro.listar(arquivo=tmp_path / "codigo_da_ia.sqlite")
    assert len(casos) == 1 and casos[0]["estado"] == "a verificar"
    assert (casos[0]["tabela"], casos[0]["coluna"]) == ("t1", "n")
    assert desfecho.registro["codigos_registrados"] == [casos[0]["id"]]


def test_codigo_recusado_pelo_revisor_vira_nao_da_e_vai_ao_dono(tmp_path, base_):
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    veredito = {"tabela": "t1", "parte": 1, "coluna": "n", "aceito": False, "motivo": "x"}
    dono = Dono("parar")
    desfecho, _ = preparar(tmp_path, base_, {SONNET: [_com_codigo()], OPUS: [revisao(codigos=[veredito])]}, dono)
    assert desfecho.estado == PARADO and len(dono.perguntas) == 1
    assert registro.listar(arquivo=tmp_path / "codigo_da_ia.sqlite") == []
    n = next(c for t in desfecho.registro["de_para"]["tabelas"] for c in t["colunas"]
             if t["tabela"] == "t1" and c["coluna"] == "n")
    assert n["situacao"] == "nao_da"


def test_de_para_do_claude_code_vale_em_dev_e_staging_e_nunca_em_prod(tmp_path):
    pasta = tmp_path / "lakehouse"
    pasta.mkdir()
    (pasta / "de_para_x.json").write_text(json.dumps({"estado": APROVADO, "origem": "claude_code"}))
    assert carregar_aprovado("dev", "x", pasta) is not None
    assert carregar_aprovado("staging", "x", pasta) is not None  # C27 revista
    with pytest.raises(Exception, match="fora da API"):
        carregar_aprovado("prod", "x", pasta)
    (pasta / "de_para_x.json").write_text(json.dumps({"estado": APROVADO, "origem": "estrutural"}))
    with pytest.raises(Exception, match="fora da API"):  # o simulado nunca aprova; e, se viesse, só em dev
        carregar_aprovado("staging", "x", pasta)


def test_formato_no_lugar_do_valor_que_identifica():
    from preenchimento.perfil import forma, identifica
    assert forma("123.456.789-00") == "999.999.999-99" and forma("Ab c1") == "Aa a9"
    assert identifica("123.456.789-00") and identifica("12345678") and identifica("Ab c")
    assert not identifica("01/02/2020") and not identifica("1.234,56") and not identifica("150")


def test_valor_de_filtro_nao_pode_vir_de_coluna_so_com_formato():
    from preenchimento.de_para import _valores_listados, Ref
    from preenchimento.perfil import Perfil, PerfilArquivo, PerfilColuna
    coluna = PerfilColuna(nome="n", vazios=0, distintos=30, todos_os_valores=False, so_o_formato=True,
                          valores=["a999"], formatos={"texto": 30})
    perfil = Perfil(impressao="x", arquivos=[PerfilArquivo(nome="f.csv", impressao="y", codificacao="utf-8-sig",
                                                           separador=",", linhas=30, colunas=[coluna])],
                    ignorados=[])
    assert _valores_listados(perfil, Ref(arquivo="f.csv", coluna="n")) == (set(), False)



# --- Pedaços do de-para e execução sem um modelo ------------------------------------

def so_a_tabela(bruto: dict, tabela: str) -> dict:
    return {"tabelas": [t for t in bruto["tabelas"] if t["tabela"] == tabela], "observacoes": ""}


def test_os_pedacos_cobrem_o_contrato_uma_vez_cada():
    from motor import contrato as modulo_contrato
    from preenchimento.preparacao import pedacos_do_contrato
    contrato = modulo_contrato.carregar()
    pedacos = pedacos_do_contrato(contrato)
    todas = [t for _, tabelas in pedacos for t in tabelas]
    assert sorted(todas) == sorted(t.nome for t in contrato.tabelas) and len(todas) == len(set(todas))
    assert "outras" not in [nome for nome, _ in pedacos]


def test_pedaco_pronto_fica_salvo_e_nao_e_pedido_de_novo(tmp_path, base_, monkeypatch):
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    fora = ErroProvedor(Categoria.trocar, "fora do ar")
    inteiro = de_para_valido()
    primeira, roteiro = preparar(tmp_path, base_, {SONNET: [so_a_tabela(inteiro, "t1"), fora, fora],
                                                   OPUS: [fora, fora]}, Dono())
    assert primeira.estado == SEM_IA
    assert [p.name for p in (tmp_path / "lakehouse").glob("pedacos_*/*.json")] == ["p1.json"]
    segunda, roteiro = preparar(tmp_path, base_, {SONNET: [so_a_tabela(inteiro, "t2")], OPUS: [revisao()]}, Dono())
    assert segunda.estado == APROVADO
    assert "só estas tabelas do formato interno: t2" in roteiro.entradas[0]  # o pedaço p1 não foi pedido de novo
    assert "<ligacoes_ja_decididas>" in roteiro.entradas[0]


def test_pedaco_refeito_ve_as_chaves_dos_pedacos_salvos_que_vem_depois(tmp_path, base_, monkeypatch):
    """O p1 é refeito sozinho; o p2, salvo, fica: o p1 precisa saber como o p2 lê a chave k."""
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    inteiro = de_para_valido()
    sem_revisor = frozenset({OPUS})
    primeira, _ = preparar(tmp_path, base_, {SONNET: [so_a_tabela(inteiro, "t1"), so_a_tabela(inteiro, "t2")]},
                           Dono(), sem_modelos=sem_revisor)
    assert primeira.estado == PARADO  # parou antes da revisão, com os dois pedaços salvos
    next((tmp_path / "lakehouse").glob("pedacos_*/p1.json")).unlink()
    _, roteiro = preparar(tmp_path, base_, {SONNET: [so_a_tabela(inteiro, "t1")]}, Dono(), sem_modelos=sem_revisor)
    entrada = roteiro.entradas[0]
    assert "só estas tabelas do formato interno: t1" in entrada
    ligacoes = json.loads(entrada.split("<ligacoes_ja_decididas>")[1].split("</ligacoes_ja_decididas>")[0])
    assert {(l["tabela"], l["coluna"]) for l in ligacoes} == {("t2", "k")}  # só a do p2: a do próprio p1 não


def test_sem_o_modelo_do_revisor_a_preparacao_para_antes_da_revisao(tmp_path, base_):
    """Com --sem-opus, o revisor seria do mesmo modelo do preenchedor: para, sem chamar o Opus."""
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [de_para_valido()], OPUS: []}, Dono("seguir"),
                                 sem_modelos=frozenset({OPUS}))
    assert desfecho.estado == PARADO and "a revisão espera" in desfecho.registro["escolha"]["motivo"]
    assert len(roteiro.entradas) == 1  # só o preenchedor
    assert list((tmp_path / "lakehouse").glob("pedacos_*/*.json"))  # o pedaço ficou salvo


def test_rota_sem_modelo_permitido_responde_sem_ia(tmp_path, base_):
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [], OPUS: []}, Dono(),
                                 sem_modelos=frozenset({OPUS, SONNET}))
    assert desfecho.estado == SEM_IA and roteiro.entradas == []



def test_ate_o_pedaco_para_depois_dele(tmp_path, base_, monkeypatch):
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    porta, roteiro = porta_de_teste(tmp_path, {SONNET: [so_a_tabela(de_para_valido(), "t1")], OPUS: []})
    desfecho = preparar_de_para("dev", porta, Dono().interacao(), pasta=base_, contrato=CONTRATO,
                                pasta_lakehouse=tmp_path / "lakehouse", ate_o_pedaco=1)
    assert desfecho.estado == PARADO and len(roteiro.entradas) == 1
    assert [p.name for p in (tmp_path / "lakehouse").glob("pedacos_*/*.json")] == ["p1.json"]


def test_so_o_pedaco_pede_so_ele(tmp_path, base_, monkeypatch):
    """Pedido só o p2, com o p1 faltando: o p1 não é pedido; o p2 é pedido e salvo, e a preparação para."""
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    inteiro = de_para_valido()
    porta, roteiro = porta_de_teste(tmp_path, {SONNET: [so_a_tabela(inteiro, "t2")], OPUS: []})
    dono = Dono("seguir")  # sem o p1, o t2 pode falhar na ligação: o dono segue
    desfecho = preparar_de_para("dev", porta, dono.interacao(), pasta=base_, contrato=CONTRATO,
                                pasta_lakehouse=tmp_path / "lakehouse", so_o_pedaco=2)
    assert desfecho.estado == PARADO and "o único pedido" in desfecho.registro["escolha"]["motivo"]
    assert len(roteiro.entradas) == 1 and "t2" in roteiro.entradas[0]
    assert [p.name for p in (tmp_path / "lakehouse").glob("pedacos_*/*.json")] == ["p2.json"]


def test_checagem_do_pedaco_que_falha_vai_ao_dono_e_refazer_leva_a_nota(tmp_path, base_, monkeypatch):
    """A base de teste tem uma linha de b.csv sem ligação: o pedaço de t2 falha na checagem."""
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    inteiro = de_para_valido()
    dono = Dono("refazer", "parar")
    porta, roteiro = porta_de_teste(tmp_path, {SONNET: [so_a_tabela(inteiro, "t1"), so_a_tabela(inteiro, "t2"),
                                                        so_a_tabela(inteiro, "t2")], OPUS: []})
    desfecho = preparar_de_para("dev", porta, dono.interacao(), pasta=base_, contrato=CONTRATO,
                                pasta_lakehouse=tmp_path / "lakehouse")
    assert desfecho.estado == PARADO and "checagens do pedaço p2" in desfecho.registro["escolha"]["motivo"]
    assert len(roteiro.entradas) == 3 and len(dono.perguntas) == 2  # p1 passou calado; p2 foi ao dono duas vezes
    assert "Checagem que falhou, ligacao" in roteiro.entradas[2]
    assert "Quarentena por coluna" in roteiro.entradas[2] and "t2.k: 1 de" in roteiro.entradas[2]
    salvos = sorted(p.name for p in (tmp_path / "lakehouse").glob("pedacos_*/*.json"))
    assert salvos == ["p1.json"]  # o pedaço que falhou e foi parado não fica salvo
    p1 = json.loads(next((tmp_path / "lakehouse").glob("pedacos_*/p1.json")).read_text(encoding="utf-8"))
    assert all(c["passou"] for c in p1["checagens"]["checagens"])


def test_seguir_salva_o_pedaco_com_as_falhas(tmp_path, base_, monkeypatch):
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    inteiro = de_para_valido()
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [so_a_tabela(inteiro, "t1"), so_a_tabela(inteiro, "t2")],
                                                   OPUS: []}, Dono("seguir"), sem_modelos=frozenset({OPUS}))
    p2 = json.loads(next((tmp_path / "lakehouse").glob("pedacos_*/p2.json")).read_text(encoding="utf-8"))
    assert not all(c["passou"] for c in p2["checagens"]["checagens"])
    assert desfecho.estado == PARADO and len(roteiro.entradas) == 2


def test_ligacao_com_tabela_de_pedaco_ainda_nao_pedido_nao_conta(base_):
    """Só t2 no de-para: t2.k liga a t1, que nenhum pedaço declarou ainda; nada vai à quarentena por isso."""
    arquivos, _ = lido(base_)
    so_t2 = dp.DePara.model_validate(so_a_tabela(de_para_valido(), "t2"))
    resultado = aplicar(so_t2, arquivos, CONTRATO)
    assert not [q for q in resultado.quarentena if q.motivo.startswith("sem ligação")]
    relatorio = checar(so_t2, resultado, CONTRATO, [], ["t2"])
    assert next(c for c in relatorio.checagens if c.nome == "cobertura").passou  # t1 fica de fora da conta


def test_traduzir_nao_desmente_codigo_que_combina_colunas(base_):
    """Traduzir lê uma coluna só: um código que combina duas (como MEI e Simples) tem a prova aceita."""
    arquivos, perfil = lido(base_)
    traduzir = {"operacao": "traduzir", "formato_data": None, "separador_decimal": None,
                "separador_milhar": None, "fator": None, "por_que_falhou": "precisa de duas colunas"}

    def com(codigo, origem):
        return dp.DePara.model_validate(de_para_valido(**{
            "t1__e__operacao": "codigo_da_ia", "t1__e__traducao": [], "t1__e__codigo": codigo,
            "t1__e__origem": origem, "t1__e__prova": [traduzir]}))
    duas = com("'a' if col('E') == 'p' and col('S') == 'x' else 'b'",
               [{"arquivo": "a.csv", "coluna": "E"}, {"arquivo": "a.csv", "coluna": "S"}])
    erros, _ = codigo_ia.conferir_codigos(duas, arquivos, perfil, CONTRATO)
    assert not any("prova falsa" in e for e in erros)
    uma = com("'a' if col('E') == 'p' else 'b'", [{"arquivo": "a.csv", "coluna": "E"}])
    erros, _ = codigo_ia.conferir_codigos(uma, arquivos, perfil, CONTRATO)
    assert any("prova falsa" in e for e in erros)


# --- Agrupamento: várias linhas viram uma (as mensagens de um pedido) -----------------

def _contrato_com_textos():
    dados = CONTRATO.model_dump(mode="json", by_alias=True)
    dados["tabelas"].append({"nome": "t3", "grupo": "pedido", "cada_linha": "x", "o_que_precisa_existir": "x",
                             "colunas": [
                                 {"nome": "k", "tipo": "código", "chave": True, "liga_a": "t1", "significado": "x"},
                                 {"nome": "texto", "tipo": "texto", "significado": "x"}]})
    dados["datas_dos_pedidos"]["conferido_em"] = "2026-12-07"
    return Contrato(**dados)


def _de_para_com_textos(ordem=True, **troca_t3):
    bruto = de_para_valido()
    t3 = {"tabela": "t3", "situacao": "vem_da_base", "arquivo": "c.csv", "juncoes": [], "separar": None, "filtros": [],
          "agrupamento": {"colunas_do_grupo": ["k"],
                          "ordem": {"arquivo": "c.csv", "coluna": "Q"} if ordem else None,
                          "formato_ordem": "dd/mm/aaaa hh:mm" if ordem else None},
          "colunas": [coluna("k", [("c.csv", "K")], "copiar"),
                      coluna("texto", [("c.csv", "T")], "juntar_textos")],
          "explicacao": None}
    t3.update(troca_t3)
    bruto["tabelas"].append(t3)
    return bruto


C_CSV = ("K,Q,T\n"
         "1,07/12/2026 10:05,dois\n"
         "2,07/12/2026 09:00,outro\n"
         "1,07/12/2026 09:30,um\n"
         "1,07/12/2026 11:00,\n"
         "1,xx,sem hora\n")


def test_agrupamento_junta_os_textos_do_grupo_em_ordem(base_):
    (base_ / "c.csv").write_text(C_CSV, encoding="utf-8")
    contrato = _contrato_com_textos()
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_de_para_com_textos())
    assert dp.conferir_referencias(de_para, perfil, contrato) == []
    resultado = aplicar(de_para, arquivos, contrato)
    linhas = {l["k"]: l["texto"] for l in resultado.linhas("t3")}
    assert linhas == {"1": "um\ndois", "2": "outro"}  # em ordem de hora; o texto vazio não entra
    t3 = next(c for c in resultado.contagens if c.tabela == "t3")
    assert (t3.entram, t3.saem, t3.quarentena, t3.agrupadas) == (5, 2, 1, 2)  # "xx": ordem ilegível
    relatorio = checar(de_para, resultado, contrato, [])
    assert next(c for c in relatorio.checagens if c.nome == "balanco").passou


def test_agrupamento_sem_ordem_usa_a_do_arquivo(base_):
    (base_ / "c.csv").write_text(C_CSV, encoding="utf-8")
    contrato = _contrato_com_textos()
    arquivos, _ = lido(base_)
    resultado = aplicar(dp.DePara.model_validate(_de_para_com_textos(ordem=False)), arquivos, contrato)
    assert {l["k"]: l["texto"] for l in resultado.linhas("t3")}["1"] == "dois\num\nsem hora"


@pytest.mark.parametrize("troca,erro", [
    ({"agrupamento": None}, "juntar_textos só existe numa tabela com agrupamento"),
    ({"agrupamento": {"colunas_do_grupo": ["z"], "ordem": None, "formato_ordem": None}}, "coluna do grupo"),
    ({"agrupamento": {"colunas_do_grupo": ["k"], "ordem": {"arquivo": "c.csv", "coluna": "Q"}, "formato_ordem": None}},
     "a ordem do agrupamento precisa"),
    ({"agrupamento": {"colunas_do_grupo": ["k"], "ordem": {"arquivo": "c.csv", "coluna": "NAO"},
                      "formato_ordem": "dd/mm/aaaa hh:mm"}}, "NAO"),
])
def test_agrupamento_errado_e_recusado(base_, troca, erro):
    (base_ / "c.csv").write_text(C_CSV, encoding="utf-8")
    _, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_de_para_com_textos(**troca))
    assert any(erro in e for e in dp.conferir_referencias(de_para, perfil, _contrato_com_textos()))


def test_numa_tabela_agrupada_outra_operacao_e_recusada(base_):
    (base_ / "c.csv").write_text(C_CSV, encoding="utf-8")
    _, perfil = lido(base_)
    bruto = _de_para_com_textos()
    bruto["tabelas"][-1]["colunas"][1]["operacao"] = "copiar"
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, _contrato_com_textos())
    assert any("a coluna é do grupo, junta textos ou soma" in e for e in erros)



def test_grupo_sem_nenhum_texto_vai_para_a_quarentena(base_):
    (base_ / "c.csv").write_text("K,Q,T\n1,07/12/2026 10:05,\n1,07/12/2026 10:06,\n", encoding="utf-8")
    contrato = _contrato_com_textos()
    arquivos, _ = lido(base_)
    resultado = aplicar(dp.DePara.model_validate(_de_para_com_textos()), arquivos, contrato)
    t3 = next(c for c in resultado.contagens if c.tabela == "t3")
    assert resultado.linhas("t3") == [] and (t3.saem, t3.quarentena, t3.agrupadas) == (0, 1, 1)



def test_juncao_em_cadeia_usa_chave_de_arquivo_ja_ligado(base_):
    """a.csv liga a c.csv pela K; c.csv liga a d.csv pela coluna J, que só existe em c.csv."""
    (base_ / "c.csv").write_text("K,J\n1,x\n2,y\n3,x\n", encoding="utf-8")
    (base_ / "d.csv").write_text("J,V\nx,10\ny,20\n", encoding="utf-8")
    arquivos, perfil = lido(base_)
    bruto = de_para_valido(**{"t1__n__origem": [{"arquivo": "d.csv", "coluna": "V"}]})
    bruto["tabelas"][0]["juncoes"] = [
        {"arquivo": "c.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"}], "chave_de_la": ["K"], **SEM_OPCOES},
        {"arquivo": "d.csv", "chave_daqui": [{"arquivo": "c.csv", "coluna": "J"}], "chave_de_la": ["J"], **SEM_OPCOES}]
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    assert [l["n"] for l in aplicar(de_para, arquivos, CONTRATO).linhas("t1")] == [
        Decimal("10"), Decimal("20"), Decimal("10")]
    fora_de_ordem = dict(bruto, tabelas=[dict(bruto["tabelas"][0], juncoes=bruto["tabelas"][0]["juncoes"][::-1]),
                                         bruto["tabelas"][1]])
    erros = dp.conferir_referencias(dp.DePara.model_validate(fora_de_ordem), perfil, CONTRATO)
    assert any("num já ligado antes" in e for e in erros)



def test_tentativa_que_nao_serve_ao_tipo_nao_derruba_a_prova(base_):
    arquivos, perfil = lido(base_)
    copiar = {"operacao": "copiar", "formato_data": None, "separador_decimal": None,
              "separador_milhar": None, "fator": None, "por_que_falhou": "não se aplica"}
    valida = {"operacao": "ler_numero", "formato_data": None, "separador_decimal": ".",
              "separador_milhar": "nenhum", "fator": "1", "por_que_falhou": "x"}
    erros, conferencias = codigo_ia.conferir_codigos(
        dp.DePara.model_validate(_com_codigo(prova=[valida, copiar])), arquivos, perfil, CONTRATO)
    assert erros == [] and conferencias[0]["conferencia_do_python"][1]["nao_se_aplica_ao_tipo"]
    erros, _ = codigo_ia.conferir_codigos(
        dp.DePara.model_validate(_com_codigo(prova=[copiar])), arquivos, perfil, CONTRATO)
    assert any("nenhuma operação da lista que sirva" in e for e in erros)


# --- Tradução do vazio e chave de várias colunas --------------------------------------

def test_traduzir_o_vazio_so_quando_o_perfil_mostra_vazios(tmp_path, base_):
    """Sem marca = não: a célula vazia ganha tradução própria; um traço (valores_vazios) segue vazio."""
    sem_marca = "K;D;N;E;S;H\n1;01/02/2020;1,00;p;x;1\n2;01/02/2020;1,00;q;;2\n3;01/02/2020;1,00;q;-;3\n"
    pasta = tmp_path / "vazios"
    pasta.mkdir()
    arquivos, perfil = lido(escrever(pasta, a=sem_marca))
    bruto = de_para_valido(t1__s__traducao=[{"de": "x", "para": "sim"}, {"de": "", "para": "nao"}],
                           t1__s__valores_vazios=["-"], t1__d__valores_vazios=[])
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    linhas = aplicar(de_para, arquivos, CONTRATO).linhas("t1")
    assert [l["s"] for l in linhas] == [True, False, None]
    # na base de sempre, a coluna S não tem vazios: a tradução do vazio é recusada
    _, perfil_sem_vazios = lido(base_)
    erros = dp.conferir_referencias(dp.DePara.model_validate(de_para_valido(
        t1__s__traducao=[{"de": "x", "para": "sim"}, {"de": "y", "para": "nao"}, {"de": "", "para": "nao"}])),
        perfil_sem_vazios, CONTRATO)
    assert any("tradução do vazio" in e for e in erros)


def test_juncao_com_chave_de_duas_colunas(base_):
    """K sozinha repete do outro lado (2 aparece duas vezes); K + E é única."""
    (base_ / "c.csv").write_text("K,E,Z\n1,p,u\n2,q,v\n2,p,w\n3,p,z\n", encoding="utf-8")
    arquivos, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][0]["juncoes"] = [{"arquivo": "c.csv",
                                      "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"},
                                                      {"arquivo": "a.csv", "coluna": "E"}],
                                      "chave_de_la": ["K", "E"], **SEM_OPCOES}]
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    resultado = aplicar(de_para, arquivos, CONTRATO)
    assert not any("mais de uma linha" in q.motivo for q in resultado.quarentena)
    bruto["tabelas"][0]["juncoes"][0]["chave_de_la"] = ["K"]  # número de colunas diferente dos dois lados
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, CONTRATO)
    assert any("mesmo número de colunas" in e for e in erros)


# --- Rodar sem ninguém no terminal ------------------------------------------------------

def test_opus_so_na_revisao(tmp_path):
    porta, _ = porta_de_teste(tmp_path, {})
    sem = Porta("dev", adaptadores={"anthropic": Roteiro({})}, configuracao=porta.config,
                sem_modelos=frozenset({OPUS}), liberados_nos_niveis=frozenset({"revisor_base"}))
    assert [p.modelo for p in sem.config.rota("preenchedor_base")] == [SONNET]
    assert [p.modelo for p in sem.config.rota("revisor_base")][0] == OPUS


def test_pergunta_respondida_por_arquivo(tmp_path, monkeypatch):
    import threading
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "ESPERA_POR_RESPOSTA_S", 0.01)
    pasta = tmp_path / "respostas"
    interacao = preparacao.por_arquivo(pasta)

    def responder():
        while not (pasta / "pergunta.json").exists():
            pass
        (pasta / "resposta.txt").write_text("talvez", encoding="utf-8")  # fora das opções: ignorada
        while (pasta / "resposta.txt").exists():
            pass
        (pasta / "resposta.txt").write_text("seguir\n", encoding="utf-8")

    threading.Thread(target=responder, daemon=True).start()
    assert interacao.perguntar("Refazer, seguir ou parar?", ["refazer", "seguir", "parar"]) == "seguir"
    assert not (pasta / "pergunta.json").exists() and not (pasta / "resposta.txt").exists()


# --- Somar no grupo: várias linhas viram uma, com a soma (a dívida por operação) ---------

def _contrato_com_soma():
    dados = CONTRATO.model_dump(mode="json", by_alias=True)
    dados["tabelas"].append({"nome": "t4", "grupo": "cadastro", "cada_linha": "x", "o_que_precisa_existir": "x",
                             "colunas": [
                                 {"nome": "k", "tipo": "código", "chave": True, "liga_a": "t1", "significado": "x"},
                                 {"nome": "m", "tipo": "mês", "significado": "x"},
                                 {"nome": "total", "tipo": "reais", "significado": "x"},
                                 {"nome": "parte", "tipo": "reais", "significado": "x"}]})
    dados["datas_dos_pedidos"]["conferido_em"] = "2026-12-07"
    return Contrato(**dados)


def _de_para_com_soma(**troca_t4):
    bruto = de_para_valido()
    numero = dict(separador_decimal=",", separador_milhar="nenhum", fator="1")
    t4 = {"tabela": "t4", "situacao": "vem_da_base", "arquivo": "e.csv", "juncoes": [], "separar": None, "filtros": [],
          "agrupamento": {"colunas_do_grupo": ["k", "m"], "ordem": None, "formato_ordem": None},
          "colunas": [coluna("k", [("e.csv", "K")], "copiar"),
                      coluna("m", [("e.csv", "M")], "ler_data", formato_data="aaaa-mm-dd"),
                      coluna("total", [("e.csv", "V")], "somar", **numero),
                      coluna("parte", [("e.csv", "V")], "somar", **numero,
                             somar_so_quando={"coluna": {"arquivo": "e.csv", "coluna": "F"},
                                              "operador": "em", "valores": ["b", "c"], "separador_decimal": None, "separador_milhar": None})],
          "explicacao": None}
    t4.update(troca_t4)
    bruto["tabelas"].append(t4)
    return bruto


E_CSV = ("K;M;F;V\n"
         "1;2020-02-10;a;10,00\n"
         "1;2020-02-20;b;5,50\n"
         "1;2020-03-01;a;1,00\n"
         "2;2020-02-05;c;7,00\n"
         "2;2020-02-06;a;0,25\n")


def test_somar_no_grupo_de_duas_colunas_e_so_as_linhas_do_filtro(base_):
    (base_ / "e.csv").write_text(E_CSV, encoding="utf-8")
    contrato = _contrato_com_soma()
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_de_para_com_soma())
    assert dp.conferir_referencias(de_para, perfil, contrato) == []
    resultado = aplicar(de_para, arquivos, contrato)
    linhas = {(l["k"], l["m"]): (l["total"], l["parte"]) for l in resultado.linhas("t4")}
    assert linhas == {("1", "2020-02"): (Decimal("15.50"), Decimal("5.50")),
                      ("1", "2020-03"): (Decimal("1.00"), Decimal("0")),  # nenhuma linha do filtro: zero
                      ("2", "2020-02"): (Decimal("7.25"), Decimal("7.00"))}
    t4 = next(c for c in resultado.contagens if c.tabela == "t4")
    assert (t4.entram, t4.saem, t4.quarentena, t4.agrupadas) == (5, 3, 0, 2)
    relatorio = checar(de_para, resultado, contrato, [])
    assert {c.nome: c.passou for c in relatorio.checagens}["totais"]
    assert {c.nome: c.passou for c in relatorio.checagens}["balanco"]


@pytest.mark.parametrize("troca,erro", [
    ({"agrupamento": None}, "somar só existe numa tabela com agrupamento"),
    ({"agrupamento": {"colunas_do_grupo": [], "ordem": None, "formato_ordem": None}}, "ao menos uma coluna do grupo"),
    ({"agrupamento": {"colunas_do_grupo": ["k", "total"], "ordem": None, "formato_ordem": None}},
     "não junta textos nem soma"),
])
def test_soma_errada_e_recusada(base_, troca, erro):
    (base_ / "e.csv").write_text(E_CSV, encoding="utf-8")
    _, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_de_para_com_soma(**troca))
    assert any(erro in e for e in dp.conferir_referencias(de_para, perfil, _contrato_com_soma()))


def test_filtro_da_soma_e_conferido_como_os_outros(base_):
    (base_ / "e.csv").write_text(E_CSV, encoding="utf-8")
    _, perfil = lido(base_)
    bruto = _de_para_com_soma()
    parte = bruto["tabelas"][-1]["colunas"][3]
    parte["somar_so_quando"]["valores"] = ["z"]  # não está no perfil
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, _contrato_com_soma())
    assert any("'z' não está entre os valores do perfil" in e for e in erros)
    bruto = _de_para_com_soma()
    bruto["tabelas"][-1]["colunas"][2].update(operacao="ler_numero",
                                              somar_so_quando=parte["somar_so_quando"])
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, _contrato_com_soma())
    assert any("somar_so_quando só existe na operação somar" in e for e in erros)


# --- Junção: só os dígitos da chave, e só as linhas com par ---------------------------

F_CSV = "DOC;X\n(1);um\n(3);tres\n"  # o outro lado, com pontuação, e só os lojistas 1 e 3


def _de_para_com_juncao(**opcoes):
    bruto = de_para_valido(**{"t1__e__origem": [{"arquivo": "f.csv", "coluna": "X"}],
                              "t1__e__traducao": [{"de": "um", "para": "a"}, {"de": "tres", "para": "b"}]})
    bruto["tabelas"][0]["juncoes"] = [{"arquivo": "f.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"}],
                                      "chave_de_la": ["DOC"], **{**SEM_OPCOES, **opcoes}}]
    return bruto


def test_juncao_sem_pontuacao_e_so_linhas_com_par(base_):
    (base_ / "f.csv").write_text(F_CSV, encoding="utf-8")
    arquivos, perfil = lido(base_)
    sem = dp.DePara.model_validate(_de_para_com_juncao())
    assert dp.conferir_referencias(sem, perfil, CONTRATO) == []
    assert [l["e"] for l in aplicar(sem, arquivos, CONTRATO).linhas("t1")] == [None, None, None]  # "(1)" ≠ "1"
    com = dp.DePara.model_validate(_de_para_com_juncao(sem_pontuacao=True, so_linhas_com_par=True))
    resultado = aplicar(com, arquivos, CONTRATO)
    assert {l["k"]: l["e"] for l in resultado.linhas("t1")} == {"1": "a", "3": "b"}
    t1 = next(c for c in resultado.contagens if c.tabela == "t1")
    assert (t1.entram, t1.saem, t1.fora_pela_juncao) == (2, 2, 1)  # o lojista 2 não tem par: fica fora
    relatorio = checar(com, resultado, CONTRATO, [])
    assert "1 fora por não ter par numa junção" in next(c for c in relatorio.checagens if c.nome == "balanco").detalhe


def test_juncao_so_com_par_que_esvazia_a_parte_falha(base_):
    (base_ / "f.csv").write_text("DOC;X\n7;um\n8;tres\n", encoding="utf-8")
    arquivos, _ = lido(base_)
    de_para = dp.DePara.model_validate(_de_para_com_juncao(so_linhas_com_par=True))
    resultado = aplicar(de_para, arquivos, CONTRATO)
    juncoes = next(c for c in checar(de_para, resultado, CONTRATO, []).checagens if c.nome == "juncoes")
    assert not juncoes.passou and "formatos diferentes" in juncoes.exemplos[0]


# --- Lacunas fechadas em 2026-12-08 (D26 revista): separar, junção emendada e com filtro, vazio de junção ---

def _t2_separado(separador="|", **extra):
    bruto = de_para_valido()
    t2 = bruto["tabelas"][1]
    t2.update(arquivo="g.csv", separar={"coluna": {"arquivo": "g.csv", "coluna": "K"}, "separador": separador},
              **extra)
    for c in t2["colunas"]:
        c["origem"] = [{"arquivo": "g.csv", "coluna": r["coluna"]} for r in c["origem"]]
    return bruto


def test_separar_uma_celula_em_varias_linhas(base_):
    (base_ / "g.csv").write_text("K;M;I\n1| 2|;02/2020;3\n3;03/2020;4\n", encoding="utf-8")
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_t2_separado())
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    resultado = aplicar(de_para, arquivos, CONTRATO)
    assert [(l["k"], l["i"]) for l in resultado.linhas("t2")] == [("1", 3), ("2", 3), ("3", 4)]  # o pedaço vazio não vira linha
    t2 = next(c for c in resultado.contagens if c.tabela == "t2")
    assert (t2.linhas_do_arquivo, t2.separadas, t2.entram, t2.saem) == (2, 1, 3, 3)
    balanco = next(c for c in checar(de_para, resultado, CONTRATO, []).checagens if c.nome == "balanco")
    assert balanco.passou and "1 linhas a mais vieram de células separadas" in balanco.detalhe


def test_separar_errado_e_recusado(base_):
    (base_ / "g.csv").write_text("K;M;I\n1|2;02/2020;3\n", encoding="utf-8")
    _, perfil = lido(base_)
    agrupado = _t2_separado(agrupamento={"colunas_do_grupo": ["k"], "ordem": None, "formato_ordem": None})
    erros = dp.conferir_referencias(dp.DePara.model_validate(agrupado), perfil, CONTRATO)
    assert any("separar e agrupar na mesma parte" in e for e in erros)
    fora = _t2_separado()
    fora["tabelas"][1]["separar"]["coluna"] = {"arquivo": "a.csv", "coluna": "K"}  # arquivo que a parte não usa
    erros = dp.conferir_referencias(dp.DePara.model_validate(fora), perfil, CONTRATO)
    assert any("(separar)" in e and "não é o da tabela" in e for e in erros)
    with pytest.raises(Exception):
        dp.DePara.model_validate(_t2_separado(separador="tab"))  # fora da lista de sinais


H_CSV = "DOC;X;DEL\n1-p;um;\n2.Q;tres;\n2 q;tres;*\n"  # a chave partida em K + E do outro lado; uma linha apagada


def _de_para_emendado(**opcoes):
    bruto = de_para_valido(**{"t1__e__origem": [{"arquivo": "h.csv", "coluna": "X"}],
                              "t1__e__traducao": [{"de": "um", "para": "a"}, {"de": "tres", "para": "b"}]})
    juncao = {"arquivo": "h.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"},
                                                  {"arquivo": "a.csv", "coluna": "E"}],
              "chave_de_la": ["DOC"], **{**SEM_OPCOES, "sem_pontuacao": True, "emendar_colunas": True, **opcoes}}
    bruto["tabelas"][0]["juncoes"] = [juncao]
    return bruto


def test_juncao_emendada_sem_pontuacao_e_com_filtro(base_):
    (base_ / "h.csv").write_text(H_CSV, encoding="utf-8")
    arquivos, perfil = lido(base_)
    sem_filtro = dp.DePara.model_validate(_de_para_emendado())
    assert dp.conferir_referencias(sem_filtro, perfil, CONTRATO) == []
    resultado = aplicar(sem_filtro, arquivos, CONTRATO)
    # "2" + "q" = "2Q" aparece duas vezes do outro lado (uma apagada): a linha vai para a quarentena
    assert any(q.linha == 3 and "mais de uma linha" in q.motivo for q in resultado.quarentena)
    filtro = {"coluna": {"arquivo": "h.csv", "coluna": "DEL"}, "operador": "vazio", "valores": [], "separador_decimal": None, "separador_milhar": None}
    com_filtro = dp.DePara.model_validate(_de_para_emendado(filtros=[filtro]))
    assert dp.conferir_referencias(com_filtro, perfil, CONTRATO) == []
    resultado = aplicar(com_filtro, arquivos, CONTRATO)
    assert {l["k"]: l["e"] for l in resultado.linhas("t1")} == {"1": "a", "2": "b", "3": None}  # "3p" não tem par
    assert not [q for q in resultado.quarentena if q.tabela == "t1"]  # (t2 tem o 9 sem ligação, da base de teste)


def test_juncao_emendada_e_filtro_da_juncao_conferidos(base_):
    (base_ / "h.csv").write_text(H_CSV, encoding="utf-8")
    _, perfil = lido(base_)
    sem_emendar = _de_para_emendado(emendar_colunas=False)  # duas colunas daqui, uma de lá
    erros = dp.conferir_referencias(dp.DePara.model_validate(sem_emendar), perfil, CONTRATO)
    assert any("mesmo número de colunas" in e for e in erros)
    filtro_de_outro = {"coluna": {"arquivo": "a.csv", "coluna": "S"}, "operador": "igual", "valores": ["x"], "separador_decimal": None, "separador_milhar": None}
    erros = dp.conferir_referencias(dp.DePara.model_validate(_de_para_emendado(filtros=[filtro_de_outro])),
                                    perfil, CONTRATO)
    assert any("só olha colunas de 'h.csv'" in e for e in erros)
    filtro_sem_valor = {"coluna": {"arquivo": "h.csv", "coluna": "DEL"}, "operador": "igual", "valores": ["#"], "separador_decimal": None, "separador_milhar": None}
    erros = dp.conferir_referencias(dp.DePara.model_validate(_de_para_emendado(filtros=[filtro_sem_valor])),
                                    perfil, CONTRATO)
    assert any("'#' não está entre os valores do perfil" in e for e in erros)


def _sim_ou_nao_da_juncao(**opcoes):
    bruto = de_para_valido(**{"t1__s__origem": [{"arquivo": "f.csv", "coluna": "X"}],
                              "t1__s__traducao": [{"de": "um", "para": "sim"}, {"de": "", "para": "nao"}]})
    bruto["tabelas"][0]["juncoes"] = [{"arquivo": "f.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"}],
                                      "chave_de_la": ["DOC"], **{**SEM_OPCOES, **opcoes}}]
    return bruto


def test_traduzir_o_vazio_que_vem_de_uma_juncao_sem_par(base_):
    (base_ / "f.csv").write_text("DOC;X\n1;um\n", encoding="utf-8")  # sem vazios: só o lojista 1 aparece
    arquivos, perfil = lido(base_)
    de_para = dp.DePara.model_validate(_sim_ou_nao_da_juncao())
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    assert {l["k"]: l["s"] for l in aplicar(de_para, arquivos, CONTRATO).linhas("t1")} == {
        "1": True, "2": False, "3": False}
    so_com_par = dp.DePara.model_validate(_sim_ou_nao_da_juncao(so_linhas_com_par=True))
    erros = dp.conferir_referencias(so_com_par, perfil, CONTRATO)
    assert any("tradução do vazio" in e for e in erros)  # sem par, a linha sai: o vazio não vem da junção
    no_arquivo_da_tabela = dp.DePara.model_validate(de_para_valido(
        t1__s__traducao=[{"de": "x", "para": "sim"}, {"de": "", "para": "nao"}]))
    erros = dp.conferir_referencias(no_arquivo_da_tabela, perfil, CONTRATO)
    assert any("tradução do vazio" in e for e in erros)  # S, de a.csv, não tem vazios


# --- O perfil: documento escrito e a lista do dono dos dados ---------------------------------------

def test_perfil_esconde_documento_escrito_mesmo_com_poucos_valores(base_):
    (base_ / "j.csv").write_text(
        "DOC;FONE;COND\n111.111.111-11;+00 00 0000-0000;021/042/063\n222.222.222-22;+00 00 0000-0001;021\n",
        encoding="utf-8")
    _, perfil = lido(base_)
    j = perfil.arquivo("j.csv")
    assert j.coluna("DOC").so_o_formato and j.coluna("DOC").valores == ["999.999.999-99"]
    assert j.coluna("FONE").so_o_formato
    assert j.coluna("COND").todos_os_valores  # só barras: um código, não um documento


def test_perfil_mostra_inteiras_as_colunas_da_lista_do_dono(base_):
    descricoes = "\n".join(f"ITEM {i:03d} TIPO X;{40000000 + i}" for i in range(70))
    (base_ / "p.csv").write_text("DESC;NCM\n" + descricoes + "\n", encoding="utf-8")
    arquivos, ignorados = ler_conjunto(base_)
    sem_lista = fazer_perfil(arquivos, ignorados).arquivo("p.csv")
    assert not sem_lista.coluna("DESC").todos_os_valores and sem_lista.coluna("NCM").so_o_formato
    com_lista = fazer_perfil(arquivos, ignorados, {("p.csv", "DESC"), ("p.csv", "NCM")}).arquivo("p.csv")
    for nome in ("DESC", "NCM"):
        c = com_lista.coluna(nome)
        assert c.da_lista_do_dono and c.todos_os_valores and not c.so_o_formato and len(c.valores) == 70
    with pytest.raises(Exception, match="p.csv:OUTRA não existe na base"):
        fazer_perfil(arquivos, ignorados, {("p.csv", "OUTRA")})
    (base_ / "q.csv").write_text("DOC\n111.111.111-11\n", encoding="utf-8")
    arquivos, ignorados = ler_conjunto(base_)
    with pytest.raises(Exception, match="q.csv:DOC tem CPF ou CNPJ"):
        fazer_perfil(arquivos, ignorados, {("q.csv", "DOC")})


def test_a_lista_do_perfil_vem_da_configuracao_do_ambiente():
    config = configuracao.carregar("dev")
    lista = {(c.arquivo, c.coluna) for c in config.ambiente.perfil.mostrar_inteiras}
    assert lista and all(arquivo and coluna for arquivo, coluna in lista)
    assert configuracao.carregar("prod").ambiente.perfil.mostrar_inteiras == []  # escrita antes da rodada final (D8)


# --- As respostas do dono dos dados (2026-12-08): mais recente, telefone e conta, orientações ---

C_DATADO = "K;DATA;X\n1;01/01/2020;um\n1;15/01/2020;tres\n1;01/03/2020;um\n2;01/01/2020;um\n2;01/01/2020;tres\n"


def _de_para_mais_recente(mais_recente):
    bruto = de_para_valido(**{"t1__e__origem": [{"arquivo": "c.csv", "coluna": "X"}],
                              "t1__e__traducao": [{"de": "um", "para": "a"}, {"de": "tres", "para": "b"}]})
    bruto["tabelas"][0]["juncoes"] = [{"arquivo": "c.csv", "chave_daqui": [{"arquivo": "a.csv", "coluna": "K"}],
                                      "chave_de_la": ["K"], **{**SEM_OPCOES, "mais_recente": mais_recente}}]
    return bruto


def test_juncao_fica_com_a_linha_mais_recente_ate_a_data(base_):
    (base_ / "c.csv").write_text(C_DATADO, encoding="utf-8")
    arquivos, perfil = lido(base_)
    ate = {"data_de_la": "DATA", "formato_de_la": "dd/mm/aaaa", "ate_a_data": {"arquivo": "a.csv", "coluna": "D"},
           "formato_ate": "dd/mm/aaaa"}
    de_para = dp.DePara.model_validate(_de_para_mais_recente(ate))
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    resultado = aplicar(de_para, arquivos, CONTRATO)
    # k=1 (D = 01/02/2020): a de 15/01 é a mais recente até a data; a de 01/03 é de depois e não conta.
    # k=2: D é "-", sem data deste lado nenhuma linha conta; k=3: sem linhas do outro lado.
    assert {l["k"]: l["e"] for l in resultado.linhas("t1")} == {"1": "b", "2": None, "3": None}
    sem_limite = dp.DePara.model_validate(_de_para_mais_recente({**ate, "ate_a_data": None, "formato_ate": None}))
    resultado = aplicar(sem_limite, arquivos, CONTRATO)
    assert {l["k"]: l["e"] for l in resultado.linhas("t1")}["1"] == "a"  # sem limite, a de 01/03
    assert any(q.linha == 3 and "mais de uma linha" in q.motivo for q in resultado.quarentena)  # k=2: empate


def test_juncao_mais_recente_conferida(base_):
    (base_ / "c.csv").write_text(C_DATADO, encoding="utf-8")
    _, perfil = lido(base_)
    erros = dp.conferir_referencias(dp.DePara.model_validate(_de_para_mais_recente(
        {"data_de_la": "QUANDO", "formato_de_la": "dd/mm/aaaa", "ate_a_data": None, "formato_ate": "dd/mm/aaaa"})),
        perfil, CONTRATO)
    assert any("'QUANDO' não existe" in e for e in erros) and any("coluna e do formato" in e for e in erros)
    erros = dp.conferir_referencias(dp.DePara.model_validate(_de_para_mais_recente(
        {"data_de_la": "DATA", "formato_de_la": "mm/aaaa", "ate_a_data": None, "formato_ate": None})), perfil, CONTRATO)
    assert any("não um mês" in e for e in erros)


def test_telefone_e_conta_dao_o_mesmo_codigo_em_qualquer_formato():
    fone = lambda *partes: dp.codigo_calculado(list(partes), dp.TELEFONE)
    mesmo = fone("+55 (11) 90000-0000")
    assert mesmo == fone("(11) 90000-0000") == fone("011 90000 0000") == fone("11", "900000000") \
        == fone("+5511900000000")
    assert fone("(11) 90000-0001") != mesmo
    conta = lambda *partes: dp.codigo_calculado(list(partes), dp.CONTA)
    assert conta("001", "0012", "0001234", "5") == conta("1", "12", "1234", "5")
    assert conta("001", "0012", "0001234", "5") != conta("1", "12", "1234", "6")
    assert dp.codigo_calculado(["(11) 2345"], "h_ref") == dp.codigo_calculado(["112345"], "h_ref")  # o resto, como antes
    assert dp.codigo_calculado(["0112345"], "h_ref") != dp.codigo_calculado(["112345"], "h_ref")  # zeros só na conta


def test_orientacoes_do_dono_vao_ao_preenchedor_e_ao_revisor(base_):
    from agentes import preenchedor_base, revisor_base
    from preenchimento.checagens import Relatorio
    _, perfil = lido(base_)
    orientacoes = ["o código Z quer dizer apagado", "a data W é a da venda"]
    entrada = preenchedor_base.montar_entrada(CONTRATO, perfil, None, ["t1"], None, orientacoes)
    assert "<orientacoes_do_dono_dos_dados>\n- o código Z quer dizer apagado\n- a data W é a da venda" in entrada
    assert "<orientacoes_do_dono_dos_dados>" not in preenchedor_base.montar_entrada(CONTRATO, perfil, None, ["t1"])
    revisao = revisor_base.montar_entrada(CONTRATO, dp.DePara.model_validate(de_para_valido()),
                                          Relatorio(checagens=[]), [], [], orientacoes)
    assert "- a data W é a da venda" in revisao


def test_orientacoes_da_base_vem_da_configuracao_do_ambiente():
    assert configuracao.carregar("dev").ambiente.orientacoes_da_base
    assert configuracao.carregar("dev").ambiente.orientacoes_da_base == \
        configuracao.carregar("staging").ambiente.orientacoes_da_base  # a mesma base (D8)
    assert configuracao.carregar("prod").ambiente.orientacoes_da_base == []


# --- CNPJ, endereço pelo CEP e veredito por parte (D26 revista, itens 20 e 21) ---

@pytest.mark.parametrize("partes,esperado", [
    (["12.345.678/0001-90"], "12345678000190"),
    (["12345678000190"], "12345678000190"),
    (["a1.b2c.3d4/0001-35"], "A1B2C3D4000135"),  # o CNPJ alfanumérico, em maiúsculas
    (["123456000190"], "00123456000190"),  # perdeu zeros à esquerda (lido como número)
    (["12345678", "1", "90"], "12345678000190"),  # as três partes da Receita
    (["A1B2C3D4", "0001", "35"], "A1B2C3D4000135"),
])
def test_ler_cnpj_em_qualquer_forma(partes, esperado):
    assert dp.ler_cnpj(partes) == esperado


@pytest.mark.parametrize("partes,motivo", [
    (["123"], "não é um CNPJ"), (["AC000212"], "não é um CNPJ"), (["12345678000190", "1"], "uma coluna"),
    (["12345678", "", "90"], "partes vazia"), (["1234567800019X"], "não é um CNPJ"),
])
def test_ler_cnpj_recusa_o_que_nao_e_cnpj(partes, motivo):
    with pytest.raises(dp.ErroDeValor, match=motivo):
        dp.ler_cnpj(partes)


def test_perfil_mostra_cnpj_em_lê_como():
    from preenchimento.perfil import leituras
    assert "cnpj" in leituras(["12.345.678/0001-90", "A1.B2C.3D4/0001-35"])
    assert "cnpj" not in leituras(["AC000212", "RN00403"])  # identificador curto não é CNPJ


def test_ler_cnpj_conferencia_da_origem(base_):
    _, perfil = lido(base_)
    um = dp.DePara.model_validate(de_para_valido(t1__k__operacao="ler_cnpj"))
    assert dp.conferir_referencias(um, perfil, CONTRATO) == []
    dois = dp.DePara.model_validate(de_para_valido(
        t1__k__operacao="ler_cnpj", t1__k__origem=[{"arquivo": "a.csv", "coluna": "K"}, {"arquivo": "a.csv", "coluna": "N"}]))
    assert any("ler_cnpj usa uma coluna, ou as três partes" in e for e in dp.conferir_referencias(dois, perfil, CONTRATO))


def test_codigo_que_so_limpa_cnpj_e_recusado_pelo_python():
    linhas = [{"C": "12.345.678/0001-90"}, {"C": "A1.B2C.3D4/0001-35"}, {"C": ""}]
    limpa = dp.ColunaDePara.model_validate(coluna(
        "k", [("c.csv", "C")], "codigo_da_ia",
        codigo="col('C').replace('.', '').replace('/', '').replace('-', '').upper()",
        prova=[{"operacao": "copiar", "formato_data": None, "separador_decimal": None, "separador_milhar": None,
                "fator": None, "por_que_falhou": "a pontuação ficaria"}]))
    assert codigo_ia.mesmo_que_ler_cnpj(limpa, linhas)
    outro = limpa.model_copy(update={"codigo": "col('C')[:2]"})  # faz outra coisa com o CNPJ: não é o caso
    assert not codigo_ia.mesmo_que_ler_cnpj(outro, linhas)
    # a prova que cita ler_cnpj é conferida: ele lê todas as linhas, então a prova é falsa
    com_ler_cnpj = limpa.model_copy(update={"prova": [dp.Tentativa.model_validate(
        {"operacao": "ler_cnpj", "formato_data": None, "separador_decimal": None, "separador_milhar": None,
         "fator": None, "por_que_falhou": "x"})]})
    erros, _ = codigo_ia.conferir_prova(com_ler_cnpj, CONTRATO.colunas()["t1.k"], [l["C"] for l in linhas],
                                        None, CONTRATO, linhas)
    assert any("prova falsa: ler_cnpj lê todas as linhas" in e for e in erros)


def test_endereco_de_entrega_so_pelo_cep():
    cep = lambda *partes: dp.codigo_calculado(list(partes), dp.ENDERECO)
    assert cep("01310-100") == cep("01310100") == cep("1310100")  # o número perdeu o zero à esquerda
    assert cep("01310-100") != cep("01310-101")
    assert cep("01310-100") != dp.codigo_calculado(["01310-100"], "h_ref")  # o nome da coluna entra no cálculo
    with pytest.raises(dp.ErroDeValor, match="CEP fora do formato"):
        cep("0131")


def test_endereco_de_entrega_com_mais_de_uma_coluna_e_recusado():
    from motor import contrato as modulo_contrato
    from preenchimento.perfil import Perfil, PerfilArquivo, perfil_da_coluna
    contrato = modulo_contrato.carregar()
    colunas = [perfil_da_coluna(n, ["x"] * 3) for n in ("RUA", "CEP")]
    perfil = Perfil(impressao="x", ignorados=[], arquivos=[PerfilArquivo(
        nome="p.csv", impressao="x", codificacao="utf-8", separador=";", linhas=3, colunas=colunas)])
    nome = "pedidos.endereco_entrega_ref"
    for origem, falha in (([("p.csv", "RUA"), ("p.csv", "CEP")], True), ([("p.csv", "CEP")], False)):
        erros = []
        c = dp.ColunaDePara.model_validate(coluna("endereco_entrega_ref", origem, "codigo_calculado"))
        dp._conferir_coluna(c, contrato.colunas()[nome], nome, {"p.csv"}, perfil, contrato, erros)
        assert any("só pelo CEP" in e for e in erros) is falha


def test_veredito_do_revisor_vale_so_para_a_parte_dele(tmp_path, base_):
    """t1 vem de duas partes, as duas com código: o revisor recusa a parte 1 e aceita a 2."""
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    bruto = _com_codigo()
    segunda = json.loads(json.dumps(next(t for t in bruto["tabelas"] if t["tabela"] == "t1")))
    bruto["tabelas"].insert(1, segunda)
    vereditos = [{"tabela": "t1", "parte": 1, "coluna": "n", "aceito": False, "motivo": "x"},
                 {"tabela": "t1", "parte": 2, "coluna": "n", "aceito": True, "motivo": "a prova convence"}]
    desfecho, roteiro = preparar(tmp_path, base_, {SONNET: [bruto], OPUS: [revisao(codigos=vereditos)]},
                                 Dono("parar"))
    assert '"parte": 1' in roteiro.entradas[1] and '"parte": 2' in roteiro.entradas[1]
    partes = [t for t in desfecho.registro["de_para"]["tabelas"] if t["tabela"] == "t1"]
    situacoes = [next(c for c in p["colunas"] if c["coluna"] == "n")["situacao"] for p in partes]
    assert situacoes == ["nao_da", "vem_da_base"]
    casos = registro.listar(arquivo=tmp_path / "codigo_da_ia.sqlite")
    assert len(casos) == 1 and json.loads(casos[0]["revisor"])["parte"] == 2


def test_revisao_so_de_um_pedaco_ve_as_tabelas_dele_e_os_codigos_de_todos(tmp_path, base_, monkeypatch):
    """Revisão só do p2 (t2): o de-para e a amostra levam só t2, mas o código de t1 também vai ao revisor."""
    from preenchimento import preparacao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    (base_ / "b.csv").write_text("K,M,I\n1,02/2020,3\n", encoding="utf-8")
    inteiro = _com_codigo()  # t1.n com código da IA
    veredito = {"tabela": "t1", "parte": 1, "coluna": "n", "aceito": True, "motivo": "a prova convence"}
    porta, roteiro = porta_de_teste(tmp_path, {SONNET: [so_a_tabela(inteiro, "t1"), so_a_tabela(inteiro, "t2")],
                                               OPUS: [revisao(codigos=[veredito])]})
    desfecho = preparar_de_para("dev", porta, Dono().interacao(), pasta=base_, contrato=CONTRATO,
                                pasta_lakehouse=tmp_path / "lakehouse", revisar_so_o_pedaco=2,
                                arquivo_do_registro=tmp_path / "codigo_da_ia.sqlite")
    entrada = roteiro.entradas[-1]
    de_para_visto = json.loads(entrada.split("<de_para>\n")[1].split("\n</de_para>")[0])
    assert [t["tabela"] for t in de_para_visto["tabelas"]] == ["t2"]
    assert "<escopo_da_revisao>" in entrada and "Só o pedaço 2 (p2)" in entrada
    assert '"tabela": "t1"' in entrada.split("<codigos_da_ia>")[1]  # o código de fora do pedaço também é julgado
    assert desfecho.estado == APROVADO and desfecho.registro["revisao_so_do_pedaco"] == "p2"


def test_pedaco_que_nao_existe_e_recusado(tmp_path, base_):
    from preenchimento.preparacao import ErroDePreparacao
    porta, _ = porta_de_teste(tmp_path, {SONNET: [], OPUS: []})
    with pytest.raises(ErroDePreparacao, match="não existe o pedaço 9"):
        preparar_de_para("dev", porta, Dono().interacao(), pasta=base_, contrato=CONTRATO,
                         pasta_lakehouse=tmp_path / "lakehouse", revisar_so_o_pedaco=9)


def test_pedaco_pedido_de_novo_leva_a_nota_da_revisao_anterior(tmp_path, base_, monkeypatch):
    """Só o que é das tabelas do pedaço entra na nota: o apontamento de t1 e o código recusado de t1."""
    from preenchimento import preparacao
    from preenchimento.preparacao import nota_de_revisoes_anteriores, ultima_revisao
    monkeypatch.setattr(preparacao, "PEDACOS", [("p1", ["t1"]), ("p2", ["t2"])])
    anterior = {"apontamentos": [
        {"tabela": "t1", "coluna": "n", "problema": "lê o número errado.", "gravidade": "alta", "sugestao": "trocar."},
        {"tabela": "t2", "coluna": "i", "problema": "outro pedaço.", "gravidade": "baixa", "sugestao": "nada."}],
        "codigos": [{"tabela": "t1", "parte": 1, "coluna": "n", "aceito": False, "motivo": "devolve um valor fixo"}],
        "resumo": "x"}
    assert ultima_revisao({"rodadas": [{"pedaco": "p1"}, {"revisor": {"revisao": anterior}}]}) == anterior
    nota = nota_de_revisoes_anteriores([anterior], ["t1"])
    assert "lê o número errado" in nota and "devolve um valor fixo" in nota and "outro pedaço" not in nota
    assert nota_de_revisoes_anteriores([anterior], ["t9"]) is None
    porta, roteiro = porta_de_teste(tmp_path, {SONNET: [so_a_tabela(de_para_valido(), "t1")], OPUS: []})
    preparar_de_para("dev", porta, Dono().interacao(), pasta=base_, contrato=CONTRATO,
                     pasta_lakehouse=tmp_path / "lakehouse", so_o_pedaco=1, revisoes_anteriores=[anterior])
    assert "Nota de uma revisão anterior" in roteiro.entradas[0] and "lê o número errado" in roteiro.entradas[0]


def test_amostra_traz_linhas_em_que_o_codigo_tem_valor():
    """A amostra do revisor mostra o código da IA em linhas com valor, mesmo que as primeiras sejam vazias."""
    from preenchimento.aplicar import Saida
    from preenchimento.preparacao import LINHAS_COM_CODIGO, _escolher_linhas
    parte = dp.DePara.model_validate(_com_codigo()).tabelas[0]
    saidas = [Saida(1, linha, {}) for linha in range(2, 12)]
    brutas = {linha: {"a.csv:N": "1.234,56" if linha >= 10 else ""} for linha in range(2, 12)}
    escolhidas = [s.linha for s in _escolher_linhas(saidas, brutas, parte, 5)]
    assert escolhidas == [2, 3, 4, 10, 11]  # as duas com valor, e as primeiras até 5, na ordem do arquivo
    assert LINHAS_COM_CODIGO == 2
    sem_codigo = dp.DePara.model_validate(de_para_valido()).tabelas[0]
    assert [s.linha for s in _escolher_linhas(saidas, brutas, sem_codigo, 5)] == [2, 3, 4, 5, 6]


def _maior_que(valor="100", decimal=",", milhar="."):
    return {"coluna": {"arquivo": "a.csv", "coluna": "N"}, "operador": "maior_que", "valores": [valor],
            "separador_decimal": decimal, "separador_milhar": milhar}


def test_filtro_maior_que_le_a_coluna_como_numero(base_):
    """D26 revista, item 22: o corte é um número; a coluna é lida com os separadores do filtro."""
    arquivos, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][0]["filtros"] = [_maior_que("10")]  # "1.234,56" e "10,00" e "5,5": só 1.234,56 passa
    de_para = dp.DePara.model_validate(bruto)
    assert dp.conferir_referencias(de_para, perfil, CONTRATO) == []
    assert [l["k"] for l in aplicar(de_para, arquivos, CONTRATO).linhas("t1")] == ["1"]
    bruto["tabelas"][0]["filtros"] = [_maior_que("5.5")]  # estritamente maior: 5,5 fica fora
    linhas = aplicar(dp.DePara.model_validate(bruto), arquivos, CONTRATO).linhas("t1")
    assert [l["k"] for l in linhas] == ["1", "2"]


@pytest.mark.parametrize("filtro,trecho", [
    (_maior_que("1.000,00"), "precisa ser um número"),
    (_maior_que("mil"), "precisa ser um número"),
    ({**_maior_que(), "valores": ["1", "2"]}, "leva um valor só"),
    (_maior_que(decimal=None), "precisa dos dois separadores"),
    (_maior_que(decimal=".", milhar="nenhum"), "não leem todos os valores"),
    ({**_maior_que(), "operador": "nao_vazio", "valores": []}, "só o filtro maior_que leva separadores"),
])
def test_filtro_maior_que_errado_e_recusado(base_, filtro, trecho):
    _, perfil = lido(base_)
    bruto = de_para_valido()
    bruto["tabelas"][0]["filtros"] = [filtro]
    erros = dp.conferir_referencias(dp.DePara.model_validate(bruto), perfil, CONTRATO)
    assert any(trecho in e for e in erros), erros


def test_filtro_maior_que_na_juncao_olha_todas_as_linhas_do_outro_lado():
    """O caso de dividas_quitadas: das baixas da pessoa, só as acima do corte entram na junção."""
    from preenchimento.aplicar import _passa
    filtro = dp.Filtro.model_validate({**_maior_que("1000"), "coluna": {"arquivo": "b.csv", "coluna": "V"}})
    assert [_passa(filtro, v) for v in ["3.000,00", "500,00", "1.000,00", "", "x"]] == [True, False, False,
                                                                                   False, False]
