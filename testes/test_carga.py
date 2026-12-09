"""Testes da carga no Databricks (fase 5, partes 1 e 2), sem rede e sem Databricks.

Os arquivos são textos neutros criados em pastas temporárias: só o formato
importa, nunca o conteúdo (nenhum lojista é inventado aqui).
"""

import ast
import json
import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
import yaml

import preparar
from carga import databricks, ouro_local, pouso, series
from pipeline import gerar
from preenchimento.perfil import impressao_do_conjunto, ler_conjunto

RAIZ = Path(__file__).resolve().parent.parent
FORA_DA_VARREDURA = (".venv/", "publicacao/")


def escrever(pasta: Path, nome: str, texto: str, codificacao: str = "utf-8") -> None:
    caminho = pasta / nome
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(texto.encode(codificacao))


@pytest.fixture
def conjunto(tmp_path):
    escrever(tmp_path, "um/AB10.csv", "COD;NOME\n1;alfa\n2;\n")
    escrever(tmp_path, "dois/lista-b.csv", "x,y\n1,2\n3,4\n")
    escrever(tmp_path, "tres.csv", "texto;nota\né;1\n", "cp1252")
    arquivos, _ = ler_conjunto(tmp_path)
    return arquivos, tmp_path


# ------------------------------------------------------------ fronteira do SDK

def importados(caminho: Path) -> set[str]:
    nomes = set()
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes.update(a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module and no.level == 0:
            nomes.add(no.module)
    return nomes


def eh_databricks(nome: str) -> bool:
    return nome == "databricks" or nome.startswith("databricks.")


def test_so_a_ponte_importa_o_sdk_do_databricks():
    culpados = []
    for caminho in RAIZ.rglob("*.py"):
        relativo = caminho.relative_to(RAIZ).as_posix()
        if relativo.startswith(FORA_DA_VARREDURA) or relativo == "carga/databricks.py":
            continue
        culpados += [f"{relativo}: {nome}" for nome in importados(caminho) if eh_databricks(nome)]
    assert not culpados, "SDK do Databricks fora de carga/databricks.py: " + ", ".join(culpados)


def test_a_varredura_enxerga_o_sdk_na_ponte():
    assert any(eh_databricks(n) for n in importados(RAIZ / "carga/databricks.py"))


# ------------------------------------------------------------ databricks.yml

def test_o_bundle_aponta_para_os_arquivos_da_pipeline():
    bundle = yaml.safe_load((RAIZ / "databricks.yml").read_text(encoding="utf-8"))
    pipeline = bundle["resources"]["pipelines"]["preparacao"]
    caminhos = [b["file"]["path"] for b in pipeline["libraries"]]
    assert caminhos == [gerar.DESTINO.relative_to(RAIZ).as_posix(), "pipeline/series.sql", "pipeline/prata.sql"]
    assert gerar.DESTINO.relative_to(RAIZ).as_posix() in bundle["sync"]["include"]
    assert "host" not in bundle["workspace"]  # o endereço fica só no computador (C23)
    # Tabela que sai do código não fica ocupando vaga na cota (C19 revista).
    assert pipeline["configuration"]["pipelines.dropInactiveTables"] == "true"


@pytest.mark.parametrize("ambiente", ["dev", "staging", "prod"])
def test_cada_ambiente_tem_o_seu_catalogo(ambiente):
    assert databricks.catalogo(ambiente) == ambiente
    assert databricks.volume(ambiente) == f"/Volumes/{ambiente}/pouso/arquivos"


# ------------------------------------------------------------ bronze gerado

def test_nome_do_fluxo():
    assert gerar.nome_do_fluxo("erp/SA1010.csv") == "arquivo_erp_sa1010"
    assert gerar.nome_do_fluxo("a/b/c_d.csv") == "arquivo_a_b_c_d"
    assert gerar.nome_do_fluxo("Um Dois/Três-4.CSV") == "arquivo_um_dois_tr_s_4"


def test_bronze_e_uma_tabela_com_um_fluxo_por_arquivo_lido_como_o_python_leu(conjunto):
    # C28 revista: a cota da Free Edition conta tabelas, não fluxos.
    arquivos, _ = conjunto
    sql = gerar.gerar(arquivos, impressao_do_conjunto(arquivos))
    assert sql.count("CREATE OR REFRESH STREAMING TABLE bronze.") == 2  # a base e os manifestos
    assert f"STREAMING TABLE bronze.{gerar.TABELA_DA_BASE} (" in sql
    assert "linha MAP<STRING, STRING>" in sql
    assert sql.count("CREATE FLOW ") == len(arquivos)
    assert sql.count(f"INSERT INTO bronze.{gerar.TABELA_DA_BASE} BY NAME") == len(arquivos)
    for fluxo in ["arquivo_um_ab10", "arquivo_dois_lista_b", "arquivo_tres"]:
        assert f"CREATE FLOW {fluxo}\n" in sql
    assert "'${pouso}/base/*/um/AB10.csv'" in sql
    assert "'COD', `COD`" in sql and "'NOME', `NOME`" in sql  # cada coluna vira um par do mapa
    assert sql.count("sep => ';'") == 2 and sql.count("sep => ','") == 1
    assert sql.count("encoding => 'windows-1252'") == 1 and sql.count("encoding => 'UTF-8'") == 2
    assert sql.count("inferColumnTypes => false") == len(arquivos) + 1
    assert sql.count("escape => '\"'") == len(arquivos)
    assert sql.count("AS _impressao_da_base") == len(arquivos)
    assert sql.count("EXPECT (_rescued_data IS NULL)") == 1  # na tabela, vale para todos os fluxos


def test_bronze_aceita_coluna_com_espaco_e_acento(tmp_path):
    # No mapa, o nome da coluna é só texto: não precisa caber nas regras de nome da tabela Delta.
    escrever(tmp_path, "a.csv", "um campo;ação\n1;2\n")
    arquivos, _ = ler_conjunto(tmp_path)
    sql = gerar.gerar(arquivos, "0" * 16)
    assert "'um campo', `um campo`" in sql and "'ação', `ação`" in sql


def test_bronze_escrito_fica_na_pasta_gerada(conjunto, tmp_path):
    arquivos, _ = conjunto
    destino = gerar.escrever(arquivos, "0" * 16, tmp_path / "gerado" / "bronze.sql")
    assert destino.read_text(encoding="utf-8").startswith("-- Gerado por pipeline/gerar.py")


@pytest.mark.parametrize("nomes, cabecalho, trecho", [
    (["a/b-c.csv", "a/b_c.csv"], "x\n1\n", "viram o mesmo fluxo"),
    (["a.csv"], "_arquivo;x\n1;2\n", "coluna de origem"),
    (["a.csv"], "Cod;COD\n1;2\n", "só diferem em maiúsculas"),
])
def test_bronze_recusa_o_que_o_databricks_leria_diferente(tmp_path, nomes, cabecalho, trecho):
    for nome in nomes:
        escrever(tmp_path, nome, cabecalho)
    arquivos, _ = ler_conjunto(tmp_path)
    with pytest.raises(gerar.ErroDeGeracao, match=trecho):
        gerar.gerar(arquivos, "0" * 16)


# ------------------------------------------------------------ pouso

def test_manifesto_tem_a_impressao_do_perfil(conjunto):
    arquivos, _ = conjunto
    manifesto = pouso.manifesto(arquivos)
    assert manifesto["impressao_da_base"] == impressao_do_conjunto(arquivos)
    por_caminho = {a["caminho"]: a for a in manifesto["arquivos"]}
    assert list(por_caminho) == sorted(arquivos)
    assert por_caminho["um/AB10.csv"]["linhas"] == 2
    assert por_caminho["um/AB10.csv"]["separador"] == ";"
    assert por_caminho["tres.csv"]["codificacao"] == "cp1252"
    assert por_caminho["dois/lista-b.csv"]["cabecalho"] == ["x", "y"]
    assert por_caminho["dois/lista-b.csv"]["impressao"] == arquivos["dois/lista-b.csv"].impressao
    json.dumps(manifesto)  # vai como JSON para o pouso


# ------------------------------------------------------------ séries públicas

def test_janelas_cobrem_tudo_sem_sobrepor_e_com_menos_de_10_anos():
    for inicio, fim in [(date(2010, 1, 1), date(2026, 12, 8)), (date(2012, 2, 29), date(2030, 3, 1)),
                        (date(2020, 5, 5), date(2020, 5, 5))]:
        partes = series.janelas(inicio, fim)
        assert partes[0][0] == inicio and partes[-1][1] == fim
        for (de, ate), (proximo, _) in zip(partes, partes[1:]):
            assert proximo == ate + timedelta(days=1)
        for de, ate in partes:
            assert de <= ate < series._mais_anos(de, 10)


def test_le_o_formato_do_sgs():
    conteudo = b'[{"data": "01/02/2020", "valor": "1.5"}, {"data": "02/02/2020", "valor": "x"}]'
    assert series.ler_sgs(conteudo) == [(date(2020, 2, 1), Decimal("1.5")), (date(2020, 2, 2), None)]


@pytest.mark.parametrize("conteudo", [b"<html>erro</html>", b"[]", b'{"erro": "x"}', b'[{"data": "01/01/2020"}]'])
def test_recusa_resposta_do_sgs_fora_do_formato(conteudo):
    with pytest.raises(series.ErroNaSerie):
        series.ler_sgs(conteudo)


def resposta_sidra(*linhas: tuple[str, str]) -> bytes:
    cabecalho = {"V": "Valor", "D3C": "Mês (Código)", "D3N": "Mês"}
    return json.dumps([cabecalho] + [{"V": v, "D3C": mes, "D3N": "x"} for mes, v in linhas]).encode()


def test_le_o_formato_do_sidra():
    pontos = series.ler_sidra(resposta_sidra(("202001", "100.5"), ("202002", "...")))
    assert pontos == [(date(2020, 1, 1), Decimal("100.5")), (date(2020, 2, 1), None)]


def test_recusa_resposta_do_sidra_fora_do_formato():
    with pytest.raises(series.ErroNaSerie, match="Mês"):
        series.ler_sidra(json.dumps([{"V": "Valor"}, {"V": "1"}]).encode())
    with pytest.raises(series.ErroNaSerie, match="AAAAMM"):
        series.ler_sidra(resposta_sidra(("2020", "1")))


def baixar_falso(endereco: str) -> bytes:
    if "sidra" in endereco:
        return resposta_sidra(("202001", "1"))
    return b'[{"data": "01/02/2020", "valor": "1"}]'


def test_busca_grava_a_consulta_inteira(tmp_path):
    pasta = series.buscar(hoje=date(2026, 12, 8), pasta=tmp_path, baixar=baixar_falso)
    consulta = json.loads((pasta / "consulta.json").read_text(encoding="utf-8"))
    nomes = sorted(r["arquivo"] for r in consulta["arquivos"])
    assert nomes == ["sgs.inadimplencia_empresas.1.json", "sgs.inadimplencia_empresas.2.json",
                     "sgs.selic.1.json", "sgs.selic.2.json", "sidra.vendas_do_setor.1.json"]
    for registro in consulta["arquivos"]:
        assert (pasta / registro["arquivo"]).read_bytes() == baixar_falso(registro["endereco"])
        assert registro["fonte"] and registro["consultado_em"] and len(registro["impressao"]) == 16
    assert series.ultima_consulta(tmp_path) == pasta
    assert not list(tmp_path.glob(".*"))


def test_busca_com_resposta_ruim_nao_deixa_pasta(tmp_path):
    with pytest.raises(series.ErroNaSerie):
        series.buscar(hoje=date(2026, 12, 8), pasta=tmp_path, baixar=lambda _: b"<html>erro</html>")
    assert list(tmp_path.iterdir()) == []
    assert series.ultima_consulta(tmp_path) is None


def test_as_series_do_codigo_sao_as_da_semantica_e_do_sql():
    metricas = yaml.safe_load((RAIZ / "semantica/metricas.yml").read_text(encoding="utf-8"))
    na_semantica = {campo.split(".", 1)[1] for m in metricas["metricas"] for campo in m.get("campos_de_origem", [])
                    if campo.startswith("series_publicas.")}
    assert na_semantica == set(series.SERIES)
    sql = (RAIZ / "pipeline/series.sql").read_text(encoding="utf-8")
    for serie in series.SERIES:
        assert sql.count(f"'{serie}'") == 2  # na expectativa da prata e no motivo da quarentena


# ------------------------------------------------------------ cópia local do ouro

def tabelas_de_exemplo():
    return {
        "series": ([("serie", "STRING"), ("data", "DATE"), ("valor", "DECIMAL(18,6)")],
                   [["a", "2020-01-01", "4.500000"]]),
        "com_codigo": ([("lojista_id", "STRING"), ("n", "BIGINT"), ("ativo", "BOOLEAN"), ("taxa", "DOUBLE")],
                       [["a", "3", "true", "0.5"], ["b", None, "false", None]]),
    }


def test_copia_local_grava_tabelas_tipos_indice_e_controle(tmp_path):
    destino = tmp_path / "ouro.sqlite"
    ouro_local.gravar(destino, tabelas_de_exemplo(), {"consulta_das_series": "c1"})
    banco = sqlite3.connect(destino)
    assert banco.execute("SELECT serie, data, valor, typeof(valor) FROM series").fetchall() == [
        ("a", "2020-01-01", "4.500000", "text")]
    assert banco.execute("SELECT lojista_id, n, ativo, taxa FROM com_codigo ORDER BY lojista_id").fetchall() == [
        ("a", 3, 1, 0.5), ("b", None, 0, None)]
    indices = {nome for (nome,) in banco.execute("SELECT name FROM sqlite_master WHERE type = 'index' AND name NOT LIKE 'sqlite_%'")}
    assert indices == {"ix_com_codigo_lojista"}
    controle = dict(banco.execute("SELECT chave, valor FROM _controle"))
    assert controle["consulta_das_series"] == "c1" and controle["baixado_em"]
    assert ("series", "valor", "DECIMAL(18,6)") in banco.execute("SELECT * FROM _colunas").fetchall()
    banco.close()


def test_copia_local_troca_de_uma_vez(tmp_path):
    destino = tmp_path / "ouro.sqlite"
    ouro_local.gravar(destino, tabelas_de_exemplo(), {"consulta_das_series": "c1"})
    ouro_local.gravar(destino, {"series": tabelas_de_exemplo()["series"]}, {"consulta_das_series": "c2"})
    banco = sqlite3.connect(destino)
    tabelas = {nome for (nome,) in banco.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tabelas == {"series", "_colunas", "_controle"}
    assert dict(banco.execute("SELECT chave, valor FROM _controle"))["consulta_das_series"] == "c2"
    banco.close()
    assert not destino.with_suffix(".provisorio").exists()


@pytest.mark.parametrize("tipo, esperado", [
    ("INT", "INTEGER"), ("bigint", "INTEGER"), ("BOOLEAN", "INTEGER"), ("DOUBLE", "REAL"),
    ("DECIMAL(18,6)", "TEXT"), ("DATE", "TEXT"), ("TIMESTAMP", "TEXT"), ("STRING", "TEXT"),
])
def test_tipo_no_sqlite(tipo, esperado):
    assert ouro_local.tipo_no_sqlite(tipo) == esperado


# ------------------------------------------------------------ conferência do bronze

def test_conferencia_do_bronze(conjunto):
    arquivos, _ = conjunto
    esperado = preparar.esperado_no_bronze(arquivos)
    assert esperado["um/AB10.csv"] == {preparar.LINHAS: 2, preparar.RESGATADAS: 0, "COD": 2, "NOME": 1}
    assert preparar.diferencas(esperado, esperado) == []

    contado = {caminho: dict(contagem) for caminho, contagem in esperado.items()}
    contado["um/AB10.csv"]["NOME"] = 2
    contado["dois/lista-b.csv"]["z"] = 1
    del contado["tres.csv"]
    contado["quatro.csv"] = {preparar.LINHAS: 1}
    problemas = preparar.diferencas(esperado, contado)
    assert len(problemas) == 4, problemas
    assert any("um/AB10.csv.NOME" in p for p in problemas)
    assert any("dois/lista-b.csv: colunas diferentes" in p for p in problemas)
    assert any("tres.csv: não está no bronze" in p for p in problemas)
    assert any("quatro.csv: está no bronze dessa versão, mas não na base" in p for p in problemas)


def test_a_contagem_do_bronze_e_uma_consulta_so():
    sql = preparar.sql_da_contagem("dev", "0" * 16)
    assert sql.count("FROM `dev`.bronze.base") == 3
    assert sql.count("UNION ALL") == 2
    assert "LATERAL VIEW explode(linha)" in sql  # as células preenchidas, coluna por coluna do mapa
    assert sql.count("_impressao_da_base = '0000000000000000'") == 3


# ------------------------------------------------------------ cota de tabelas (C19 revista)

from carga import cota  # noqa: E402


def test_tabelas_da_pipeline_so_as_que_contam_na_cota():
    sql = """CREATE OR REFRESH STREAMING TABLE bronze.base (x STRING);
CREATE FLOW arquivo_a AS INSERT INTO bronze.base BY NAME SELECT 1;
CREATE TEMPORARY VIEW conferida_t AS SELECT 1;
create or refresh materialized view prata.t (CONSTRAINT c EXPECT (1 = 1)) AS SELECT 1;"""
    assert cota.tabelas_da_pipeline([sql]) == {("bronze", "base"), ("prata", "t")}


def test_vagas_pelo_tipo_e_pela_lixeira():
    assert cota.vagas(["STREAMING_TABLE", "MATERIALIZED_VIEW", "MANAGED"], apagadas=3) == 2 + 2 + 1 + 3


def test_so_as_tabelas_novas_ocupam_vaga_e_a_api_velha_vale_se_for_maior():
    pipeline = {("bronze", "base"), ("bronze", "ja"), ("prata", "t")}
    vivas = {"dev.bronze": {"ja": "STREAMING_TABLE"}, "staging.prata": {"u": "MATERIALIZED_VIEW"}}
    esquemas, conta = cota.montar("dev", pipeline, vivas, {"dev.bronze": 5}, (40, 500))
    assert [(e.nome, e.usadas, e.novas, e.depois) for e in esquemas] == [
        ("dev.bronze", 2 + 5, 1, 9), ("dev.prata", 0, 1, 2)]
    assert (conta.usadas, conta.depois) == (40, 44)  # a API (40) passa a conta própria (9)
    _, conta = cota.montar("dev", pipeline, vivas, {"dev.bronze": 5}, (3, 500))
    assert conta.usadas == 2 + 5 + 2


def test_a_trava_para_quando_nao_cabe_ou_fica_sem_folga():
    linhas, problemas = cota.conferir([cota.Esquema("dev.prata", 40, 100, 5)], cota.Conta(100, 500, 5))
    assert problemas == [] and linhas[0] == "dev.prata: 40 + 10 (5 tabela(s) nova(s)) = 50 de 100; sobram 50"
    _, problemas = cota.conferir([cota.Esquema("dev.prata", 85, 100, 3)], cota.Conta(100, 500, 3))
    assert problemas == ["dev.prata fica sem folga: sobram 9, o mínimo é 10"]
    _, problemas = cota.conferir([cota.Esquema("dev.bronze", 99, 100, 1)], cota.Conta(480, 500, 1))
    assert problemas == ["dev.bronze não cabe: 101 de 100", "a conta fica sem folga: sobram 18, o mínimo é 25"]


def test_o_preparar_confere_a_cota_antes_de_implantar():
    # A ordem dos passos: a cota é conferida antes do deploy, que é o primeiro passo que cria algo.
    texto = (RAIZ / "preparar.py").read_text(encoding="utf-8")
    assert texto.index("conferir_cota(ambiente)") < texto.index("databricks.implantar(ambiente)")
