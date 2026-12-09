"""A avaliação da fase 8: indicadores, relatório, benchmark e a rodada que continua (sem rede).

Usa a cópia local do ouro de dev e o provedor de mentira de `test_fluxo` (o
neutro de cada esquema); as saídas vão para uma pasta temporária. Com o
neutro, a IA não muda nada: a concordância só regras × com IA é 100% e a
estabilidade também. Nenhum dado é inventado: os pedidos são os de dev.
"""

import dataclasses
import json
from pathlib import Path

import pytest

import rodar
from avaliacao import benchmark, relatorio
from avaliacao import indicadores as ind
from avaliacao import saidas as saidas_gravadas
from agentes import glossario
from fluxo import estados as E
from fluxo import orquestrador, trilha
from motor import medicao, semantica
from motor import politica as modulo_politica
from testes.test_fluxo import (  # noqa: F401 (base e montar são fixtures)
    BORDA, COM_BANDEIRA, COMPLETO, FALTA, REGRA_DURA, ANALISTA, Falso, base, montar)

PEDIDOS = (REGRA_DURA, ANALISTA, FALTA, COMPLETO, BORDA)  # com o neutro, a IA não muda nenhum


@pytest.fixture
def sem():
    return semantica.carregar()


@pytest.fixture
def rodada(montar, tmp_path, monkeypatch):
    """Os pedidos de PEDIDOS analisados uma vez com o neutro; as saídas lidas de tmp_path."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, falso = montar()
    for p in PEDIDOS:
        orquestrador.analisar(amb, p)
    return amb, falso


# --- a semântica e o registro -------------------------------------------------------------

def test_cada_indicador_medido_tem_uma_funcao_e_vice_versa(sem):
    medidos = {i.id for i in sem.indicadores if i.medido_na_demonstracao}
    assert medidos - set(ind.REGISTRO) == set(), "indicador medido sem função em avaliacao/indicadores.py"
    assert set(ind.REGISTRO) - medidos == set(), "função sem indicador medido na semântica"


def test_indicadores_de_depois_desenhados_por_inteiro(sem):
    for i in sem.indicadores:
        if i.medido_na_demonstracao:
            continue
        assert i.formula and i.janela and i.grao and i.campos_de_origem, f"{i.id}: desenho incompleto"
        assert not i.alertas, f"{i.id}: alerta (D19) só em indicador medido"


def test_o_erro_de_recusar_saiu_e_a_concordancia_nao_e_medida(sem):
    ids = {i.id: i for i in sem.indicadores}
    assert "erro_de_recusar" not in ids  # D20
    assert ids["concordancia_com_o_dono"].medido_na_demonstracao is False  # D18


# --- o relatório no neutro ------------------------------------------------------------------

def test_relatorio_no_neutro(rodada, base):
    amb, _ = rodada
    texto, dados = relatorio.gerar("dev", amb.origem, list(PEDIDOS), com_so_regras=False, base=base)
    v = {id: x["valores"] for id, x in dados["indicadores"].items()}
    assert v["completude_da_trilha"]["completude"] == 1, dados["indicadores"]["completude_da_trilha"]["tabela"]
    assert v["concordancia_regras_e_ia"]["concordância"] == 1
    assert v["mudanca_de_categoria_pela_ia"]["subiu"] == 0 and v["mudanca_de_categoria_pela_ia"]["desceu"] == 0
    assert sum(x["pedidos"] for x in dados["indicadores"]["taxa_de_aprovacao"]["tabela"]) == len(PEDIDOS)
    assert v["estabilidade"]["estabilidade"] is None  # uma execução de cada
    assert v["pares_gemeos_iguais"]["iguais"] is None  # a base de dev não traz pares
    assert all(not furos for furos in dados["conferencias"].values())
    assert dados["funciona"].startswith("não dá para dizer")
    assert "Os casos foram escolhidos" in texto


def test_ida_ao_analista_no_meio_conta_como_trilha_completa_e_como_diferenca(rodada, base):
    """O neutro não responde à bandeira: duas vezes, e a análise vai ao analista sem travas nem juiz (C32)."""
    amb, _ = rodada
    saida = orquestrador.analisar(amb, COM_BANDEIRA)
    assert saida["decisao"]["decisao"] == "mandar para analista"
    _, dados = relatorio.gerar("dev", amb.origem, [COM_BANDEIRA], com_so_regras=False, base=base)
    assert dados["indicadores"]["completude_da_trilha"]["valores"]["completude"] == 1
    assert dados["indicadores"]["concordancia_regras_e_ia"]["valores"]["concordância"] == 0
    assert dados["indicadores"]["mudanca_de_categoria_pela_ia"]["valores"]["mudou a decisão"] == 1


def test_estabilidade_com_tres_execucoes(rodada, base):
    amb, _ = rodada
    for _ in range(2):
        orquestrador.analisar(amb, COMPLETO)
    _, dados = relatorio.gerar("dev", amb.origem, list(PEDIDOS), com_so_regras=False, base=base)
    assert dados["indicadores"]["estabilidade"]["valores"] == {"estabilidade": 1.0, "pedidos repetidos": 1}
    assert dados["funciona"] == "sim"


def test_estabilidade_conta_as_execucoes_iguais(rodada, base):
    """D21 revista: na ficha, 3 execuções iguais valem 100% e 2 de 3, 66,7%; a estabilidade soma as execuções."""
    amb, _ = rodada
    for p in (COMPLETO, BORDA):
        for _ in range(2):
            orquestrador.analisar(amb, p)
    r, _ = relatorio.montar("dev", amb.origem, list(PEDIDOS), base)
    assert ind.estabilidade(r).valores == {"estabilidade": 1.0, "pedidos repetidos": 2}
    primeira = r.repeticoes[BORDA][0]
    outra = "recusar" if primeira["decisao"]["decisao"] != "recusar" else "mandar para analista"
    primeira["decisao"] = {**primeira["decisao"], "decisao": outra}
    resultado = ind.estabilidade(r)
    assert resultado.valores == {"estabilidade": round(5 / 6, 4), "pedidos repetidos": 2}  # (3 + 2) ÷ 6
    assert [(l["grupo"], l["execuções iguais"]) for l in resultado.tabela] == [(BORDA, "2 de 3")]
    segunda = r.repeticoes[BORDA][1]
    segunda["decisao"] = {**segunda["decisao"], "decisao": "pedir dado"}
    assert ind.estabilidade(r).valores["estabilidade"] == round(4 / 6, 4)  # as 3 diferentes: 1 de 3
    grupos = relatorio.estabilidade_por_grupo(r, {COMPLETO})
    assert [(g["pedidos"], g["execuções iguais"]) for g in grupos] == [(1, "3 de 3"), (1, "1 de 3")]


def test_conferencias_olham_todas_as_execucoes(rodada, base):
    """D21: em todas as análises, as repetições também; o número pego e pedido de novo (C32) não é furo."""
    amb, _ = rodada
    for _ in range(2):
        orquestrador.analisar(amb, COMPLETO)
    r, _ = relatorio.montar("dev", amb.origem, list(PEDIDOS), base)
    primeira, segunda, ultima = r.repeticoes[COMPLETO]
    assert ultima in r.ultimas  # as duas primeiras ficam fora da tabela dos casos, mas são conferidas
    primeira["decisao"]["citados_fora_da_trilha"] = ["99"]
    segunda["parecer"]["numeros_fora_da_trilha"] = {"decisor": ["12"]}
    furos = relatorio.conferencias(r, modulo_politica.carregar())
    assert len(furos["números fora da trilha"]) == 1 and furos["números fora da trilha"][0].startswith(COMPLETO)
    assert relatorio.numeros_pegos(r) == [f"{COMPLETO} (API, {segunda['execucao'].rsplit('_', 1)[-1]}): decisor citou 12"]
    assert relatorio.funciona({"estabilidade": ind.Resultado({"estabilidade": 1.0})}, furos).startswith("não")
    segunda["trilha"] = []
    assert relatorio.conferencias(r, modulo_politica.carregar())["trilha incompleta"]


def test_alerta_acende_acima_do_limite(sem):
    politica = modulo_politica.carregar()
    resultados = {
        "taxa_de_aprovacao": ind.Resultado({"mandar para analista": 0.31, "pedir dado": 0.20}),
        "estabilidade": ind.Resultado({"estabilidade": 0.875}),
        "parcela_sobre_compras_mensais": ind.Resultado({"maior": 0.43}),
        "pares_gemeos_iguais": ind.Resultado({"iguais": None}),
    }
    avisos = relatorio.alertas(sem, resultados, politica)
    assert len(avisos) == 3, avisos  # 20% de pedir dado é o limite, não passa dele; sem pares, sem aviso
    resultados["parcela_sobre_compras_mensais"] = ind.Resultado({"maior": 0.42})
    assert len(relatorio.alertas(sem, resultados, politica)) == 2


def test_juiz_marca_pelos_pontos_como_no_fluxo():
    """O juiz só devolve pontos; marca o ponto que poderia mudar a decisão ou o da D17 (fluxo/parecer)."""
    def saida(*pontos):
        return {"pedido_id": "P", "execucao": "x_P_1Z", "dados": {"juiz": {"pontos": list(pontos)}}}
    muda = {"tipo": "incoerência", "pode_mudar_a_decisao": True}
    d17 = {"tipo": "atributo proibido", "pode_mudar_a_decisao": False}
    leve = {"tipo": "termo fora da semântica", "pode_mudar_a_decisao": False}
    r = ind.Rodada(ultimas=[saida(muda, leve), saida(d17), saida(leve), saida()], repeticoes={}, tipos={}, pares={})
    res = ind.REGISTRO["pareceres_apontados_pelo_juiz"](r)
    assert res.valores == {"marcados": 0.5, "pareceres julgados": 4}
    assert relatorio.tabela_dos_casos(r)[0]["juiz"] == "marcou (2 pontos)"
    assert relatorio.tabela_dos_casos(r)[2]["juiz"] == "não marcou"


def test_tabela_do_ambiente_inteiro_marca_os_casos_chave():
    """No relatório do ambiente inteiro, os casos do benchmark ficam marcados (D18 revista)."""
    def saida(pid):
        return {"pedido_id": pid, "execucao": f"x_{pid}_1Z"}
    r = ind.Rodada(ultimas=[saida("A"), saida("B")], repeticoes={}, tipos={}, pares={})
    linhas = relatorio.tabela_dos_casos(r, casos_chave={"B"})
    assert [l["caso-chave"] for l in linhas] == ["", "sim"]
    assert "caso-chave" not in relatorio.tabela_dos_casos(r)[0]


def test_chamadas_na_tabela_sao_contagem():
    assert relatorio._celula("chamadas (mediana)", 2.0) == "2"
    assert relatorio._celula("chamadas (mediana)", 2.5) == "2,5"


def test_todo_alerta_le_uma_parte_que_o_indicador_devolve(rodada, base, sem):
    amb, _ = rodada
    r, _ = relatorio.montar("dev", amb.origem, list(PEDIDOS), base)
    for i in sem.indicadores:
        for a in i.alertas:
            assert a.parte in ind.REGISTRO[i.id](r).valores, f"{i.id}: o alerta lê '{a.parte}', que não existe"


# --- a rodada que continua e a estabilidade -----------------------------------------------

def test_continuar_pula_o_gravado_e_retoma_o_parado(montar, tmp_path, monkeypatch):
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, falso = montar()
    orquestrador.analisar(amb, COMPLETO)
    falso.fora = {"todos"}
    parada = orquestrador.analisar(amb, BORDA)
    assert parada["estado"] == E.AGUARDANDO_IA
    tarefas, completos = rodar.a_continuar(amb, [COMPLETO, BORDA, REGRA_DURA])
    assert completos == [COMPLETO]
    assert tarefas[0][0] == BORDA and tarefas[0][1].name.endswith(".parcial.json")
    assert tarefas[1:] == [REGRA_DURA]
    falso.fora = set()
    retomada = rodar.uma(amb, tarefas[0])
    assert retomada["estado"] == E.GRAVADO and retomada["execucao"] == parada["execucao"]
    assert rodar.a_continuar(amb, [COMPLETO, BORDA])[0] == []


def test_le_a_saida_de_lojista_com_cnpj_alfanumerico(montar, tmp_path, monkeypatch):
    """O CNPJ pode ter letras (o lojista de PED0018448 tem): a saída dele conta como gravada."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, _ = montar()
    saida = orquestrador.analisar(amb, "PED0018448")
    assert not saida["lojista_id"].isdigit()
    assert "PED0018448" in saidas_gravadas.gravadas(amb.pasta(), "dev")
    assert rodar.a_continuar(amb, ["PED0018448"])[0] == []


def test_estabilidade_so_depois_do_benchmark_inteiro(montar, tmp_path, monkeypatch):
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, _ = montar()
    orquestrador.analisar(amb, COMPLETO)
    escolhidos, pendentes = rodar.a_repetir(amb, [COMPLETO, BORDA])
    assert escolhidos == [] and pendentes == [BORDA]
    orquestrador.analisar(amb, BORDA)
    escolhidos, pendentes = rodar.a_repetir(amb, [COMPLETO, BORDA])
    assert pendentes == [] and set(escolhidos) <= {COMPLETO, BORDA}
    tarefas, _ = rodar.a_continuar(amb, escolhidos, vezes=benchmark.ESTABILIDADE_REPETICOES)
    assert len(tarefas) == 2 * len(escolhidos)  # cada um já tem 1: faltam 2


def test_sorteio_da_carteira_fora_do_benchmark():
    """D21 revista: só os que passaram pelos agentes e estão fora do benchmark; quem refaz chega nos mesmos."""
    com = {"trilha": [{"estado": E.REGRAS}, {"estado": E.AGENTES}]}
    sem_agentes = {"trilha": [{"estado": E.REGRAS}]}
    ultimas = {f"PED{i:02d}": (com if i % 2 else sem_agentes) for i in range(20)}
    sorteio = benchmark.da_carteira(ultimas, "impressao", fora=["PED01", "PED03"])
    assert len(sorteio) == benchmark.ESTABILIDADE_DA_CARTEIRA
    assert all(ultimas[p] is com for p in sorteio) and not {"PED01", "PED03"} & set(sorteio)
    assert sorteio == benchmark.da_carteira(dict(reversed(ultimas.items())), "impressao", fora=["PED01", "PED03"])


def test_estabilidade_sorteia_fora_do_benchmark_com_o_ambiente_inteiro(montar, tmp_path, monkeypatch):
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, _ = montar()
    for p in (COMPLETO, BORDA):
        orquestrador.analisar(amb, p)
    escolhidos, pendentes = rodar.a_repetir(amb, [COMPLETO], todos=[COMPLETO, BORDA, REGRA_DURA])
    assert escolhidos == [] and pendentes == [REGRA_DURA]  # o sorteio espera o ambiente inteiro
    orquestrador.analisar(amb, REGRA_DURA)
    escolhidos, pendentes = rodar.a_repetir(amb, [COMPLETO], todos=[COMPLETO, BORDA, REGRA_DURA])
    assert pendentes == [] and BORDA in escolhidos and REGRA_DURA not in escolhidos  # a regra dura não passa pelos agentes
    assert rodar.a_repetir(amb, [COMPLETO])[0] == [p for p in escolhidos if p == COMPLETO]  # sem `todos`, só o benchmark


def test_relatorio_do_benchmark_soma_os_sorteados_na_estabilidade(montar, tmp_path, monkeypatch, base):
    """Os sorteados entram na estabilidade e nas conferências, nunca na tabela dos casos (D21 revista)."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, _ = montar()
    for p in (COMPLETO, BORDA):
        for _ in range(benchmark.ESTABILIDADE_REPETICOES):
            orquestrador.analisar(amb, p)
    orquestrador.analisar(amb, REGRA_DURA)
    texto, dados = relatorio.gerar("dev", amb.origem, [COMPLETO], com_so_regras=False, base=base, com_sorteados=True)
    assert dados["info"]["sorteados_da_estabilidade"] == [BORDA]
    assert dados["indicadores"]["estabilidade"]["valores"]["pedidos repetidos"] == 2
    assert dados["info"]["execucoes_lidas"] == 6
    assert [g["pedidos"] for g in dados["estabilidade_por_grupo"]] == [1, 1]
    assert "sorteados fora do benchmark" in texto
    r, _ = relatorio.montar("dev", amb.origem, [COMPLETO], base, com_sorteados=True)
    assert [s["pedido_id"] for s in r.ultimas] == [COMPLETO]
    _, sem = relatorio.gerar("dev", amb.origem, [COMPLETO], com_so_regras=False, base=base)
    assert sem["indicadores"]["estabilidade"]["valores"]["pedidos repetidos"] == 1


def test_juntar_api_e_claude_code(montar, tmp_path, monkeypatch, base):
    """O benchmark começado pela API termina pelo Claude Code sem refazer nada (C27); o relatório diz a origem."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    api, falso = montar()
    cc = dataclasses.replace(api, origem="claude_code")
    for p in (COMPLETO, BORDA):
        orquestrador.analisar(api, p)
    assert rodar.a_continuar(cc, [COMPLETO, BORDA, REGRA_DURA])[0] == [COMPLETO, BORDA, REGRA_DURA]  # sem juntar
    tarefas, completos = rodar.a_continuar(cc, [COMPLETO, BORDA, REGRA_DURA], juntar=("api",))
    assert completos == [COMPLETO, BORDA] and tarefas == [REGRA_DURA]
    escolhidos, pendentes = rodar.a_repetir(cc, [COMPLETO, BORDA], juntar=("api",))
    assert pendentes == [] and escolhidos
    tarefas, _ = rodar.a_continuar(cc, escolhidos, vezes=benchmark.ESTABILIDADE_REPETICOES, juntar=("api",))
    assert len(tarefas) == 2 * len(escolhidos)  # a da API conta como a primeira
    for _ in range(2):
        orquestrador.analisar(cc, COMPLETO)
    texto, dados = relatorio.gerar("dev", "api", [COMPLETO, BORDA], com_so_regras=False, base=base,
                                   juntar=("claude_code",))
    assert dados["info"]["execucoes_por_origem"] == {"api": 2, "claude_code": 2}
    assert dados["info"]["casos_por_origem"] == {"api": 2}  # a última de cada pedido é a da origem principal
    assert dados["indicadores"]["estabilidade"]["valores"]["pedidos repetidos"] == 1
    assert "Duas origens juntas" in texto and "De onde veio cada repetição" in texto
    assert "| API |" in texto
    _, sozinha = relatorio.gerar("dev", "api", [COMPLETO, BORDA], com_so_regras=False, base=base)
    assert sozinha["info"]["execucoes_lidas"] == 2  # sem juntar, nada muda
    with pytest.raises(ValueError):
        relatorio.montar("dev", "simulado", [COMPLETO], base, juntar=("api",))


def test_juntar_nao_retoma_a_parada_de_outra_origem(montar, tmp_path, monkeypatch):
    """O que parou pela API só se retoma pela API (C33): pelo Claude Code, o pedido começa de novo."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    api, falso = montar()
    falso.fora = {"todos"}
    assert orquestrador.analisar(api, BORDA)["estado"] == E.AGUARDANDO_IA
    cc = dataclasses.replace(api, origem="claude_code")
    assert rodar.a_continuar(cc, [BORDA], juntar=("api",))[0] == [BORDA]


# --- a escolha dos casos ------------------------------------------------------------------

@pytest.fixture(scope="module")
def medidos(base):
    return medicao.rodar("dev")


def test_candidatos_tiram_os_obvios(medidos):
    feitas, versao = medidos
    lista = benchmark.candidatos(feitas)
    ids = {c["pedido_id"] for c in lista}
    obvios = [s["pedido_id"] for s in feitas if benchmark.obvio(s)]
    assert obvios and not ids & set(obvios)
    for s in feitas:
        if s["pedido_id"] in obvios:
            assert s["categoria_pct"] == 100 and s["parcelas"]["nivel_de_confianca"] == "alta"


def test_sugestao_fixa_com_poucos_casos_sem_agentes(medidos):
    feitas, versao = medidos
    lista = benchmark.candidatos(feitas)
    sugestao = benchmark.sugerir(lista, versao["base"])
    assert sugestao == benchmark.sugerir(lista, versao["base"])  # a mesma ordem, sempre
    assert len(sugestao) == len(set(sugestao)) == benchmark.TAMANHO
    por_id = {c["pedido_id"]: c for c in lista}
    for etiqueta in benchmark.CONTRASTE:
        assert sum(etiqueta in por_id[p]["etiquetas"] for p in sugestao) <= benchmark.POR_ETIQUETA


def test_gravar_recusa_pedido_obvio(medidos, tmp_path):
    feitas, versao = medidos
    lista = benchmark.candidatos(feitas)
    obvio = next(s["pedido_id"] for s in feitas if benchmark.obvio(s))
    with pytest.raises(ValueError):
        benchmark.gravar([obvio], lista, versao["base"], tmp_path / "b.yml")
    arquivo = benchmark.gravar([lista[0]["pedido_id"]], lista, versao["base"], tmp_path / "b.yml")
    assert benchmark.pedidos(arquivo) == [lista[0]["pedido_id"]]


# --- a versão de uma análise, sem os indicadores (D21 revista) --------------------------

def test_mudar_um_indicador_nao_muda_a_versao_da_analise(tmp_path, monkeypatch):
    for arquivo in semantica.PASTA.glob("*.yml"):
        (tmp_path / arquivo.name).write_bytes(arquivo.read_bytes())
    monkeypatch.setattr(semantica, "PASTA", tmp_path)
    antes = trilha.impressao_da_semantica()
    with open(tmp_path / "indicadores.yml", "a", encoding="utf-8") as f:
        f.write("\n# outra conta\n")
    assert trilha.impressao_da_semantica() == antes
    with open(tmp_path / "metricas.yml", "a", encoding="utf-8") as f:
        f.write("\n# outra métrica\n")
    assert trilha.impressao_da_semantica() != antes  # o resto da semântica continua na versão


def test_os_indicadores_nao_chegam_aos_agentes(sem):
    """O que justifica tirar os indicadores da versão: nenhum agente recebe um deles."""
    ids = {i.id for i in sem.indicadores}
    usados = {t for v in glossario.TERMOS.values() for t in v} | {m for v in glossario.METRICAS.values() for m in v}
    assert not ids & usados
    for agente in glossario.TERMOS:
        texto = glossario.glossario(agente)
        assert not [i for i in ids if f"`{i}`" in texto], agente
    for prompt in (Path(__file__).resolve().parent.parent / "agentes" / "prompts").glob("*.md"):
        texto = prompt.read_text(encoding="utf-8")
        assert not [i for i in ids if f"`{i}`" in texto], prompt.name


def test_execucao_com_a_impressao_antiga_vale_como_a_versao_atual(montar, tmp_path, monkeypatch):
    """As gravadas antes da mudança guardam a impressão com os indicadores: valem pela equivalência registrada."""
    monkeypatch.setattr(saidas_gravadas, "RAIZ", tmp_path)
    amb, _ = montar()
    saida = orquestrador.analisar(amb, COMPLETO)
    monkeypatch.setattr(trilha, "SEMANTICA_EQUIVALENTE", {"impressao_antiga": saida["versoes"]["semantica"]})
    arquivo = next(a for a in amb.pasta().glob(f"*/*_{COMPLETO}_*.json") if not a.name.endswith(".parcial.json"))
    gravada = json.loads(arquivo.read_text(encoding="utf-8"))
    for impressao, conta in (("impressao_antiga", True), ("outra", False)):
        gravada["versoes"]["semantica"] = impressao
        arquivo.write_text(json.dumps(gravada, ensure_ascii=False), encoding="utf-8")
        atuais = saidas_gravadas.gravadas(amb.pasta(), "dev", saidas_gravadas.versao_atual(amb))
        assert (COMPLETO in atuais) is conta, impressao
        assert (rodar.a_continuar(amb, [COMPLETO])[1] == [COMPLETO]) is conta
