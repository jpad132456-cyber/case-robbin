"""Porta da fase 1: a camada semântica está completa e coerente.

Confere, sem calcular nada:
- cada arquivo passa na validação (campos obrigatórios, tipos, nada sobrando);
- nenhum identificador se repete;
- todo "não confundir com" aponta para algo que existe e traz a regra que separa;
- toda pergunta de negócio (1 a 28) é respondida por uma métrica ou indicador;
- os pares de confusão da decisão D14 estão todos lá;
- nenhum código do projeto usa yaml.load (decisão D5).
"""

import re
from pathlib import Path

import pytest

from motor.semantica import carregar

RAIZ = Path(__file__).resolve().parent.parent

# Pares de confusão decididos na D14 (plano, seção 3.2). Cada grupo tem
# termos que não podem ser confundidos entre si.
PARES_D14 = [
    ("urgencia_por_giro", "urgencia_por_aperto"),
    ("atraso", "atraso_grave", "inadimplencia"),
    ("pago_em_dia", "atraso"),
    ("reposicao_recorrente", "compra_sazonal", "compra_extraordinaria"),
    ("pre_aprovado", "concedido", "aprovado", "limite_disponivel"),
    ("saldo_devedor", "exposicao", "teto"),
    ("novo_na_distribuidora", "novo_na_robbin", "cnpj_novo"),
    ("tempo_de_relacionamento", "meses_ativos"),
    ("ticket_medio", "compra_media_mensal"),
    ("distribuidora", "industria"),
]
# Da D14 também, termos únicos cuja definição resolve a confusão sozinha.
UNICOS_D14 = ["dependencia", "rentabilidade"]


@pytest.fixture(scope="module")
def semantica():
    return carregar()


def _todos(semantica):
    return {x.id: x for x in (*semantica.termos, *semantica.metricas, *semantica.indicadores)}


def test_arquivos_validos(semantica):
    assert semantica.perguntas, "perguntas.yml vazio"


def test_ids_unicos_e_no_formato(semantica):
    ids = semantica.ids()
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    assert not repetidos, f"ids repetidos: {repetidos}"
    fora = [i for i in ids if not re.fullmatch(r"[a-z][a-z0-9_]*", i)]
    assert not fora, f"ids fora do formato (minúsculas, sem acento, com _): {fora}"


def test_perguntas_de_1_a_28(semantica):
    assert sorted(p.numero for p in semantica.perguntas) == list(range(1, 29))


def test_nao_confundir_aponta_para_algo_que_existe(semantica):
    todos = _todos(semantica)
    for item in todos.values():
        for outro in item.nao_confundir_com:
            assert outro in todos, f"{item.id}: '{outro}' não existe"
        if item.nao_confundir_com:
            assert item.regra_de_distincao, f"{item.id}: falta a regra de distinção"


def test_toda_pergunta_tem_resposta(semantica):
    respondidas = {n for m in (*semantica.metricas, *semantica.indicadores) for n in m.perguntas}
    sem_resposta = [p.numero for p in semantica.perguntas if p.numero not in respondidas]
    assert not sem_resposta, f"perguntas sem métrica ou indicador: {sem_resposta}"
    inexistentes = sorted(respondidas - {p.numero for p in semantica.perguntas})
    assert not inexistentes, f"métricas citam perguntas que não existem: {inexistentes}"


@pytest.mark.parametrize("grupo", PARES_D14, ids=lambda g: " x ".join(g))
def test_pares_da_d14(semantica, grupo):
    todos = _todos(semantica)
    for termo in grupo:
        assert termo in todos, f"falta o termo '{termo}' (D14)"
        outros = set(grupo) - {termo}
        faltam = outros - set(todos[termo].nao_confundir_com)
        assert not faltam, f"{termo}: não cita {sorted(faltam)} em nao_confundir_com"


@pytest.mark.parametrize("termo", UNICOS_D14)
def test_termos_unicos_da_d14(semantica, termo):
    todos = _todos(semantica)
    assert termo in todos, f"falta o termo '{termo}' (D14)"


def test_decisoes_citadas_existem(semantica):
    texto = (RAIZ / "docs" / "decisoes.md").read_text(encoding="utf-8")
    # Decididas (### D16a.) ou ainda pendentes (- **D18.**).
    existentes = set(re.findall(r"^### ([CD]\d+[a-z]?)\.", texto, flags=re.MULTILINE))
    existentes |= set(re.findall(r"^- \*\*([CD]\d+[a-z]?)\.\*\*", texto, flags=re.MULTILINE))
    citadas = {d for x in _todos(semantica).values() for d in x.decisoes}
    inexistentes = sorted(citadas - existentes)
    assert not inexistentes, f"decisões citadas que não estão em docs/decisoes.md: {inexistentes}"


def test_ninguem_usa_yaml_load():
    proibido = re.compile(r"yaml\.load\(|yaml\.load_all\(|yaml\.unsafe_load|yaml\.full_load")
    culpados = [
        str(p.relative_to(RAIZ))
        for p in RAIZ.rglob("*.py")
        if ".venv" not in p.parts and p.name != Path(__file__).name and proibido.search(p.read_text(encoding="utf-8"))
    ]
    assert not culpados, f"use yaml.safe_load (D5): {culpados}"
