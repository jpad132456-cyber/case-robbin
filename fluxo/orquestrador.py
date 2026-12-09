"""O orquestrador: uma análise, do pedido à decisão gravada (plano, 5.7 e 5.9; fase 7).

Cada estado de `fluxo/estados.py` tem aqui um passo: uma função que faz o
trabalho daquele estado e diz qual é o próximo. O laço (`Analise.rodar`) chama
o passo do estado atual, confere a passagem e grava o progresso em
`<execução>.parcial.json` a cada estado. Ele para em três casos:
- GRAVADO: a decisão final e a trilha em `<execução>.json` (o parcial sai);
- AGUARDANDO_IA: nenhum provedor respondeu (D25) ou o orçamento da rodada
  acabou; o vendedor recebe "em análise", e a análise retoma do passo em que
  parou (`analisar.py --retomar <execução>`);
- FALTA_DADO pausada: as perguntas ao vendedor esperam resposta (só com a espera
  religada e sem ninguém para responder agora).

Retomar não é cache (C2): é a mesma análise, com o mesmo identificador, que
continua; o que ela já fez (as respostas dos agentes) fica, e a ficha e as
métricas são refeitas da mesma base. Se a base mudou, começa uma execução nova.

Dentro da análise tudo é síncrono, menos Fraude, Risco e Comercial, que rodam
juntos depois da Triagem (threads da biblioteca padrão, C5, C7).
"""

import json
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Callable

from agentes import comercial, comprovante as agente_comprovante, comum, decisor, fraude, glossario, juiz
from agentes import limpeza as agente_limpeza
from agentes import risco, triagem
from agentes.esquemas import Decisao
from fluxo import bandeiras as modulo_bandeiras
from fluxo import comprovante as modulo_comprovante
from fluxo import estados as E
from fluxo import limpeza as modulo_limpeza
from fluxo import parecer as modulo_parecer
from fluxo import travas
from fluxo.trilha import Trilha, impressao_de, versoes
from ia.porta import Contexto, OrcamentoEstourado, Porta, SemIA, impressao
from motor import contrato as modulo_contrato
from motor import ficha as modulo_ficha
from motor import limite, metricas, regras
from motor.limite import ANALISTA_, PEDIR, RECUSAR
from preenchimento import entrada as porta_a

RAIZ = Path(__file__).resolve().parent.parent
JUNTOS = {"fraude": fraude, "risco": risco, "comercial": comercial}
ATRASO_GRAVE = "atraso_grave_com_a_distribuidora"
SO_PYTHON = ("dado que manda para o analista", "valor ou prazo do pedido faltando", "valor permitido não calculado")
DA_BORDA = ("nota e valor", "valor permitido zero ou negativo")
PEDIDOS_DE_AUTORIZACAO = ["recebíveis de cartão", "SCR", "Open Finance", "notas fiscais de entrada"]
PERGUNTA_DE_AUTORIZACAO = ("O cliente autoriza a consulta de recebíveis de cartão, dívidas no sistema financeiro (SCR), "
                           "Open Finance e notas fiscais de entrada? (sim ou não)")
LIMITE_DE_PASSOS = 80


class RespostaRecusada(Exception):
    """A resposta de um agente falhou na conferência do Python duas vezes seguidas: a análise vai ao analista."""

    motivo = "resposta recusada duas vezes"


class NumeroForaDaTrilha(RespostaRecusada):
    """Um agente citou número fora da trilha duas vezes seguidas."""

    motivo = "número fora da trilha, duas vezes"


class JustificativaVazia(RespostaRecusada):
    """Um agente deixou a justificativa vazia duas vezes seguidas (sem ela, o parecer não explica nada)."""

    motivo = "justificativa vazia, duas vezes"


class BandeiraSemResposta(RespostaRecusada):
    """O Decisor deixou uma bandeira sem resposta duas vezes seguidas (fluxo/bandeiras.py)."""

    motivo = "bandeira sem resposta, duas vezes"


class BaseMudou(Exception):
    """A base mudou desde o começo da execução: a retomada começa uma execução nova."""


@dataclass
class Ambiente:
    """O que as análises de uma rodada dividem: a porta, a base (só leitura), a política e a semântica."""

    nome: str
    porta: Porta
    base: modulo_ficha.Base
    politica: object
    semantica: dict
    origem: str = "api"  # api, simulado ou claude_code: onde a saída é gravada
    responder: Callable[[list[str]], list[str]] | None = None  # quem responde como vendedor
    janela_do_lote: date | None = None  # D22: só em produção; na demonstração, None (C25)

    @property
    def pausa_sem_resposta(self) -> bool:
        """Com a espera religada e ninguém para responder agora, a análise para em FALTA_DADO."""
        return self.responder is None and self.porta.config.ambiente.limites.espera_pelo_vendedor_s > 0

    def pasta(self) -> Path:
        return RAIZ / "saidas" if self.origem == "api" else RAIZ / "saidas" / self.origem


def carimbo() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")


def _json(objeto) -> dict:
    """O objeto como fica no arquivo (Decimal e data viram texto)."""
    return json.loads(json.dumps(objeto, ensure_ascii=False, default=str))


class Analise:
    def __init__(self, amb: Ambiente, pedido_id: str, execucao: str | None = None, estado: str = E.RECEBIDO,
                 dados: dict | None = None, passos: list[dict] | None = None):
        self.amb = amb
        self.pedido_id = pedido_id
        self.estado = estado
        self.dados = dados or {"passagem": "base", "pareceres": {}}
        self.trilha = Trilha(passos)
        lojista = self.dados.get("lojista_id") or self._lojista_do_pedido()
        self.dados["lojista_id"] = lojista
        self.execucao = execucao or f"{lojista}_{pedido_id}_{carimbo()}"
        self._ficha = None
        self._r = None
        self._trava = threading.Lock()

    # --- apoio ----------------------------------------------------------------------
    def _lojista_do_pedido(self) -> str:
        achados = [p for p in self.amb.base.tabelas.get("pedidos", []) if p["pedido_id"] == self.pedido_id]
        if not achados:
            raise KeyError(f"o pedido {self.pedido_id} não está na cópia do ouro")
        return achados[0]["lojista_id"]

    def contexto(self, estado: str, modelo_do_autor: str | None = None) -> Contexto:
        return Contexto(conta="analise", chave=self.execucao, estado=estado, modelo_do_autor=modelo_do_autor)

    def gasto(self) -> dict:
        saldo = self.amb.porta.orcamento.saldo("analise", self.execucao)["analise"]
        return {"custo_usd": saldo["custo_usd"], "chamadas": saldo["chamadas"]}

    def declarados(self) -> dict:
        """Os campos da porta A como a ficha os lê (os números voltam a ser Decimal)."""
        leitura = self.dados.get("leitura")
        if leitura is None:
            return {}
        d: dict = {"porta_a": True}
        produtos, afirmacoes = [], []
        for x in leitura["declarados"]:
            v = x["valores"]
            if x["tabela"] == "pedidos":
                coluna, valor = next(iter(v.items()))
                d[f"pedidos.{coluna}"] = int(valor) if coluna == "prazo_dias" else Decimal(str(valor))
            elif x["tabela"] == "dependencia":
                d["dependencia.denominador"] = Decimal(str(v["denominador"]))
            elif x["tabela"] == porta_a.PRODUTOS:
                produtos.append({"categoria": v["categoria"], "valor": Decimal(str(v["valor"]))})
            elif x["tabela"] == "afirmacoes":
                afirmacoes.append({"tipo": v["tipo"], "trecho": x["trecho"],
                                   "valor": None if v.get("valor") is None else Decimal(str(v["valor"]))})
        if produtos:
            d[porta_a.PRODUTOS] = produtos
        d["afirmacoes"] = afirmacoes
        return d

    def ficha(self):
        if self._ficha is None:
            self._ficha = modulo_ficha.montar(self.amb.base, self.pedido_id, self.declarados())
            modulo_comprovante.aplicar(self._ficha, self.dados.get("pagos_por_comprovante", []))
        return self._ficha

    def resultados(self) -> dict:
        if self._r is None:
            self._r = metricas.calcular(self.ficha(), self.amb.politica, self.amb.semantica,
                                        autorizacao=bool(self.dados.get("autorizacao_com_dados")))
        return self._r

    def para_analista(self, motivo: str) -> None:
        partida = self.dados.get("partida") or {}
        cat = self.dados.get("categoria_pct")
        self.dados["final"] = {"decisao": ANALISTA_, "por": motivo, "categoria_de_partida": cat, "categoria_pct": cat,
                               "travas": (self.dados.get("final") or {}).get("travas", []),
                               "partida": partida.get("decisao")}

    # --- o laço ---------------------------------------------------------------------
    def rodar(self) -> dict:
        inicio = time.perf_counter()
        for _ in range(LIMITE_DE_PASSOS):
            if self.estado == E.GRAVADO:
                break
            atual = self.estado
            try:
                proximo = PASSOS[atual](self)
            except (SemIA, OrcamentoEstourado) as erro:
                if isinstance(erro, OrcamentoEstourado) and erro.conta == "analise":
                    self.trilha.gravar(atual, respondeu=f"orçamento da análise estourado: {erro.motivo}")
                    self.para_analista("orçamento da análise estourado")
                    proximo = E.PARECER
                else:
                    self._esperar_ia(atual, str(erro))
                    return self._parar(inicio)
            except RespostaRecusada as erro:
                self.trilha.gravar(atual, respondeu=str(erro))
                self.para_analista(erro.motivo)
                proximo = E.PARECER
            except BaseMudou:
                raise
            except Exception as erro:  # isolamento: o erro fica na trilha desta análise (plano, 5.9)
                if atual in (E.PARECER, E.GRAVADO):
                    raise
                self.trilha.gravar("ERRO", recebeu=atual, respondeu=f"{type(erro).__name__}: {erro}",
                                   detalhe=traceback.format_exc(limit=6))
                self.para_analista(f"erro no passo {atual}")
                proximo = E.PARECER
            if proximo is None:  # FALTA_DADO pausada
                return self._parar(inicio)
            try:
                E.conferir(atual, proximo)
            except E.PassagemInvalida as erro:
                self.trilha.gravar("ERRO", recebeu=atual, respondeu=str(erro))
                self.para_analista("passagem fora da tabela")
                proximo = E.PARECER
            self.estado = proximo
            if proximo != E.GRAVADO:
                self.salvar_parcial()
        else:
            raise RuntimeError(f"{self.execucao}: mais de {LIMITE_DE_PASSOS} passos")
        self.dados["tempo_s"] = round(self.dados.get("tempo_s", 0) + time.perf_counter() - inicio, 4)
        return self.gravar_final()

    def _esperar_ia(self, atual: str, motivo: str) -> None:
        self.dados["retomar_em"] = atual
        E.conferir(atual, E.AGUARDANDO_IA)
        self.estado = E.AGUARDANDO_IA
        self.trilha.gravar(E.AGUARDANDO_IA, recebeu=atual, respondeu=motivo)
        self.dados["mensagem_ao_vendedor"] = modulo_parecer.mensagem_ao_vendedor({}, em_espera=True)

    def _parar(self, inicio: float) -> dict:
        self.dados["tempo_s"] = round(self.dados.get("tempo_s", 0) + time.perf_counter() - inicio, 4)
        if self.estado == E.FALTA_DADO:
            self.dados["mensagem_ao_vendedor"] = " ".join((self.dados.get("pendente") or {}).get("perguntas", []))
        self.salvar_parcial()
        return self.saida()

    # --- gravação ---------------------------------------------------------------------
    def caminho(self, final: bool) -> Path:
        pasta = self.amb.pasta() / self.dados["lojista_id"]
        return pasta / f"{self.execucao}{'' if final else '.parcial'}.json"

    def saida(self) -> dict:
        gasto = self.gasto()
        self.dados["custo_usd"] = round(self.dados.get("custo_anterior_usd", 0) + gasto["custo_usd"], 6)
        self.dados["chamadas"] = self.dados.get("chamadas_anteriores", 0) + gasto["chamadas"]
        final = self.dados.get("final") or {}
        return _json({
            "execucao": self.execucao, "pedido_id": self.pedido_id, "lojista_id": self.dados["lojista_id"],
            "ambiente": self.amb.nome, "origem": self.amb.origem,
            "aviso": None if self.amb.origem == "api" else "fora da API: nunca entra em resultado",
            "estado": self.estado, "decisao": final, "mensagem_ao_vendedor": self.dados.get("mensagem_ao_vendedor"),
            "parecer": self.dados.get("parecer"), "parecer_em_texto": self.dados.get("parecer_em_texto"),
            "revisao": self.dados.get("revisao"), "versoes": self.dados.get("versoes"),
            "impressao_da_ficha": self.dados.get("impressao_da_ficha"),
            "custo_usd": self.dados["custo_usd"], "chamadas": self.dados["chamadas"],
            "tempo_s": self.dados.get("tempo_s"), "dados": self.dados, "trilha": self.trilha.passos})

    def salvar_parcial(self) -> None:
        caminho = self.caminho(final=False)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(self.saida(), ensure_ascii=False, indent=1), encoding="utf-8")

    def gravar_final(self) -> dict:
        saida = self.saida()
        caminho = self.caminho(final=True)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        if caminho.exists():
            raise FileExistsError(f"{caminho} já existe: nada é sobrescrito")
        caminho.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
        self.caminho(final=False).unlink(missing_ok=True)
        self.amb.porta.gravar_orcamento(self.contexto(E.GRAVADO))
        return saida

    @classmethod
    def retomar(cls, amb: Ambiente, caminho: Path) -> "Analise":
        salvo = json.loads(Path(caminho).read_text(encoding="utf-8"))
        if salvo["estado"] not in E.DE_ESPERA:
            raise ValueError(f"a execução está em {salvo['estado']}: não há o que retomar")
        if salvo.get("origem", "api") != amb.origem:
            raise ValueError(f"a execução começou por {salvo.get('origem', 'api')} e a retomada seria por "
                             f"{amb.origem}: retome pela mesma origem")
        base_agora = amb.base.controle.get("impressao_da_base_no_bronze")
        if (salvo.get("versoes") or {}).get("base") != base_agora:
            raise BaseMudou(f"a base era {(salvo.get('versoes') or {}).get('base')} e agora é {base_agora}")
        dados = salvo["dados"]
        dados["custo_anterior_usd"] = salvo.get("custo_usd", 0)
        dados["chamadas_anteriores"] = salvo.get("chamadas", 0)
        analise = cls(amb, salvo["pedido_id"], salvo["execucao"], salvo["estado"], dados, salvo["trilha"])
        analise.trilha.gravar("RETOMADA", recebeu=salvo["estado"], respondeu=dados.get("retomar_em"))
        return analise

    # --- o que os agentes recebem ---------------------------------------------------------
    def pedido_resumo(self) -> dict:
        f = self.ficha()
        return {"valor": f.pedido.get("valor"), "prazo_dias": f.pedido.get("prazo_dias"), "fontes": f.fontes}

    def partida_resumo(self) -> dict:
        p = self.dados["partida"]
        return {"nota": self.dados.get("nota"), "categoria_pct": self.dados.get("categoria_pct"),
                **{k: p.get(k) for k in ("decisao", "por", "valor", "prazo_dias", "nivel_de_confianca",
                                         "numero_de_parcelas", "parcelas", "condicoes", "valor_permitido")}}

    def chamar_agente(self, nome: str, modulo, entrada: str, estado: str, modelo_do_autor: str | None = None,
                      bandeiras: list[dict] | None = None) -> dict:
        """Chama o agente e confere a justificativa: não vazia e só com números da trilha.

        Com `bandeiras` (só o Decisor), confere também que cada uma teve resposta.
        Se falhar, uma nova chamada com o erro; falhou de novo, a análise vai ao analista."""
        conhecidos = modulo_parecer.permitidos(entrada, glossario.glossario(nome))
        versao_prompt = impressao(comum.sistema(nome))
        texto = entrada
        for tentativa in (1, 2):
            inicio = time.perf_counter()
            resposta = modulo.pedir(self.amb.porta, texto, self.contexto(estado, modelo_do_autor))
            objeto = resposta.objeto.model_dump()
            justificativa = objeto.get("justificativa", "")
            motivos = " ".join(b.get("motivo") or "" for b in objeto.get("bandeiras") or [])
            fora = modulo_parecer.fora_da_trilha(f"{justificativa} {motivos}", conhecidos)
            vazia = not justificativa.strip()
            faltam = [] if bandeiras is None else modulo_bandeiras.sem_resposta(bandeiras, objeto.get("bandeiras"))
            extra = {} if bandeiras is None else {"bandeiras_sem_resposta": faltam}
            self.trilha.gravar(estado, recebeu=texto, respondeu=objeto, inicio=inicio, resposta=resposta,
                               agente=nome, tentativa=tentativa, versao_prompt=versao_prompt,
                               numeros_fora_da_trilha=fora, justificativa_vazia=vazia, **extra)
            if not fora and not vazia and not faltam:
                objeto["_modelo"] = resposta.modelo
                return objeto
            erros = []
            if vazia:
                erros.append("A justificativa anterior veio vazia: ela é obrigatória.")
            if fora:
                erros.append("A justificativa anterior (ou o motivo de uma bandeira) citou números que não estão "
                             f"nas seções recebidas: {', '.join(fora)}. Cite só números copiados das seções.")
            if faltam:
                erros.append(f"Faltou responder às bandeiras: {', '.join(faltam)}. Em \"bandeiras\", responda a cada "
                             "uma de <bandeiras>: \"pesa\", \"descartada\" ou \"mesmo fato\" (com o id da outra em "
                             "\"mesmo_fato_que\"), sempre com o motivo.")
            texto = entrada + "\n\n" + " ".join(erros) + " Responda de novo."
        if fora:
            raise NumeroForaDaTrilha(f"{nome}: números fora da trilha duas vezes: {', '.join(fora)}")
        if vazia:
            raise JustificativaVazia(f"{nome}: justificativa vazia duas vezes")
        raise BandeiraSemResposta(f"{nome}: bandeiras sem resposta duas vezes: {', '.join(faltam)}")


# --- Os passos ----------------------------------------------------------------------------

def recebido(a: Analise) -> str:
    inicio = time.perf_counter()
    controle = a.amb.base.controle
    a.dados["versoes"] = versoes(a.amb.politica.versao, controle.get("impressao_da_base_no_bronze"),
                                 controle.get("impressao_do_de_para"))
    a.trilha.gravar(E.RECEBIDO, recebeu={"pedido_id": a.pedido_id, "ambiente": a.amb.nome},
                    respondeu={"execucao": a.execucao, "versoes": a.dados["versoes"]}, inicio=inicio)
    return E.DADOS_CONFERIDOS


def dados_conferidos(a: Analise) -> str:
    controle = a.amb.base.controle
    if controle.get("impressao_da_base_no_bronze") != a.dados["versoes"]["base"]:
        raise BaseMudou("a cópia do ouro mudou durante a análise")
    a.trilha.gravar(E.DADOS_CONFERIDOS, respondeu={"base": controle.get("impressao_da_base_no_bronze"),
                                                   "de_para": controle.get("impressao_do_de_para"),
                                                   "conferencia": "cópia local da versão aprovada (C24)"})
    return E.FICHA_MONTADA


def ficha_montada(a: Analise) -> str:
    inicio = time.perf_counter()
    a._ficha, a._r = None, None
    f = a.ficha()
    resumo = {"data": f.dia, "pedido": {k: v for k, v in f.pedido.items() if not k.startswith("_")},
              "fontes": f.fontes, "porta_a": f.porta_a, "afirmacoes": f.afirmacoes,
              "pagos_por_comprovante": a.dados.get("pagos_por_comprovante", []),
              "linhas_por_tabela": {t: len(v) for t, v in sorted(f.tabelas.items())}}
    a.dados["impressao_da_ficha"] = impressao_de({t: v for t, v in sorted(f.tabelas.items())} | {"_": resumo})
    a.trilha.gravar(E.FICHA_MONTADA, recebeu={"passagem": a.dados["passagem"]}, respondeu=resumo, inicio=inicio,
                    impressao_da_ficha=a.dados["impressao_da_ficha"])
    return E.METRICAS


def metricas_(a: Analise) -> str:
    inicio = time.perf_counter()
    a._r = None
    r = a.resultados()
    partida = limite.decidir(r, a.ficha())
    a.dados.update(partida=_json(partida), nota=r["nota"].valor, categoria_pct=r["categoria_da_nota"].valor)
    a.trilha.gravar(E.METRICAS, recebeu={"passagem": a.dados["passagem"],
                                         "autorizacao": bool(a.dados.get("autorizacao_com_dados"))},
                    respondeu={"decisao_de_partida": partida, "metricas": {i: x.para_trilha() for i, x in r.items()}},
                    inicio=inicio)
    return E.REGRAS


def regras_(a: Analise) -> str:
    """O roteador, pela passagem em que a análise está (ver fluxo/estados.py)."""
    r, f, partida = a.resultados(), a.ficha(), a.dados["partida"]
    batidas = regras.batem(r)
    if "compromissos" not in a.dados:
        a.dados["compromissos"] = modulo_comprovante.compromissos(f, a.amb.janela_do_lote)
    comps = a.dados["compromissos"]
    ver_comprovante = bool(comps) and not a.dados.get("comprovante_visto")

    def ir(proximo: str, por: str) -> str:
        a.trilha.gravar(E.REGRAS, recebeu={"passagem": a.dados["passagem"], "regras_duras_batidas": batidas},
                        respondeu={"proximo": proximo, "por": por,
                                   "comprovante": "não se aplica: base fixa, sem janela (D22, C25)"
                                   if comps is None else comps})
        return proximo

    if a.dados["passagem"] == "base":
        decidem = [b for b in batidas if not (b == ATRASO_GRAVE and ver_comprovante)]
        if decidem:
            a.dados["final"] = _json({**partida, "categoria_de_partida": a.dados["categoria_pct"], "categoria_pct": 0,
                                      "travas": []})
            return ir(E.PARECER, "regra dura batida: decide sem IA (D23, D16g, D25)")
        return ir(E.ENTRADA, "nenhuma regra dura batida: a conversa é lida (porta A)")
    if partida["decisao"] == RECUSAR and partida["por"] == "regra dura":
        if batidas == [ATRASO_GRAVE] and ver_comprovante:
            return ir(E.COMPROVANTE, "atraso grave com compromisso na janela: pede o comprovante (D22)")
        a.dados["final"] = _json({**partida, "categoria_de_partida": a.dados["categoria_pct"], "categoria_pct": 0,
                                  "travas": []})
        return ir(E.PARECER, "regra dura batida")
    if partida["por"] in SO_PYTHON:
        a.dados["final"] = _json({**partida, "categoria_de_partida": a.dados["categoria_pct"],
                                  "categoria_pct": a.dados["categoria_pct"], "travas": []})
        return ir(E.PARECER, f"decisão do Python sem agentes: {partida['decisao']} ({partida['por']})")
    if ver_comprovante:
        return ir(E.COMPROVANTE, "compromisso em aberto na janela do lote (D22)")
    if r["caso_de_borda"].valor and partida["por"] in DA_BORDA and not a.dados.get("autorizacao"):
        a.dados["autorizacao"] = {"pedida": True, "motivos": r["caso_de_borda"].detalhe.get("motivos", []),
                                  "pedidos": PEDIDOS_DE_AUTORIZACAO}
        a.dados["pendente"] = {"tipo": "autorizacao", "perguntas": [PERGUNTA_DE_AUTORIZACAO]}
        return ir(E.FALTA_DADO, "caso de borda: pede a autorização (D16m)")
    return ir(E.LIMPEZA, "segue para os agentes")


def _conversa(f) -> str:
    linhas = sorted(f.t("conversas"), key=porta_a._da_ordem_da_base)
    return next((c["texto"] for c in linhas if c.get("texto")), "")


def entrada(a: Analise) -> str:
    inicio, antes = time.perf_counter(), a.gasto()
    leitura = a.dados.get("leitura")
    if leitura is not None and (a.dados.get("pendente") or {}).get("respostas") is not None:
        # PERGUNTA → ENTRADA: a segunda rodada, com as respostas somadas à conversa.
        objeto = porta_a.LeituraFinal(declarados=[porta_a.Declarado(**d) for d in leitura["declarados"]],
                                      faltando=leitura["faltando"], perguntas=leitura["perguntas"],
                                      conversa=leitura["conversa"], trilha=leitura["trilha"])
        novo = porta_a.com_respostas(a.amb.porta, objeto, a.dados["pendente"]["respostas"], a.execucao)
        if novo.faltando:
            novo = porta_a.sem_resposta(novo, "ainda falta depois da rodada de perguntas (uma rodada só)")
        a.dados["pendente"] = None
        return _fim_da_entrada(a, novo, inicio, antes, rodada=2)
    f = a.ficha()
    conversa = _conversa(f)
    if not conversa:
        a.dados.update(conversa="", passagem="porta_a")
        a.trilha.gravar(E.ENTRADA, respondeu="sem conversa: porta B pura, a entrada só passa adiante")
        return E.FICHA_MONTADA
    campos = [f"pedidos.{c}" for c in ("valor", "prazo_dias") if f.pedido.get(c) is None]
    if not any(d.get("denominador") is not None for d in f.t("dependencia")):
        campos.append("dependencia.denominador")
    quer_produtos = not f.t(porta_a.PRODUTOS)
    a.dados["conversa"] = conversa
    lida = porta_a.primeira_leitura(a.amb.porta, conversa, campos, quer_produtos, a.execucao, quer_afirmacoes=True)
    if lida.faltando:
        a.dados["leitura"] = _json(asdict(lida))
        a.dados["pendente"] = {"tipo": "porta_a", "perguntas": lida.perguntas}
        _gravar_entrada(a, lida, inicio, antes, campos, quer_produtos)
        return E.FALTA_DADO
    return _fim_da_entrada(a, lida, inicio, antes, rodada=1, campos=campos, quer_produtos=quer_produtos)


def _gravar_entrada(a, lida, inicio, antes, campos=None, quer_produtos=None):
    depois = a.gasto()
    a.trilha.gravar(E.ENTRADA, recebeu={"campos": campos, "produtos": quer_produtos, "afirmacoes": True},
                    respondeu={"declarados": [asdict(d) for d in lida.declarados], "faltando": lida.faltando,
                               "perguntas": lida.perguntas, "rodadas": lida.trilha},
                    inicio=inicio, custo_usd=round(depois["custo_usd"] - antes["custo_usd"], 6),
                    chamadas=depois["chamadas"] - antes["chamadas"])


def _fim_da_entrada(a, lida, inicio, antes, rodada, campos=None, quer_produtos=None) -> str:
    a.dados["leitura"] = _json(asdict(lida))
    a.dados["conversa"] = lida.conversa
    a.dados["passagem"] = "porta_a"
    _gravar_entrada(a, lida, inicio, antes, campos, quer_produtos)
    return E.FICHA_MONTADA


def falta_dado(a: Analise) -> str | None:
    pendente = a.dados["pendente"]
    if a.amb.responder is None:
        if a.amb.pausa_sem_resposta:
            a.trilha.gravar(E.FALTA_DADO, recebeu=pendente, respondeu="esperando o vendedor (C17)")
            return None
        motivo = porta_a.ESPERA_DESLIGADA
        a.trilha.gravar(E.FALTA_DADO, recebeu=pendente, respondeu={"respondidas": False, "motivo": motivo})
        tipo = pendente["tipo"]
        a.dados["pendente"] = None
        if tipo == "porta_a":
            leitura = a.dados["leitura"]
            leitura["trilha"].append({"perguntas_ao_vendedor": leitura["perguntas"], "respondidas": False,
                                      "motivo": motivo})
            a.dados["passagem"] = "porta_a"
            return E.FICHA_MONTADA
        if tipo == "autorizacao":
            a.dados["autorizacao"]["resposta"] = "sem resposta: espera pelo vendedor desligada (D3 revista)"
            return E.LIMPEZA
        a.dados.update(comprovante_visto=True, passagem="comprovante")
        a.dados["comprovante"] = {"resposta": "sem resposta: vale o dado (D22)", "compromissos": a.dados["compromissos"]}
        return E.METRICAS
    respostas = a.amb.responder(pendente["perguntas"])
    pendente["respostas"] = list(respostas)
    a.trilha.gravar(E.FALTA_DADO, recebeu=pendente["perguntas"], respondeu={"respostas": respostas})
    return E.PERGUNTA


def pergunta(a: Analise) -> str:
    pendente = a.dados["pendente"]
    a.trilha.gravar(E.PERGUNTA, recebeu=pendente["tipo"], respondeu=pendente["respostas"])
    if pendente["tipo"] == "porta_a":
        return E.ENTRADA
    if pendente["tipo"] == "comprovante":
        return E.COMPROVANTE
    sim = (pendente["respostas"] or [""])[0].strip().lower().startswith("s")
    tem_dados = any(a.ficha().t(t) for t in modulo_ficha.AUTORIZADOS)
    a.dados["autorizacao"]["resposta"] = ("autorizou; os dados autorizados da base contam como chegados" if sim and tem_dados
                                         else "autorizou, mas a base não tem dados autorizados deste pedido" if sim
                                         else "não autorizou")
    a.dados["autorizacao_com_dados"] = sim and tem_dados
    a.dados.update(pendente=None, passagem="autorizacao")
    return E.METRICAS


def comprovante(a: Analise) -> str:
    comps = a.dados["compromissos"]
    pendente = a.dados.get("pendente") or {}
    if pendente.get("tipo") != "comprovante" or pendente.get("respostas") is None:
        a.dados["pendente"] = {"tipo": "comprovante", "perguntas": [modulo_comprovante.pergunta(c) for c in comps]}
        a.trilha.gravar(E.COMPROVANTE, recebeu=comps, respondeu="pede o comprovante de cada compromisso (D22)")
        return E.FALTA_DADO
    vistos, pagos = a.dados.setdefault("comprovantes_lidos", {}), []
    for c, texto in zip(comps, pendente["respostas"]):
        chave = c["titulo_id"]
        if chave not in vistos:
            if not texto.strip() or texto.strip().lower() in ("não pago", "nao pago"):
                vistos[chave] = {"aceito": False, "motivo": "ainda não pago: vale o dado"}
            else:
                inicio = time.perf_counter()
                resp = agente_comprovante.pedir(a.amb.porta, agente_comprovante.montar_entrada(
                    modulo_comprovante.para_a_ia(c), texto), a.contexto(E.COMPROVANTE))
                ok, motivo = modulo_comprovante.conferir(resp.objeto, c, texto)
                vistos[chave] = {"aceito": ok, "motivo": motivo, "leitura": resp.objeto.model_dump()}
                a.trilha.gravar(E.COMPROVANTE, recebeu={"compromisso": c, "comprovante": texto},
                                respondeu=vistos[chave], inicio=inicio, resposta=resp)
        if vistos[chave]["aceito"]:
            pagos.append({**c, "data": vistos[chave]["leitura"]["data"]})
    a.dados.update(pagos_por_comprovante=pagos, comprovante_visto=True, passagem="comprovante", pendente=None)
    a.dados["comprovante"] = {"compromissos": comps, "lidos": vistos}
    return E.FICHA_MONTADA


def limpeza(a: Analise) -> str:
    conversa = a.dados.get("conversa") or ""
    if not conversa.strip():
        a.dados.update(conversa_limpa="", removidos=[])
        a.trilha.gravar(E.LIMPEZA, respondeu="sem texto livre: nada a limpar")
        return E.AGENTES
    inicio = time.perf_counter()
    resp = agente_limpeza.pedir(a.amb.porta, agente_limpeza.montar_entrada(conversa), a.contexto(E.LIMPEZA))
    limpo, removidos = modulo_limpeza.limpar(conversa, resp.objeto.trechos)
    a.dados.update(conversa_limpa=limpo, removidos=removidos)
    a.trilha.gravar(E.LIMPEZA, recebeu="a conversa original (dados.conversa)",
                    respondeu={"apontados": resp.objeto.model_dump()["trechos"], "removidos": removidos},
                    inicio=inicio, resposta=resp)
    return E.AGENTES


def agentes_(a: Analise) -> str:
    r, limpo = a.resultados(), a.dados["conversa_limpa"]
    pedido, partida, pareceres = a.pedido_resumo(), a.partida_resumo(), a.dados["pareceres"]
    if "triagem" not in pareceres:
        pareceres["triagem"] = a.chamar_agente("triagem", triagem,
                                               triagem.montar_entrada(pedido, partida, r, limpo), E.AGENTES)
    diag = {k: v for k, v in pareceres["triagem"].items() if not k.startswith("_")}
    faltam = {n: m for n, m in JUNTOS.items() if n not in pareceres}
    erros = []
    with ThreadPoolExecutor(max_workers=max(1, len(faltam))) as threads:
        futuros = {n: threads.submit(a.chamar_agente, n, m, m.montar_entrada(pedido, partida, r, diag, limpo),
                                     E.AGENTES) for n, m in faltam.items()}
        for nome, futuro in futuros.items():
            try:
                pareceres[nome] = futuro.result()
            except Exception as erro:  # o que respondeu fica; o erro sobe depois dos três
                erros.append(erro)
    if erros:
        raise erros[0]
    return E.DECISOR


def _com_parcelas(na_categoria: dict, a: Analise) -> dict:
    """A categoria com as parcelas que o pedido teria nela (D29): o Decisor vê o efeito do degrau, e
    os valores e os vencimentos entram nos números permitidos da conferência (C32)."""
    pedido = a.ficha().pedido
    if pedido.get("valor") is None or pedido.get("prazo_dias") is None or not na_categoria["nivel_de_confianca"]:
        return na_categoria
    valor = min(Decimal(pedido["valor"]), Decimal(na_categoria["valor_permitido"]))
    if valor <= 0:
        return na_categoria
    oferta = limite.oferta(valor, na_categoria, int(pedido["prazo_dias"]), a.amb.politica)
    return {**na_categoria, "parcelas_do_pedido": oferta["parcelas"]}


def decisor_(a: Analise) -> str:
    r = a.resultados()
    cat = a.dados["categoria_pct"]
    fracoes = sorted({limite.vizinha(cat, d, a.amb.politica) for d in ("subir", "manter", "descer")}, reverse=True)
    por_categoria = [_com_parcelas(p, a) for fr in fracoes
                     if (p := limite.permitido_na_fracao(r, fr, a.amb.politica))]
    pareceres = {n: {k: v for k, v in p.items() if not k.startswith("_")} for n, p in a.dados["pareceres"].items()}
    bandeiras = modulo_bandeiras.listar(r, a.amb.semantica)
    a.dados["bandeiras"] = _json(bandeiras)
    entrada_ = decisor.montar_entrada(a.pedido_resumo(), a.partida_resumo(), r, pareceres, por_categoria,
                                      a.dados["conversa_limpa"], a.dados["bandeiras"])
    # O provedor simulado responde lista vazia: lá, a resposta às bandeiras não é conferida (só o encanamento).
    conferir = a.amb.origem != "simulado"
    if not conferir:
        a.dados["bandeiras_nao_conferidas"] = "provedor simulado: não responde às bandeiras"
    a.dados["decisor"] = a.chamar_agente("decisor", decisor, entrada_, E.DECISOR,
                                         bandeiras=a.dados["bandeiras"] if conferir else None)
    return E.TRAVAS


def travas_(a: Analise) -> str:
    inicio = time.perf_counter()
    proposta = Decisao.model_validate({k: v for k, v in a.dados["decisor"].items() if not k.startswith("_")})
    final = travas.aplicar(proposta, a.resultados(), a.ficha(), a.amb.politica, a.amb.semantica)
    a.dados["final"] = _json(final)
    a.trilha.gravar(E.TRAVAS, recebeu=proposta.model_dump(), respondeu=final, inicio=inicio)
    return E.JUIZ


def _parecer(a: Analise) -> dict:
    r = a.resultados() if a.dados.get("partida") else {}
    contradicoes = r["contradicao_com_a_base"].detalhe.get("contradicoes", []) if r else []
    pareceres = {n: {k: v for k, v in p.items() if not k.startswith("_")} for n, p in a.dados["pareceres"].items()}
    decisor_ = {k: v for k, v in (a.dados.get("decisor") or {}).items() if not k.startswith("_")} or None
    fora = {p.get("agente"): p["numeros_fora_da_trilha"] for p in a.trilha.passos if p.get("numeros_fora_da_trilha")}
    return _json(modulo_parecer.montar(a.dados.get("final") or {}, a.dados.get("partida") or {}, a.dados.get("nota"),
                                       pareceres, decisor_, a.dados.get("removidos", []), contradicoes, fora,
                                       bandeiras=_bandeiras_respondidas(a)))


def _bandeiras_respondidas(a: Analise) -> list[dict]:
    """Cada bandeira com a resposta do Decisor (vazio sem Decisor)."""
    return modulo_bandeiras.resumo(a.dados.get("bandeiras") or [], (a.dados.get("decisor") or {}).get("bandeiras"))


def juiz_(a: Analise) -> str:
    inicio = time.perf_counter()
    r = a.resultados()
    ids = tuple(dict.fromkeys(i for lista in glossario.METRICAS.values() for i in lista))
    trilha = {"fatos": glossario.fatos(r, ids), "decisao_de_partida": a.dados["partida"],
              "proposta_do_decisor": a.dados["decisor"], "decisao_final": a.dados["final"]}
    entrada_ = juiz.montar_entrada(_parecer(a), _json(trilha), a.dados["conversa_limpa"],
                                   modulo_limpeza.sem_o_trecho(a.dados["removidos"]))
    resp = juiz.pedir(a.amb.porta, entrada_, a.contexto(E.JUIZ, modelo_do_autor=a.dados["decisor"].get("_modelo")))
    a.dados["juiz"] = resp.objeto.model_dump()
    a.trilha.gravar(E.JUIZ, recebeu=entrada_, respondeu=a.dados["juiz"], inicio=inicio, resposta=resp)
    return E.PARECER


def parecer_(a: Analise) -> str:
    final = a.dados.get("final") or {}
    perguntas = None
    if final.get("decisao") == PEDIR:
        perguntas = porta_a.perguntas_para(final.get("campos", []), modulo_contrato.carregar())
    parecer = _parecer(a)
    a.dados["parecer"] = parecer
    a.dados["parecer_em_texto"] = modulo_parecer.em_texto(parecer)
    a.dados["mensagem_ao_vendedor"] = modulo_parecer.mensagem_ao_vendedor(final, perguntas)
    if a.dados.get("decisor"):
        a.dados["revisao"] = modulo_parecer.marca_de_revisao(a.dados["partida"], final, a.dados.get("juiz"),
                                                             _bandeiras_respondidas(a))
    else:
        a.dados["revisao"] = {"marcada": False, "motivos": [], "o_que_mudou": [], "pontos_do_juiz": [],
                              "nota": "decisão do Python, sem agentes"}
    a.trilha.gravar(E.PARECER, respondeu={"mensagem_ao_vendedor": a.dados["mensagem_ao_vendedor"],
                                          "revisao": a.dados["revisao"]})
    return E.GRAVADO


def aguardando_ia(a: Analise) -> str:
    return a.dados["retomar_em"]


PASSOS = {E.RECEBIDO: recebido, E.DADOS_CONFERIDOS: dados_conferidos, E.FICHA_MONTADA: ficha_montada,
          E.METRICAS: metricas_, E.REGRAS: regras_, E.ENTRADA: entrada, E.FALTA_DADO: falta_dado,
          E.PERGUNTA: pergunta, E.COMPROVANTE: comprovante, E.LIMPEZA: limpeza, E.AGENTES: agentes_,
          E.DECISOR: decisor_, E.TRAVAS: travas_, E.JUIZ: juiz_, E.PARECER: parecer_,
          E.AGUARDANDO_IA: aguardando_ia}


def analisar(amb: Ambiente, pedido_id: str) -> dict:
    """Uma análise nova, do RECEBIDO ao GRAVADO (ou à espera)."""
    return Analise(amb, pedido_id).rodar()


def abrir_ambiente(nome: str, simulada: bool = False, claude_code: bool = False,
                   responder: Callable[[list[str]], list[str]] | None = None, janela_do_lote: date | None = None,
                   porta: Porta | None = None, base: modulo_ficha.Base | None = None) -> Ambiente:
    """A porta, a cópia do ouro (lida uma vez), a política e a semântica de uma rodada."""
    from motor import politica as modulo_politica
    from motor import semantica as modulo_semantica

    origem = "simulado" if simulada else "claude_code" if claude_code else "api"
    porta = porta or Porta(nome, simulada=simulada, claude_code=claude_code)
    base = base or modulo_ficha.Base.carregar(nome)
    metricas.ordem()  # registra as métricas antes das threads
    return Ambiente(nome, porta, base, modulo_politica.carregar(),
                    {m.id: m for m in modulo_semantica.carregar().metricas}, origem, responder, janela_do_lote)


def achar_parcial(execucao: str) -> Path:
    achados = sorted((RAIZ / "saidas").rglob(f"{execucao}.parcial.json"))
    if not achados:
        raise FileNotFoundError(f"nenhuma execução parada com o nome {execucao}")
    return achados[0]
