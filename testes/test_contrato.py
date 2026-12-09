"""Porta da fase 2: o contrato interno bate com a camada semântica.

Confere, sem dado nenhum:
- o contrato passa na validação (campos, tipos, listas e chaves que existem);
- nada faltando: todo campo de origem da semântica está no contrato, ou
  numa origem fora da base declarada (o programa, as séries públicas...);
- nada sobrando: toda coluna que não é chave é usada por alguma métrica
  ou indicador;
- as 8 categorias de produto (D16s) e os 4 tipos de lojista (D16t);
- nenhuma coluna com nome de atributo proibido ou de geografia (D17, D16q);
- os dois documentos são iguais ao que o comando gera;
- o documento que vai para a base não cita nome de tabela nem de coluna.
"""

import re

import pytest

from motor import contrato as modulo
from motor import semantica

# Palavras que não podem aparecer em nome de coluna: atributos proibidos e
# substitutos (D17) e geografia (D16q). Conferidas por pedaço do nome
# (separado por "_"), para "data_abertura" não bater em "data".
PROIBIDAS = {
    "nome", "cep", "bairro", "endereco_residencial", "idade", "nascimento",
    "sexo", "genero", "raca", "cor", "etnia", "religiao", "partido",
    "sindicato", "saude", "deficiencia", "civil", "conjuge", "filhos",
    "municipio", "cidade", "uf", "estado", "regiao", "latitude", "longitude",
}


@pytest.fixture(scope="module")
def contrato():
    return modulo.carregar()


@pytest.fixture(scope="module")
def sem():
    return semantica.carregar()


def test_contrato_valido(contrato):
    assert contrato.tabelas, "contrato.yml sem tabelas"


def test_nada_faltando(contrato, sem):
    colunas = contrato.colunas()
    prefixos = {o.prefixo for o in contrato.fora_da_base}
    faltando = sorted(
        campo
        for campo in modulo.usos(sem)
        if campo not in colunas and campo.split(".")[0] not in prefixos
    )
    assert not faltando, f"campos da semântica que não estão no contrato: {faltando}"


def test_nada_sobrando(contrato, sem):
    usados = set(modulo.usos(sem))
    sobrando = sorted(nome for nome, c in contrato.colunas().items() if not c.chave and nome not in usados)
    assert not sobrando, f"colunas que nenhuma métrica ou indicador usa: {sobrando}"


def test_origens_fora_da_base_nao_sao_tabelas(contrato):
    tabelas = {t.nome for t in contrato.tabelas}
    misturadas = sorted(tabelas & {o.prefixo for o in contrato.fora_da_base})
    assert not misturadas, f"prefixos que são ao mesmo tempo tabela e origem fora da base: {misturadas}"


def test_listas_da_politica(contrato):
    assert len(contrato.listas["categoria_de_produto"]) == 8, "D16s: oito categorias"
    assert len(contrato.listas["tipo_de_lojista"]) == 4, "D16t: quatro tipos"
    for nome, valores in contrato.listas.items():
        codigos = [v.codigo for v in valores]
        assert len(codigos) == len(set(codigos)), f"lista {nome}: código repetido"


def test_nenhum_atributo_proibido(contrato):
    culpadas = []
    for nome in contrato.colunas():
        coluna = nome.split(".")[1]
        pedacos = set(coluna.split("_"))
        if pedacos & PROIBIDAS or coluna in PROIBIDAS:
            culpadas.append(nome)
    assert not culpadas, f"colunas com nome de atributo proibido ou de geografia (D17, D16q): {culpadas}"


def test_ligacoes_sao_codigos_calculados(contrato):
    """Telefone, conta, pessoa e endereço só entram como código calculado (D26)."""
    for nome, c in contrato.colunas().items():
        if nome.endswith("_ref"):
            assert c.codigo_calculado or c.liga_a, f"{nome}: referência que não é código calculado"


def test_documentos_em_dia():
    for caminho, texto in modulo.gerar_tudo().items():
        assert caminho.exists(), f"{caminho.name} não existe: rode uv run python -m motor.contrato"
        assert caminho.read_text(encoding="utf-8") == texto, (
            f"{caminho.name} está diferente do que o contrato gera: rode uv run python -m motor.contrato"
        )


def test_documento_da_base_sem_formato(contrato):
    """O que vai para a base diz o conteúdo, nunca nomes de tabela ou coluna (D26)."""
    texto = modulo.gerar_o_que_precisa(contrato)
    citados = sorted(
        nome
        for nome in (*contrato.colunas(), *(t.nome for t in contrato.tabelas if "_" in t.nome))
        if re.search(r"(?<![\w.])" + re.escape(nome) + r"(?![\w])", texto)
    )
    assert not citados, f"o_que_a_base_precisa_ter.md cita nomes do formato interno: {citados}"
    assert "`" not in texto.split("\n", 3)[3], "o_que_a_base_precisa_ter.md não deve ter código entre crases"


def test_colunas_da_conversa_tem_pergunta(contrato):
    """Porta A (D26): cada coluna que a conversa preenche tem a pergunta fixa ao vendedor (D13)."""
    da_conversa = {n: c for n, c in contrato.colunas().items() if c.da_conversa}
    assert set(da_conversa) == {"pedidos.valor", "pedidos.prazo_dias", "pedido_produtos.categoria",
                                "pedido_produtos.valor", "dependencia.denominador"}
    for nome, c in da_conversa.items():
        assert c.pergunta_ao_vendedor.endswith("?"), f"{nome}: a pergunta precisa ser uma pergunta"
