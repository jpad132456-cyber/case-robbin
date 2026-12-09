"""Testes do motor determinístico (fase 6).

Nenhum lojista é inventado aqui (o repositório não cria dados). Três tipos de teste:
1. números soltos nos cortes da política (95% e 94,9%, a nota de uma soma);
2. estrutura (a semântica e o código usam os mesmos ids, a política bate com
   docs/politica.md, toda data do contrato tem regra de corte);
3. o conjunto de desenvolvimento, pulado se a cópia local do ouro não existe,
   com uma conferência independente em SQL.
"""

import re
import sqlite3
import subprocess
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from carga import ouro_local
from motor import contrato as modulo_contrato
from motor import ficha as modulo_ficha
from motor import limite, medicao, metricas, regras, semantica
from motor import politica as modulo_politica
from motor.contrato import Tipo
from motor.metricas import CALCULADA, FALTA, NAO_SE_APLICA, SEM_AUTORIZACAO, Resultado
from motor.metricas.robbin import teto_da_escada

RAIZ = Path(__file__).resolve().parent.parent
POL = modulo_politica.carregar()
SEM = {m.id: m for m in semantica.carregar().metricas}
DIA = date(2026, 12, 7)


def _ctx(tabelas=None, pedido=None, lojista=None, autorizacao=False):
    metricas.ordem()
    ficha = modulo_ficha.Ficha(pedido={"lojista_id": "x", "registro_robbin_consultado": True, **(pedido or {})},
                               dia=DIA, lojista=lojista or {}, tabelas=tabelas or {}, base=None)
    return metricas.Contexto(ficha, POL, SEM, autorizacao)


def _rodar(ctx, id, **ja):
    ctx.r.update(ja)
    ctx.atual = id
    return metricas.REGISTRO[id].funcao(ctx)


def _titulo(vencimento, devido, pago_em=None, pago=None, id="t"):
    return {"titulo_id": id, "vencimento": vencimento, "valor_devido": Decimal(devido),
            "data_pagamento": pago_em, "valor_pago": None if pago is None else Decimal(pago)}


# --- 1. Estrutura -----------------------------------------------------------------

def test_cada_metrica_da_semantica_tem_funcao_pelo_mesmo_id_e_vice_versa():
    metricas.ordem()
    assert set(SEM) == set(metricas.REGISTRO)


def test_a_ordem_respeita_as_dependencias():
    ordem = metricas.ordem()
    posicao = {id: i for i, id in enumerate(ordem)}
    for id, r in metricas.REGISTRO.items():
        if r.depende != ("*",):
            assert all(posicao[d] < posicao[id] for d in r.depende), id
    assert ordem[-1] == "dados_faltando"


def test_os_criterios_da_politica_sao_os_da_semantica():
    da_semantica = {m.id for m in SEM.values() if "(×" in m.definicao}
    assert set(POL.criterios) == da_semantica


def test_o_peso_de_cada_criterio_bate_com_a_definicao_da_semantica():
    for id, c in POL.criterios.items():
        assert f"(×{POL.peso(id)})" in SEM[id].definicao, id


def test_a_politica_yml_bate_com_as_tabelas_da_politica_md():
    texto = (RAIZ / "docs" / "politica.md").read_text(encoding="utf-8")
    categorias = re.findall(r"^\| (\d+) a \d+ \| (\d+)%", texto, re.M)
    assert [(int(n), int(f)) for n, f in categorias] == [(c.nota_a_partir_de, c.fracao_pct) for c in POL.categorias]
    parametros = {
        "Desconto sobre a mediana dos parecidos": f"{POL.valor.parecidos_desconto_pct}%",
        "Mínimo de negócios parecidos": f"{POL.valor.parecidos_minimo}",
        "Escada de limite": f"{str(POL.valor.escada_multiplo).replace('.', ',')}×",
        "Prazo: folga sobre o ciclo e teto": f"{POL.valor.prazo_folga_dias} dias; {POL.valor.prazo_maximo_dias} dias",
        "Margem do setor": f"{str(POL.valor.margem_do_setor_pct).replace('.', ',')}%",
        "Desconto no teto em momento ruim": str(POL.valor.momento_ruim_fator).replace(".", ","),
        "Distância de um corte para o caso de borda": f"{POL.borda.distancia_do_corte} pontos",
        "Sócio relevante": f"{POL.definicoes.socio_relevante_participacao_pct}% do capital",
        "Compras mínimas numa categoria para o ciclo próprio": f"{POL.valor.compras_para_ciclo_proprio} nos 12 meses",
        "Tolerância de pagamento em dia com a distribuidora": f"{POL.definicoes.tolerancia_em_dia_dias} dias",
        "Nota para 100% sem alerta, com histórico": f"{POL.sem_alerta.nota_para_100_pct}",
        "Contradição: tempo de cliente": f"{POL.contradicoes.tempo_de_cliente_folga_meses} meses",
        "Contradição: compras por mês na distribuidora":
            f"{str(POL.contradicoes.compras_por_mes_acima_de_vezes).replace('.', ',')}×",
    }
    for nome, valor in parametros.items():
        linha = next((l for l in texto.splitlines() if l.startswith(f"| {nome} |")), None)
        assert linha is not None, f"politica.md, seção 12, sem a linha {nome!r}"
        assert valor in linha, f"{nome}: o YAML diz {valor!r}, a politica.md diz {linha!r}"


def test_o_teto_do_regime_muda_na_data_certa():
    casos = {date(2012, 6, 1): (60000, 3600000), date(2017, 12, 31): (60000, 3600000),
             date(2018, 1, 1): (81000, 4800000), date(2026, 12, 31): (81000, 4800000),
             date(2027, 1, 1): (110000, 4800000), date(2028, 1, 1): (140000, 4800000)}
    for dia, (mei, simples) in casos.items():
        t = POL.teto_do_regime_em(dia)
        assert (t.mei, t.simples_nacional) == (mei, simples), dia


def test_toda_coluna_de_data_do_contrato_tem_regra_de_corte():
    contrato = modulo_contrato.carregar()
    datas = {f"{t.nome}.{c.nome}" for t in contrato.tabelas for c in t.colunas if c.tipo in (Tipo.data, Tipo.mes)}
    assert datas == set(modulo_ficha.CORTES)


def test_o_motor_nao_importa_ia_nem_agentes():
    codigo = ("import sys, motor.medicao, motor.ficha, motor.limite, motor.regras, motor.metricas;"
              "motor.metricas.ordem();"
              "print(sorted(m for m in sys.modules if m.split('.')[0] in ('ia', 'agentes', 'anthropic')))")
    saida = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, capture_output=True, text=True, check=True)
    assert saida.stdout.strip() == "[]"


def test_a_medicao_recusa_prod(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["medicao", "prod"])
    assert medicao.main() == 2
    assert "recusado" in capsys.readouterr().out


def test_a_politica_recusa_campo_desconhecido(tmp_path):
    texto = (RAIZ / "semantica" / "politica.yml").read_text(encoding="utf-8") + "\ncampo_inventado: 1\n"
    arquivo = tmp_path / "politica.yml"
    arquivo.write_text(texto, encoding="utf-8")
    with pytest.raises(Exception, match="campo_inventado"):
        modulo_politica.carregar.__wrapped__(arquivo)


# --- 2. Números nos cortes ----------------------------------------------------------

def test_a_nota_vai_de_0_a_100_com_tudo_neutro_em_50():
    assert limite.nota_da_soma(0, -30, 20, POL) == 50
    assert limite.nota_da_soma(-30, -30, 20, POL) == 0
    assert limite.nota_da_soma(20, -30, 20, POL) == 100
    assert limite.nota_da_soma(-3, -30, 20, POL) == 45
    assert limite.nota_da_soma(10, -30, 20, POL) == 75


def test_criterio_sem_dado_fica_fora_da_soma_e_dos_limites():
    resultados = {id: Resultado(CALCULADA, None, 0, POL.peso(id)) for id in POL.criterios}
    resultados["dependencia"] = Resultado(FALTA)
    conta = limite.somar(resultados, POL)
    assert "dependencia" in conta["fora"]
    sem_dependencia = sum(POL.criterios[i].escala[1] * POL.peso(i) for i in POL.criterios if i != "dependencia")
    assert conta["maximo"] == sem_dependencia


def test_a_categoria_pela_nota():
    casos = {"100": 100, "80": 100, "79.99": 75, "60": 75, "59.99": 50, "50": 50, "49.99": 25, "40": 25,
             "39.99": 0, "0": 0}
    for nota, fracao in casos.items():
        assert POL.fracao(Decimal(nota)) == fracao, nota


def test_sem_alerta_o_100_comeca_mais_cedo():
    corte = POL.sem_alerta.nota_para_100_pct
    assert POL.fracao(Decimal(corte), sem_alerta=True) == 100
    assert POL.fracao(Decimal(corte), sem_alerta=False) == 75
    assert POL.fracao(Decimal(corte) - Decimal("0.01"), sem_alerta=True) == 75
    assert POL.cortes_da_nota(sem_alerta=True)[0] == corte


def test_os_sinais_de_fraude_da_politica_sao_os_da_semantica():
    da_semantica = {m.id for m in SEM.values() if m.definicao.startswith("Sinal de fraude")}
    assert set(POL.sem_alerta.sinais_de_fraude) == da_semantica


def _marca_sem_alerta(**mudar):
    neutros = {id: Resultado(CALCULADA, None, 0, POL.peso(id)) for id in POL.criterios}
    sinais = {id: Resultado(CALCULADA, False) for id in (*POL.sem_alerta.sinais_de_fraude, *regras.REGRAS)}
    ja = {**neutros, **sinais, "novo_na_distribuidora": Resultado(CALCULADA, False), **mudar}
    return _rodar(_ctx(), "sem_alerta", **ja).valor


def test_o_que_e_alerta():
    assert _marca_sem_alerta() is True
    # Ruim em critério de importância baixa (×1) não é alerta; em alta ou média, é.
    assert _marca_sem_alerta(tendencia_da_compra=Resultado(CALCULADA, None, -1, 1)) is True
    assert _marca_sem_alerta(score_do_bureau=Resultado(CALCULADA, None, -2, 2)) is False
    assert _marca_sem_alerta(pior_atraso=Resultado(FALTA, None, -1, 3)) is False
    assert _marca_sem_alerta(mix_novo=Resultado(CALCULADA, True)) is False
    assert _marca_sem_alerta(restricao_ativa_no_cnpj=Resultado(CALCULADA, True)) is False
    assert _marca_sem_alerta(atraso_em_aberto_com_a_robbin=Resultado(FALTA)) is False
    assert _marca_sem_alerta(novo_na_distribuidora=Resultado(CALCULADA, True)) is False


def test_pct_pago_em_dia_nos_cortes():
    venc = DIA - timedelta(days=60)

    def pontos(em_dia, atrasado):
        ts = [_titulo(venc, em_dia, venc, em_dia, "a"), _titulo(venc, atrasado, venc + timedelta(days=10), atrasado, "b")]
        return _rodar(_ctx({"pagamentos_distribuidora": ts}), "pct_pago_em_dia").pontos

    assert pontos("95", "5") == 1
    assert pontos("94.9", "5.1") == 0
    assert pontos("80", "20") == 0
    assert pontos("79.9", "20.1") == -2


def test_a_tolerancia_de_em_dia_e_de_3_dias():
    venc = DIA - timedelta(days=60)
    tol = POL.definicoes.tolerancia_em_dia_dias

    def resultado(dias, id):
        ts = [_titulo(venc, "100", venc + timedelta(days=dias), "100")]
        return _rodar(_ctx({"pagamentos_distribuidora": ts}), id)

    assert resultado(tol, "pct_pago_em_dia").pontos == 1
    assert resultado(tol, "pior_atraso").pontos == 1
    assert resultado(tol + 1, "pct_pago_em_dia").pontos == -2
    assert resultado(tol + 1, "pior_atraso").valor == tol + 1  # passou da tolerância: conta o atraso inteiro


def test_sem_titulos_vencidos_o_pagamento_nao_se_aplica():
    r = _rodar(_ctx({"pagamentos_distribuidora": []}), "pct_pago_em_dia")
    assert (r.situacao, r.pontos) == (NAO_SE_APLICA, -1)


def test_a_regra_dura_da_distribuidora_comeca_em_30_dias_sem_tolerancia():
    def bate(dias):
        ts = [_titulo(DIA - timedelta(days=dias), "100")]
        return _rodar(_ctx({"pagamentos_distribuidora": ts}), "atraso_grave_com_a_distribuidora").valor

    assert bate(30) is True
    assert bate(29) is False


def test_o_registro_da_robbin_nao_consultado_manda_para_o_analista():
    r = _rodar(_ctx(pedido={"registro_robbin_consultado": False}), "atraso_em_aberto_com_a_robbin")
    assert (r.situacao, r.quando_falta) == (FALTA, "mandar para analista")


def test_fundar_a_empresa_nao_e_troca_de_socio():
    abertura = DIA - timedelta(days=60)
    socios = [{"pessoa_ref": "p", "data_entrada": abertura, "data_saida": None}]
    r = _rodar(_ctx({"socios": socios}, lojista={"data_abertura": abertura}), "troca_recente_de_socio")
    # Sem troca além da fundação, o critério fica fora da soma e dos limites (D16v).
    assert (r.situacao, r.pontos) == (NAO_SE_APLICA, None)
    neutros = {id: Resultado(CALCULADA, None, 0, POL.peso(id)) for id in POL.criterios}
    conta = limite.somar({**neutros, "troca_recente_de_socio": r}, POL)
    assert "troca_recente_de_socio" in conta["fora"]
    assert conta["minimo"] == limite.somar(neutros, POL)["minimo"] - POL.criterios["troca_recente_de_socio"].escala[0] * POL.peso("troca_recente_de_socio")
    socios.append({"pessoa_ref": "q", "data_entrada": abertura + timedelta(days=10), "data_saida": None})
    assert _rodar(_ctx({"socios": socios}, lojista={"data_abertura": abertura}), "troca_recente_de_socio").pontos == -2


def _credito(id, dias_atras, escada, pagas_em_dia):
    concessao = DIA - timedelta(days=dias_atras)
    venc = concessao + timedelta(days=30)
    credito = {"credito_id": id, "data_concessao": concessao, "valor": Decimal(1000), "escada": escada}
    parcela = {"credito_id": id, "vencimento": venc, "valor_parcela": Decimal(1000),
               "data_pagamento": venc if pagas_em_dia else venc + timedelta(days=5)}
    return credito, parcela


def test_a_escada_limita_a_15_vezes_o_ultimo_credito_pago_em_dia():
    antigo, p_antigo = _credito("a", 200, False, True)
    degrau, p_degrau = _credito("b", 100, True, False)
    ctx = _ctx({"creditos_robbin": [antigo, degrau], "parcelas_robbin": [p_antigo, p_degrau]})
    assert teto_da_escada(ctx)["teto"] == Decimal(1000) * POL.valor.escada_multiplo
    sem_pago, p_sem = _credito("c", 200, False, False)
    ctx = _ctx({"creditos_robbin": [sem_pago, degrau], "parcelas_robbin": [p_sem, p_degrau]})
    assert teto_da_escada(ctx)["teto"] is None  # D16v: sem crédito pago em dia, sem teto da escada
    ctx = _ctx({"creditos_robbin": [degrau, antigo | {"data_concessao": DIA - timedelta(days=10)}],
                "parcelas_robbin": [p_degrau, p_antigo]})
    assert teto_da_escada(ctx) is None  # o mais recente não é degrau


def _resultados(**trocas):
    r = {id: Resultado(CALCULADA, False) for id in regras.REGRAS}
    r["dados_faltando"] = Resultado(CALCULADA, [])
    r["valor_permitido"] = Resultado(CALCULADA, Decimal(1000))
    r["prazo_maximo"] = Resultado(CALCULADA, 45)
    r["condicoes_obrigatorias"] = Resultado(CALCULADA, [])
    r["categoria_da_nota"] = Resultado(CALCULADA, 75)
    r.update(trocas)
    return r


def _ficha_do_pedido(valor="800", prazo=30):
    return modulo_ficha.Ficha({"valor": Decimal(valor), "prazo_dias": prazo}, DIA, {}, {}, None)


def test_a_ordem_da_decisao_de_partida():
    analista = Resultado(CALCULADA, [{"id": "x", "campos": [], "quando_falta": "mandar para analista"},
                                     {"id": "y", "campos": ["pedidos.valor"], "quando_falta": "pedir dado"}])
    pedir = Resultado(CALCULADA, [{"id": "y", "campos": ["pedidos.valor"], "quando_falta": "pedir dado"}])
    batida = {"cnpj_irregular": Resultado(CALCULADA, True)}
    f = _ficha_do_pedido()
    assert limite.decidir(_resultados(**batida, dados_faltando=analista), f)["decisao"] == "recusar"
    assert limite.decidir(_resultados(dados_faltando=analista), f)["decisao"] == "mandar para analista"
    assert limite.decidir(_resultados(dados_faltando=pedir), f)["decisao"] == "pedir dado"


def _com_cronograma(f, nivel="média", **trocas):
    """Os resultados com o cronograma que a métrica daria: o menor entre o pedido e o permitido, no nível."""
    r = _resultados(nivel_de_confianca=Resultado(CALCULADA, nivel), **trocas)
    valor = min(f.pedido["valor"], r["valor_permitido"].valor)
    prazo_unico = min(f.pedido["prazo_dias"], r["prazo_maximo"].valor)
    r["cronograma_de_parcelas"] = Resultado(CALCULADA, limite.cronograma(valor, nivel, prazo_unico, POL))
    return r


def test_a_decisao_pelo_valor():
    f = _ficha_do_pedido("800", 60)
    d = limite.decidir(_com_cronograma(f), f)
    assert (d["decisao"], d["valor"], d["prazo_dias"]) == ("aprovar", Decimal("800.00"), 90)  # média: 30, 60, 90
    assert [p["valor"] for p in d["parcelas"]] == [Decimal("266.67"), Decimal("266.67"), Decimal("266.66")]
    assert (d["nivel_de_confianca"], d["numero_de_parcelas"]) == ("média", 3)
    d = limite.decidir(_com_cronograma(f, "pagamento único"), f)
    assert (d["prazo_dias"], d["numero_de_parcelas"], d["prazo_reduzido"]) == (45, 1, True)  # D16f, só no único
    g = _ficha_do_pedido("1500")
    d = limite.decidir(_com_cronograma(g), g)
    assert (d["decisao"], d["valor"]) == ("aprovar uma parte", Decimal("1000.00"))
    d = limite.decidir(_com_cronograma(g, condicoes_obrigatorias=Resultado(CALCULADA, ["liberação em partes"])), g)
    assert (d["decisao"], d["valor"]) == ("aprovar com condição", Decimal("1000.00"))
    d = limite.decidir(_resultados(valor_permitido=Resultado(CALCULADA, Decimal(0))), f)
    assert d["decisao"] == "recusar"


def test_o_corte_na_data_do_pedido():
    depois, antes = DIA + timedelta(days=1), DIA - timedelta(days=1)
    assert modulo_ficha.cortar("compras", [{"data": depois}, {"data": DIA}], DIA) == [{"data": DIA}]
    pago = modulo_ficha.cortar("pagamentos_distribuidora", [{"vencimento": depois + timedelta(days=30),
                                                             "data_pagamento": depois, "valor_pago": 1}], DIA)
    assert pago[0]["data_pagamento"] is None and pago[0]["valor_pago"] is None  # pago depois: não pago na data
    assert pago[0]["vencimento"] > DIA  # o vencimento futuro já era sabido
    assert modulo_ficha.cortar("socios", [{"data_entrada": antes, "data_saida": depois}], DIA)[0]["data_saida"] is None
    assert modulo_ficha.cortar("declaracoes", [{"data": DIA}, {"data": antes}], DIA) == [{"data": antes}]
    assert modulo_ficha.cortar("autorizados_recebiveis", [{"mes": "2026-12"}, {"mes": "2027-01"}], DIA) == [
        {"mes": "2026-12"}]


# --- 3. O conjunto de desenvolvimento -------------------------------------------------

COPIA = ouro_local.caminho("dev")
pede_a_copia = pytest.mark.skipif(not COPIA.exists(), reason="sem a cópia local do ouro de dev")


@pytest.fixture(scope="module")
def rodada():
    saidas, _ = medicao.rodar("dev")
    return {s["pedido_id"]: s for s in saidas}


@pede_a_copia
def test_os_pedidos_de_dev_rodam_e_dao_o_mesmo_resultado_duas_vezes(rodada):
    de_novo, _ = medicao.rodar("dev")
    assert len(rodada) == len(de_novo) > 0
    for s in de_novo:
        a = rodada[s["pedido_id"]]
        assert (s["decisao"], s["nota"], s["valor_permitido"]) == (a["decisao"], a["nota"], a["valor_permitido"])


@pede_a_copia
def test_nota_permitido_e_regra_dura(rodada):
    for s in rodada.values():
        assert Decimal(0) <= Decimal(s["nota"]) <= Decimal(100)
        teto = s["rodadas"][-1]["metricas"]["teto"].get("valor")
        if s["valor_permitido"] is not None:
            assert Decimal(s["valor_permitido"]) <= Decimal(teto)
        if s["regras_duras"]["batem"]:
            assert s["decisao"]["decisao"] == "recusar"
        if s["decisao"]["decisao"] in ("aprovar", "aprovar uma parte", "aprovar com condição"):
            assert Decimal(s["decisao"]["valor"]) <= Decimal(s["valor_permitido"])


@pede_a_copia
def test_cada_metrica_sai_calculada_ou_na_lista_do_que_falta(rodada):
    for s in rodada.values():
        trilha = s["rodadas"][-1]["metricas"]
        faltando = {f["id"] for f in s["dados_faltando"]}
        for id, r in trilha.items():
            assert r["situacao"] in (CALCULADA, NAO_SE_APLICA, FALTA, SEM_AUTORIZACAO), id
            if r["situacao"] == FALTA:
                assert id in faltando, (s["pedido_id"], id)


@pede_a_copia
def test_nenhum_fato_da_ficha_e_depois_do_pedido():
    base = modulo_ficha.Base.carregar("dev")
    for p in base.pedidos():
        f = modulo_ficha.montar(base, p["pedido_id"])
        for coluna, regra in modulo_ficha.CORTES.items():
            tabela, nome = coluna.split(".")
            if regra[0] in ("some", "vazio"):
                for linha in f.t(tabela):
                    valor = linha.get(nome)
                    if valor is not None:
                        assert (valor <= f.dia.isoformat()[:7]) if isinstance(valor, str) else valor <= f.dia, coluna


def _sql(consulta, *parametros):
    banco = sqlite3.connect(f"file:{COPIA}?mode=ro", uri=True)
    try:
        return banco.execute(consulta, parametros).fetchone()[0]
    finally:
        banco.close()


COMPRA_MEDIA = """
WITH itens AS (
  SELECT c.compra_id, c.categoria, MIN(c.data) AS data, SUM(CAST(c.valor_bruto AS REAL)) AS bruto
  FROM compras c WHERE c.lojista_id = ?1 AND c.cancelada = 0 AND c.data > date(?2, '-12 months') AND c.data <= ?2
  GROUP BY c.compra_id, c.categoria),
dev AS (
  SELECT d.compra_id, d.categoria, SUM(CAST(d.valor AS REAL)) AS valor FROM devolucoes d
  WHERE d.lojista_id = ?1 AND d.data <= ?2 GROUP BY d.compra_id, d.categoria)
SELECT (SELECT SUM(i.bruto - COALESCE(d.valor, 0)) FROM itens i LEFT JOIN dev d USING (compra_id, categoria))
       / (SELECT COUNT(DISTINCT substr(data, 1, 7)) FROM itens)
"""

PCT_EM_DIA = """
WITH t AS (
  SELECT titulo_id, MIN(vencimento) AS venc, MAX(CAST(valor_devido AS REAL)) AS devido,
         SUM(CASE WHEN data_pagamento <= ?2 AND julianday(data_pagamento) <= julianday(vencimento) + ?3
                  THEN CAST(valor_pago AS REAL) ELSE 0 END) AS em_dia
  FROM pagamentos_distribuidora WHERE lojista_id = ?1 GROUP BY titulo_id)
SELECT 100.0 * SUM(MIN(em_dia, devido)) / SUM(devido) FROM t
WHERE venc > date(?2, '-12 months') AND venc < ?2
"""

PIOR_ATRASO = """
WITH t AS (
  SELECT titulo_id, MIN(vencimento) AS venc, MAX(CAST(valor_devido AS REAL)) AS devido,
         SUM(CASE WHEN data_pagamento <= ?2 THEN CAST(valor_pago AS REAL) ELSE 0 END) AS pago,
         MAX(CASE WHEN data_pagamento <= ?2 THEN data_pagamento END) AS ultima
  FROM pagamentos_distribuidora WHERE lojista_id = ?1 GROUP BY titulo_id),
a AS (
  SELECT CASE WHEN pago < devido - 0.01 THEN julianday(?2) - julianday(venc)
              ELSE MAX(julianday(COALESCE(ultima, venc)) - julianday(venc), 0) END AS dias
  FROM t WHERE venc > date(?2, '-12 months') AND venc < ?2)
SELECT MAX(CASE WHEN dias <= ?3 THEN 0 ELSE dias END) FROM a
"""

SALDO_ROBBIN = """
SELECT COALESCE(SUM(CAST(p.valor_parcela AS REAL)), 0) FROM parcelas_robbin p
JOIN creditos_robbin c USING (credito_id)
WHERE c.lojista_id = ?1 AND c.data_concessao <= ?2 AND (p.data_pagamento IS NULL OR p.data_pagamento > ?2)
"""

ABERTO_ROBBIN = """
SELECT COUNT(*) > 0 FROM parcelas_robbin p JOIN creditos_robbin c USING (credito_id)
WHERE c.lojista_id = ?1 AND c.data_concessao <= ?2 AND p.vencimento < ?2
  AND (p.data_pagamento IS NULL OR p.data_pagamento > ?2)
"""


@pede_a_copia
def test_conferencia_independente_em_sql(rodada):
    tol = POL.definicoes.tolerancia_em_dia_dias
    for s in rodada.values():
        loj, dia = s["lojista_id"], s["ficha"]["data"].isoformat()
        m = s["rodadas"][0]["metricas"]
        if m["compra_media_mensal"]["situacao"] == CALCULADA:
            assert float(m["compra_media_mensal"]["valor"]) == pytest.approx(_sql(COMPRA_MEDIA, loj, dia), abs=0.01)
        if m["pct_pago_em_dia"]["situacao"] == CALCULADA:
            assert float(m["pct_pago_em_dia"]["valor"]) == pytest.approx(_sql(PCT_EM_DIA, loj, dia, tol), abs=0.01)
            assert m["pior_atraso"]["valor"] == _sql(PIOR_ATRASO, loj, dia, tol)
        if m["saldo_devedor"]["situacao"] == CALCULADA:
            assert float(m["saldo_devedor"]["valor"]) == pytest.approx(_sql(SALDO_ROBBIN, loj, dia), abs=0.01)
            assert m["atraso_em_aberto_com_a_robbin"]["valor"] == bool(_sql(ABERTO_ROBBIN, loj, dia))
