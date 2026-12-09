"""A porta de IA: o único lugar por onde o projeto fala com uma IA (plano, 5.1).

Uso, de qualquer parte do núcleo:

    porta = Porta("dev")
    resposta = porta.gerar("triagem", sistema, entrada, EsquemaDaTriagem, contexto)
    resposta.objeto      # já validado pelo pydantic
    resposta.modelo      # quem respondeu

O núcleo não sabe qual provedor respondeu, nem importa SDK de provedor (um
teste confere). A porta pede ao roteador, que tenta a rota da tarefa em
ordem; se ninguém responde, sai `SemIA` (D25); sem saldo, `OrcamentoEstourado`.

Aqui também fica `esquema_comum`, que reduz um esquema pydantic ao que todos
os provedores aceitam (plano, 5.2).
"""

import copy
import hashlib
import threading

from pydantic import BaseModel

from ia import configuracao as modulo_configuracao
from ia.adaptadores import criar_adaptador
from ia.orcamento import Orcamento
from ia.telemetria import Telemetria
from ia.tipos import (  # reexportados: o núcleo importa tudo daqui
    Adaptador,
    Contexto,
    EsquemaIncompativel,
    OrcamentoEstourado,
    Resposta,
    SemIA,
)

__all__ = ["Porta", "Contexto", "Resposta", "SemIA", "OrcamentoEstourado", "esquema_comum", "impressao"]

# O que nem todo provedor aceita num esquema (plano, 5.2). Campo com valor
# padrão também fica de fora: todo campo é obrigatório, e o que pode faltar
# é "valor ou nulo".
PROIBIDAS = {
    "default": "valor padrão",
    "minLength": "tamanho mínimo", "maxLength": "tamanho máximo",
    "minimum": "mínimo", "maximum": "máximo",
    "exclusiveMinimum": "mínimo", "exclusiveMaximum": "máximo",
    "multipleOf": "múltiplo", "pattern": "expressão regular",
    "minItems": "tamanho mínimo de lista", "maxItems": "tamanho máximo de lista",
    "minProperties": "mínimo de campos", "maxProperties": "máximo de campos",
}


def impressao(texto: str) -> str:
    """Impressão digital SHA-256 (os 16 primeiros caracteres) de um texto."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def esquema_comum(modelo: type[BaseModel]) -> dict:
    """O JSON Schema do modelo pydantic, reduzido ao que todos aceitam.

    - junta as referências ($ref/$defs) num esquema só;
    - põe additionalProperties: false em todo objeto;
    - tira os títulos (não mudam nada e gastam tokens);
    - recusa (EsquemaIncompativel) valor padrão, limites de tamanho, mínimo,
      máximo, campo opcional e esquema recursivo.
    """
    bruto = modelo.model_json_schema()
    definicoes = bruto.pop("$defs", {})

    def resolver(no, caminho: str, pilha: tuple[str, ...]):
        if isinstance(no, list):
            return [resolver(item, f"{caminho}[{i}]", pilha) for i, item in enumerate(no)]
        if not isinstance(no, dict):
            return no
        if "$ref" in no:
            nome = no["$ref"].split("/")[-1]
            if nome in pilha:
                raise EsquemaIncompativel(f"{caminho}: esquema recursivo ({nome})")
            junto = {**copy.deepcopy(definicoes[nome]), **{k: v for k, v in no.items() if k != "$ref"}}
            return resolver(junto, caminho, pilha + (nome,))
        for chave, motivo in PROIBIDAS.items():
            if chave in no:
                raise EsquemaIncompativel(f"{caminho}: {motivo} ({chave}) não é aceito por todo provedor")
        saida = {}
        for chave, valor in no.items():
            if chave == "title":
                continue
            if chave == "properties":
                saida[chave] = {n: resolver(v, f"{caminho}.{n}", pilha) for n, v in valor.items()}
            else:
                saida[chave] = resolver(valor, caminho, pilha)
        if saida.get("type") == "object":
            campos = set(saida.get("properties", {}))
            obrigatorios = set(saida.get("required", []))
            if campos != obrigatorios:
                raise EsquemaIncompativel(
                    f"{caminho}: campos não obrigatórios {sorted(campos - obrigatorios)}; "
                    "use 'valor ou nulo' sem valor padrão")
            saida["additionalProperties"] = False
        return saida

    return resolver(bruto, modelo.__name__, ())


def _impressao_de_arquivos(*padroes: str) -> str:
    """Impressão digital de um conjunto de arquivos do projeto (versão da semântica, da política)."""
    raiz = modulo_configuracao.RAIZ
    partes = []
    for padrao in padroes:
        for caminho in sorted(raiz.glob(padrao)):
            partes.append(caminho.name + "\n" + caminho.read_text(encoding="utf-8"))
    return impressao("\n".join(partes)) if partes else "sem arquivo"


class Porta:
    """Uma porta por ambiente. Pode ser usada por várias threads ao mesmo tempo."""

    def __init__(self, ambiente: str, adaptadores: dict[str, Adaptador] | None = None,
                 configuracao: "modulo_configuracao.Configuracao | None" = None, simulada: bool = False,
                 claude_code: bool = False, sem_modelos: frozenset[str] = frozenset(),
                 liberados_nos_niveis: frozenset[str] = frozenset()):
        """Sem pedir, a porta usa os provedores reais (a API). Fora de prod, dá para pedir:
        - simulada=True (só em dev): todas as rotas no provedor simulado, que não chama IA
          (ver ia/adaptadores/estrutural.py);
        - claude_code=True (em dev e staging): os mesmos modelos, chamados pelo Claude Code com o
          login da assinatura, sem cobrar a API (ver ia/adaptadores/claude_code.py).
        As respostas saem marcadas como fora da API: o simulado nunca entra em
        resultado; o Claude Code entra no relatório só dito como tal (C27 revista).
        - sem_modelos: modelos que esta execução não chama, nem como reserva,
          fora dos níveis de liberados_nos_niveis."""
        if simulada and claude_code:
            raise ValueError("escolha simulada ou claude_code, não os dois")
        self.config = configuracao or modulo_configuracao.carregar(ambiente)
        if simulada:
            self.config = modulo_configuracao.fora_da_api(self.config, "estrutural")
        if claude_code:
            self.config = modulo_configuracao.fora_da_api(self.config, "claude_code")
        self.config = modulo_configuracao.sem_modelos(self.config, set(sem_modelos), set(liberados_nos_niveis))
        self.sem_modelos = frozenset(sem_modelos)
        self.simulada = simulada or claude_code
        limites = self.config.ambiente.limites
        self.orcamento = Orcamento(self.config.ambiente.orcamento)
        self.telemetria = Telemetria(self.config.caminho("telemetria"))
        self.semaforo = threading.BoundedSemaphore(limites.chamadas_simultaneas)
        self.versao_semantica = _impressao_de_arquivos("semantica/*.yml")
        self.versao_politica = _impressao_de_arquivos("docs/politica.md", "semantica/politica.yml")  # C29
        self._adaptadores = dict(adaptadores or {})
        self._trava = threading.Lock()

    def adaptador(self, provedor: str) -> Adaptador:
        """O adaptador do provedor, criado uma vez só (o SDK é importado aqui, sob demanda)."""
        with self._trava:
            if provedor not in self._adaptadores:
                nome = self.config.catalogo.provedores[provedor].adaptador
                self._adaptadores[provedor] = criar_adaptador(nome)
            return self._adaptadores[provedor]

    def gerar(self, tarefa: str, sistema: str, entrada: str, esquema: type[BaseModel],
              contexto: Contexto) -> Resposta:
        """Pede uma resposta no esquema, para a tarefa. Ver ia/roteador.py."""
        from ia.roteador import rotear  # aqui dentro para não importar em círculo

        return rotear(self, tarefa, sistema, entrada, esquema, contexto)

    def gravar_orcamento(self, contexto: Contexto) -> None:
        """Grava o saldo da conta do contexto (ao fim da análise ou da preparação)."""
        self.orcamento.gravar(self.config.caminho("orcamento"), contexto.conta, contexto.chave)
