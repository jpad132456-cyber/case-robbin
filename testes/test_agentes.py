"""Os agentes da fase 7: esquemas, glossários e prompts (sem rede, sem IA).

Confere o que o Python garante antes de qualquer chamada:
- cada esquema passa no formato que todo provedor aceita (plano, 5.2);
- o primeiro valor de cada lista fechada é o neutro (o simulado responde ele);
- todo termo e toda métrica de cada agente existem em `semantica/`, e toda
  métrica chega a algum agente ou é só do Python;
- todo prompt de agente tem a frase da D17 e só cita ids que existem.
"""

import importlib
import re

import pytest

from agentes import comum, esquemas, glossario
from agentes.entrada import LeituraDaConversa
from ia import configuracao
from ia.adaptadores.estrutural import vazio
from ia.porta import esquema_comum
from motor.semantica import carregar

AGENTES = tuple(glossario.METRICAS)  # triagem, fraude, risco, comercial, decisor, limpeza, juiz, comprovante
PROMPTS = configuracao.RAIZ / "agentes" / "prompts"


@pytest.fixture(scope="module")
def semantica():
    sem = carregar()
    return {t.id for t in sem.termos}, {m.id for m in sem.metricas}


@pytest.mark.parametrize("esquema", [*esquemas.TODOS, LeituraDaConversa], ids=lambda e: e.__name__)
def test_cada_esquema_passa_no_formato_comum(esquema):
    esquema_comum(esquema)  # lança erro se usar o que algum provedor não aceita


def test_a_resposta_neutra_e_manter_e_seguir():
    """O simulado responde o primeiro valor de cada lista: precisa ser o que não muda a decisão do motor."""
    decisao = esquemas.Decisao.model_validate(vazio(esquema_comum(esquemas.Decisao)))
    assert (decisao.degrau, decisao.proposta, decisao.valor_proposto, decisao.condicoes_extras,
            decisao.bandeiras) == ("manter", "seguir", None, [], [])
    parecer = esquemas.ParecerDaTriagem.model_validate(vazio(esquema_comum(esquemas.ParecerDaTriagem)))
    assert (parecer.recomendacao, parecer.nivel_de_risco) == ("manter", "medio")
    julgamento = esquemas.Julgamento.model_validate(vazio(esquema_comum(esquemas.Julgamento)))
    assert julgamento.pontos == []
    assert not esquemas.LeituraDoComprovante.model_validate(
        vazio(esquema_comum(esquemas.LeituraDoComprovante))).aceito


def test_a_ia_nao_propoe_garantia():
    """A única condição que a IA pode acrescentar é a liberação em partes (D16f; garantias fora, D16c)."""
    condicao = esquema_comum(esquemas.Decisao)["properties"]["condicoes_extras"]["items"]
    assert condicao.get("const") == "liberação em partes" or condicao.get("enum") == ["liberação em partes"]


@pytest.mark.parametrize("agente", AGENTES)
def test_os_termos_e_as_metricas_de_cada_agente_existem(agente, semantica):
    termos, metricas = semantica
    assert set(glossario.TERMOS[agente]) - termos == set()
    assert set(glossario.METRICAS[agente]) - metricas == set()
    assert glossario.glossario(agente).startswith("Termos:")


def test_toda_metrica_chega_a_um_agente_ou_e_so_do_python(semantica):
    _, metricas = semantica
    usadas = {m for lista in glossario.METRICAS.values() for m in lista} | set(glossario.SO_DO_PYTHON)
    assert metricas - usadas == set()
    assert usadas - metricas == set()


def test_regra_dura_nunca_chega_a_ia():
    from motor import regras
    for agente, lista in glossario.METRICAS.items():
        assert not set(lista) & set(regras.REGRAS), agente


@pytest.mark.parametrize("agente", AGENTES)
def test_o_prompt_tem_a_frase_da_d17(agente):
    texto = (PROMPTS / f"{agente}.md").read_text(encoding="utf-8")
    assert comum.FRASE_D17.lower() in texto.lower()
    assert comum.FRASE_D17.lower() in comum.sistema(agente).lower()


@pytest.mark.parametrize("agente", AGENTES)
def test_o_prompt_so_cita_ids_da_semantica(agente, semantica):
    termos, metricas = semantica
    texto = (PROMPTS / f"{agente}.md").read_text(encoding="utf-8")
    citados = set(re.findall(r"`([a-z_]+)`", texto))
    assert citados - termos - metricas == set()


@pytest.mark.parametrize("agente", AGENTES)
def test_cada_agente_tem_tarefa_na_config_e_esquema_conhecido(agente):
    modulo = importlib.import_module(f"agentes.{agente}")
    for amb in configuracao.AMBIENTES:
        dados = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / f"{amb}.yml")
        assert modulo.TAREFA in dados["tarefas"], (agente, amb)
    assert modulo.ESQUEMA in esquemas.TODOS


def test_os_agentes_nunca_rodam_no_opus():
    """D2 revista: o Opus fica só no juiz (e no revisor da base)."""
    for amb in configuracao.AMBIENTES:
        dados = configuracao.ler_yaml(configuracao.PASTA_AMBIENTES / f"{amb}.yml")
        for agente in AGENTES:
            if agente == "juiz":
                continue
            nivel = dados["tarefas"][agente]
            assert all("opus" not in r["modelo"] for r in dados["rotas"][nivel]), (amb, agente)


def test_a_entrada_dos_agentes_so_leva_fatos_calculados():
    """Os fatos vão como o resultado da métrica na trilha (nada de linha bruta da base)."""
    from motor.metricas import Resultado
    r = {m: Resultado("calculada", 1, None, None, None, {}) for m in glossario.TRIAGEM}
    fatos = glossario.fatos(r, glossario.TRIAGEM)
    assert [f["id"] for f in fatos] == list(glossario.TRIAGEM)
    assert all(set(f) >= {"id", "nome", "valor"} for f in fatos)
