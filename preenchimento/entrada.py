"""A porta A (D26): da conversa do vendedor aos campos da ficha, a cada pedido.

1. A camada de entrada lê a conversa e preenche só os campos que a base deixou
   vazios, cada um com o trecho de onde tirou o valor.
2. O Python confere o trecho e o tipo (conferir_entrada.py).
3. O revisor da conversa confere o sentido dos campos que o Python aceitou.
4. O que foi recusado ou não encontrado vira pergunta ao vendedor: o texto fixo
   do contrato, tudo de uma vez (uma rodada).
5. As respostas são somadas à conversa, e só os campos que faltam passam de novo
   pelos passos 1 a 3. O que ainda faltar volta como "falta dado"; a decisão
   "pedir dado" é da fase 7.

A ESPERA PELO VENDEDOR ESTÁ DESLIGADA POR ENQUANTO (D3 revista). Com
`limites.espera_pelo_vendedor_s: 0` na configuração do ambiente, ninguém
responde: as perguntas são gravadas na trilha, com o motivo, e os campos voltam
na hora como "falta dado", o mesmo resultado de um vendedor que não respondeu
no prazo. Motivo: ninguém vai responder como vendedor a cada pedido, e respostas
digitadas à mão mudariam de uma rodada para outra (a estabilidade mede isso).
Para religar: pôr 14400 (4 horas) na configuração; a pausa de verdade, em
FALTA_DADO (C17), é da fase 7. Para responder você mesmo num pedido, à mão:
`--responder`.

Cada campo aceito sai com a fonte "declarado pelo vendedor", o trecho e os
modelos (o que a semântica chama de entrada.declarados). Sem IA, nada é lido:
SemIA sobe, e o pedido espera em AGUARDANDO_IA (D25).

O pedido, a conversa, a dependência e os produtos vêm da cópia local do ouro
(`lakehouse/<ambiente>/ouro.sqlite`, feita pelo `preparar.py`), e não do
de-para aplicado de novo na memória. A cópia precisa ser da versão atual da
base e do de-para aprovado: se não for, nada é lido (nunca decidir com dado
sabidamente velho). A conferência a cada pedido, que atualiza só as linhas
que mudaram, é da fase 5, parte 3 (C25).

Para experimentar à mão, com o de-para da base aprovado e a cópia do ouro feita:
    uv run python -m preenchimento.entrada dev <pedido_id> --claude-code
"""

import argparse
import sys
from dataclasses import dataclass, field
from typing import Callable

from agentes import entrada as agente_entrada
from agentes import revisor_entrada
from ia.porta import Contexto, Porta, SemIA
from carga.ouro_local import CopiaDeOutraVersao, conferir_versao  # noqa: F401 (usados aqui e nos testes)
from motor import contrato as modulo_contrato
from motor.contrato import Contrato
from preenchimento import conferir_entrada as conferir
from preenchimento.conferir_entrada import CampoConferido

FONTE = "declarado pelo vendedor"
PRODUTOS = "pedido_produtos"
ESPERA_DESLIGADA = ("espera pelo vendedor desligada (limites.espera_pelo_vendedor_s = 0): "
                    "as perguntas não foram respondidas, e os campos voltam como falta dado")


@dataclass
class Declarado:
    id: str
    tabela: str
    valores: dict
    trecho: str
    modelo_da_entrada: str
    modelo_do_revisor: str
    rodada: int
    fonte: str = FONTE


@dataclass
class LeituraFinal:
    declarados: list[Declarado]
    faltando: list[str]  # campos ("pedidos.valor") e, se for o caso, "pedido_produtos"
    perguntas: list[str]
    conversa: str  # com as perguntas e respostas somadas
    trilha: list[dict] = field(default_factory=list)


def perguntas_para(faltando: list[str], contrato: Contrato) -> list[str]:
    colunas = contrato.colunas()
    perguntas = []
    for campo in faltando:
        if campo == PRODUTOS:
            perguntas += [colunas[f"{PRODUTOS}.categoria"].pergunta_ao_vendedor,
                          colunas[f"{PRODUTOS}.valor"].pergunta_ao_vendedor]
        else:
            perguntas.append(colunas[campo].pergunta_ao_vendedor)
    return list(dict.fromkeys(perguntas))


def _uma_rodada(porta: Porta, contrato: Contrato, conversa: str, campos: list[str], quer_produtos: bool,
                conta: str, chave: str, rodada: int, trilha: list[dict], quer_afirmacoes: bool = False
                ) -> tuple[list[Declarado], list[str]]:
    contexto = Contexto(conta=conta, chave=chave, estado="ENTRADA")
    resposta = agente_entrada.pedir(porta, contrato, conversa, campos, quer_produtos, contexto, quer_afirmacoes)
    conferidos = conferir.conferir(resposta.objeto, conversa, campos, quer_produtos, contrato)
    if quer_afirmacoes:
        conferidos += conferir.conferir_afirmacoes(resposta.objeto, conversa)
    aceitos_pelo_python = [c for c in conferidos if c.aceito]
    vereditos = {}
    modelo_do_revisor = ""
    if aceitos_pelo_python:
        contexto_revisor = Contexto(conta=conta, chave=chave, estado="ENTRADA", modelo_do_autor=resposta.modelo)
        para_revisar = [{"id": c.id, "significado": c.significado, "valor": c.valores, "trecho": c.trecho}
                        for c in aceitos_pelo_python]
        revisao = revisor_entrada.pedir(porta, conversa, para_revisar, contexto_revisor)
        modelo_do_revisor = revisao.modelo
        vereditos = {v.id: v for v in revisao.objeto.vereditos}
    declarados, recusados = [], []
    for c in conferidos:
        if c.aceito:
            v = vereditos.get(c.id)
            if v is None or not v.confere:
                c.aceito = False
                c.motivo = f"o revisor não confirmou: {v.motivo}" if v else "o revisor não deu veredito"
        if c.aceito:
            declarados.append(Declarado(c.id, c.tabela, c.valores, c.trecho, resposta.modelo,
                                        modelo_do_revisor, rodada))
        else:
            recusados.append(c)
    trilha.append({"rodada": rodada, "modelo_da_entrada": resposta.modelo, "modelo_do_revisor": modelo_do_revisor,
                   "campos": [{"id": c.id, "aceito": c.aceito, "motivo": c.motivo, "trecho": c.trecho,
                               "valores": c.valores} for c in conferidos]})
    faltando = [c for c in campos if not any(d.id == c for d in declarados)]
    if quer_produtos:
        tem_produto = any(d.tabela == PRODUTOS for d in declarados)
        produto_recusado = any(c.tabela == PRODUTOS for c in recusados)
        if produto_recusado:  # um produto recusado: pergunta de novo todos, para a lista não ficar pela metade
            declarados = [d for d in declarados if d.tabela != PRODUTOS]
        if produto_recusado or not tem_produto:
            faltando.append(PRODUTOS)
    return declarados, faltando


def quem_responde(porta: Porta, a_mao: bool = False) -> Callable[[list[str]], list[str]] | None:
    """Quem responde às perguntas ao vendedor; None quando ninguém responde.

    Com a espera desligada (0, hoje), ninguém, a menos que se peça à mão.
    Com a espera ligada, na demonstração a resposta é digitada no terminal (D3).
    """
    if a_mao or porta.config.ambiente.limites.espera_pelo_vendedor_s > 0:
        return responder_no_terminal
    return None


def primeira_leitura(porta: Porta, conversa: str, campos: list[str], quer_produtos: bool, chave: str,
                     contrato: Contrato | None = None, conta: str = "analise",
                     quer_afirmacoes: bool = False) -> LeituraFinal:
    """A primeira rodada (estado ENTRADA). O que falta sai em `faltando`, com as perguntas fixas do contrato.

    As afirmações das contradições (D16r) só são lidas aqui, na conversa do vendedor.
    """
    contrato = contrato or modulo_contrato.carregar()
    permitidos = set(conferir.campos_da_conversa(contrato))
    estranhos = [c for c in campos if c not in permitidos]
    if estranhos:
        raise ValueError(f"campos que a conversa não preenche: {estranhos}")
    trilha: list[dict] = []
    declarados, faltando = _uma_rodada(porta, contrato, conversa, campos, quer_produtos, conta, chave, 1, trilha,
                                       quer_afirmacoes)
    return LeituraFinal(declarados, faltando, perguntas_para(faltando, contrato), conversa, trilha)


def com_respostas(porta: Porta, leitura: LeituraFinal, respostas: list[str], chave: str,
                  contrato: Contrato | None = None, conta: str = "analise") -> LeituraFinal:
    """A segunda rodada (PERGUNTA → ENTRADA): as respostas somadas à conversa; só o que faltava é lido de novo."""
    contrato = contrato or modulo_contrato.carregar()
    conversa = leitura.conversa
    for pergunta, resposta in zip(leitura.perguntas, respostas):
        conversa += f"\n[pergunta ao vendedor] {pergunta}\n[resposta do vendedor] {resposta}"
    trilha = list(leitura.trilha)
    campos_de_novo = [c for c in leitura.faltando if c != PRODUTOS]
    novos, faltando = _uma_rodada(porta, contrato, conversa, campos_de_novo, PRODUTOS in leitura.faltando,
                                  conta, chave, 2, trilha)
    perguntas = perguntas_para(faltando, contrato)
    return LeituraFinal(leitura.declarados + novos, faltando, perguntas if faltando else [], conversa, trilha)


def sem_resposta(leitura: LeituraFinal, motivo: str = ESPERA_DESLIGADA) -> LeituraFinal:
    """Ninguém respondeu: as perguntas ficam na trilha, e o que falta volta como "falta dado"."""
    if leitura.faltando:
        leitura.trilha.append({"perguntas_ao_vendedor": leitura.perguntas, "respondidas": False, "motivo": motivo})
    return leitura


def ler_conversa(porta: Porta, conversa: str, campos: list[str], quer_produtos: bool, chave: str,
                 contrato: Contrato | None = None, responder: Callable[[list[str]], list[str]] | None = None,
                 conta: str = "analise", sem_resposta_motivo: str = ESPERA_DESLIGADA,
                 quer_afirmacoes: bool = False) -> LeituraFinal:
    """Lê a conversa; se faltar algo e houver quem responda, faz uma rodada de perguntas.

    Sem quem responda (responder=None), as perguntas vão para a trilha com o
    motivo `sem_resposta_motivo`, e o que falta volta como "falta dado".
    """
    contrato = contrato or modulo_contrato.carregar()
    leitura = primeira_leitura(porta, conversa, campos, quer_produtos, chave, contrato, conta, quer_afirmacoes)
    if leitura.faltando and responder is not None:
        return com_respostas(porta, leitura, responder(leitura.perguntas), chave, contrato, conta)
    leitura = sem_resposta(leitura, sem_resposta_motivo)
    if not leitura.faltando:
        leitura.perguntas = []
    return leitura


@dataclass
class PedidoDoOuro:
    pedido: dict
    conversa: str
    dependencia: list[dict]
    tem_produtos: bool


def _da_ordem_da_base(linha: dict) -> tuple:
    return (linha.get("_arquivo") or "", linha.get("_parte") or 0, linha.get("_linha") or 0)


def ler_do_ouro(ambiente: str, pedido_id: str, arquivo=None) -> PedidoDoOuro | None:
    """O pedido e o que a porta A precisa dele, da cópia local. None se o pedido não está no ouro."""
    from carga import ouro_local

    pedidos = ouro_local.linhas(ambiente, "pedidos", arquivo, pedido_id=pedido_id)
    if not pedidos:
        return None
    conversas = sorted(ouro_local.linhas(ambiente, "conversas", arquivo, pedido_id=pedido_id), key=_da_ordem_da_base)
    conversa = next((c["texto"] for c in conversas if c.get("texto")), "")
    dependencia = ouro_local.linhas(ambiente, "dependencia", arquivo, pedido_id=pedido_id)
    produtos = ouro_local.linhas(ambiente, PRODUTOS, arquivo, pedido_id=pedido_id)
    return PedidoDoOuro(pedidos[0], conversa, dependencia, bool(produtos))


def campos_a_ler(lido: PedidoDoOuro) -> tuple[list[str], bool]:
    """Os campos que a base deixou vazios e a conversa pode preencher; e se faltam os produtos."""
    campos = [c for c in ("pedidos.valor", "pedidos.prazo_dias") if lido.pedido.get(c.split(".")[1]) is None]
    if not lido.dependencia or all(d.get("denominador") is None for d in lido.dependencia):
        campos.append("dependencia.denominador")
    return campos, not lido.tem_produtos


def responder_no_terminal(perguntas: list[str]) -> list[str]:
    print("\nFaltam dados. Responda como se fosse o vendedor (uma linha por pergunta):")
    return [input(f"  {p}\n  > ") for p in perguntas]


def main() -> int:
    from carga import ouro_local
    from carga.prata import impressao_do_de_para
    from preenchimento.perfil import ErroDeLeitura, impressao_do_conjunto, ler_conjunto
    from preenchimento.preparacao import ErroDePreparacao, carregar_aprovado, pasta_da_base

    parser = argparse.ArgumentParser(description="Lê a conversa de um pedido da base (porta A, D26).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("pedido_id")
    parser.add_argument("--claude-code", action="store_true", help="em dev e staging: pelo Claude Code (C27)")
    parser.add_argument("--sem-opus", action="store_true", help="não chama o Opus, nem como reserva")
    parser.add_argument("--responder", action="store_true",
                        help="você responde no terminal como vendedor, mesmo com a espera desligada")
    args = parser.parse_args()
    porta = Porta(args.ambiente, claude_code=args.claude_code,
                  sem_modelos=frozenset({"claude-opus-5-5"}) if args.sem_opus else frozenset())
    contrato = modulo_contrato.carregar()
    try:
        arquivos, _ = ler_conjunto(pasta_da_base(porta))
        impressao = impressao_do_conjunto(arquivos)
        gravado = carregar_aprovado(args.ambiente, impressao)
        if gravado is None:
            print("Não há de-para aprovado para esta versão da base: rode antes uv run python -m preenchimento "
                  f"{args.ambiente}")
            return 2
        conferir_versao(ouro_local.ler_controle(args.ambiente), impressao, impressao_do_de_para(gravado))
        lido = ler_do_ouro(args.ambiente, args.pedido_id)
    except (ErroDePreparacao, ErroDeLeitura) as erro:
        print(f"Não deu para começar: {erro}")
        return 2
    except CopiaDeOutraVersao as erro:
        print(f"A cópia local do ouro não serve: {erro}. Rode antes: uv run preparar.py {args.ambiente}")
        return 2
    if lido is None:
        print(f"Pedido {args.pedido_id} não está no ouro (não existe na base ou ficou na quarentena).")
        return 2
    if not lido.conversa:
        print("O pedido não tem conversa: na porta B pura, a entrada só passa adiante.")
        return 0
    campos, quer_produtos = campos_a_ler(lido)
    try:
        leitura = ler_conversa(porta, lido.conversa, campos, quer_produtos, chave=f"entrada-{args.pedido_id}",
                               contrato=contrato, responder=quem_responde(porta, args.responder))
    except SemIA as erro:
        print(f"Sem IA: o pedido espera (D25). {erro}")
        return 1
    print("\nDeclarado pelo vendedor:")
    for d in leitura.declarados:
        print(f"  {d.id}: {d.valores}  (trecho: \"{d.trecho}\")")
    print("Falta dado: " + (", ".join(leitura.faltando) if leitura.faltando else "nada"))
    sem_resposta = next((t for t in leitura.trilha if t.get("respondidas") is False), None)
    if sem_resposta:
        print(f"Perguntas que iriam ao vendedor, sem espera ({sem_resposta['motivo']}):")
        for pergunta in sem_resposta["perguntas_ao_vendedor"]:
            print(f"  - {pergunta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
