"""As métricas da semântica, calculadas pelo mesmo id (plano, seção 3).

Cada métrica de `semantica/metricas.yml` tem aqui uma função registrada com
`@metrica("<id>", depende=[...])`. Um teste confere a correspondência nos dois
sentidos: nenhuma métrica da semântica fica sem função, e nenhuma função
existe sem a definição.

`calcular` roda todas na ordem das dependências e devolve, para cada id, um
`Resultado`:
- `situacao`: calculada, não se aplica (o lojista não tem o histórico que a
  métrica pede, D16d), falta (o dado não chegou, D15) ou sem autorização (os
  critérios de capacidade, D16m);
- `valor`: o número, o sim ou não, a lista;
- `pontos` e `peso`: só nos critérios da nota; `pontos` é o valor na escala,
  antes do peso. Fora da nota: `pontos` vazio;
- `quando_falta`: o que a falta acionou (neutro, pesa contra, pedir dado,
  mandar para analista), copiado da semântica;
- `detalhe`: os números usados, para a trilha.

Os grupos estão em arquivos próprios (relacao, pagamento, robbin, cadastro,
pedido, capacidade, economia); o valor, a nota e a borda, em `motor/limite.py`.
"""

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Callable

from motor.politica import Politica

CALCULADA, NAO_SE_APLICA, FALTA, SEM_AUTORIZACAO = "calculada", "não se aplica", "falta", "sem autorização"
PESA_CONTRA, NEUTRO, PEDIR_DADO, ANALISTA = "pesa contra", "neutro", "pedir dado", "mandar para analista"


@dataclass
class Resultado:
    situacao: str = CALCULADA
    valor: object = None
    pontos: int | None = None
    peso: int | None = None
    quando_falta: str | None = None
    detalhe: dict = field(default_factory=dict)
    id: str = ""

    def contribuicao(self) -> int | None:
        return None if self.pontos is None or self.peso is None else self.pontos * self.peso

    def para_trilha(self) -> dict:
        saida = {k: v for k, v in asdict(self).items() if v not in (None, {}, "") or k == "valor"}
        saida.pop("id", None)
        return saida


@dataclass(frozen=True)
class Registrada:
    id: str
    funcao: Callable
    depende: tuple[str, ...]


REGISTRO: dict[str, Registrada] = {}


def metrica(id: str, depende: tuple[str, ...] | list[str] = ()):
    """Registra a função que calcula a métrica `id` da semântica."""
    def registrar(funcao):
        if id in REGISTRO:
            raise ValueError(f"métrica {id} registrada duas vezes")
        REGISTRO[id] = Registrada(id, funcao, tuple(depende))
        return funcao
    return registrar


@dataclass
class Contexto:
    """O que cada função recebe: a ficha, a política, a semântica e o que já foi calculado."""

    ficha: object
    politica: Politica
    semantica: dict
    autorizacao: bool
    r: dict[str, Resultado] = field(default_factory=dict)
    memoria: dict = field(default_factory=dict)
    atual: str = ""

    def v(self, id: str):
        return self.r[id].valor

    def calculado(self, id: str) -> bool:
        return self.r[id].situacao == CALCULADA

    # --- jeitos de devolver um resultado -----------------------------------
    def criterio(self, pontos: int, valor=None, alta: bool = False, peso: int | None = None, **detalhe) -> Resultado:
        """Critério da nota, calculado: `pontos` na escala, o peso pela importância."""
        return Resultado(CALCULADA, valor, pontos, peso if peso is not None else self.politica.peso(self.atual, alta),
                         detalhe=detalhe)

    def nao_se_aplica(self, motivo: str, valor=None, alta: bool = False, **detalhe) -> Resultado:
        """Sem o histórico que a métrica pede. Num critério, vale o 'não se aplica' da política."""
        criterio = self.politica.criterios.get(self.atual)
        if criterio is not None and criterio.nao_se_aplica is not None:
            return Resultado(NAO_SE_APLICA, valor, criterio.nao_se_aplica, self.politica.peso(self.atual, alta),
                             detalhe={"motivo": motivo, **detalhe})
        return Resultado(NAO_SE_APLICA, valor, detalhe={"motivo": motivo, **detalhe})

    def falta(self, motivo: str, campos: list[str] | None = None, se_pesa_contra=True, alta: bool = False,
              quando_falta: str | None = None, **detalhe) -> Resultado:
        """O dado não chegou: vale o quando_falta da semântica (D15, D15b).

        Pesa contra: num critério, −1 × peso; num sinal, `se_pesa_contra` (o
        sinal de risco conta como batido; o sinal a favor não é dado).
        """
        acao = quando_falta or self.semantica[self.atual].quando_falta.value
        detalhe = {"motivo": motivo, "campos": campos or [], **detalhe}
        if acao == PESA_CONTRA:
            if self.atual in self.politica.criterios:
                return Resultado(FALTA, None, -1, self.politica.peso(self.atual, alta), acao, detalhe)
            return Resultado(FALTA, se_pesa_contra, quando_falta=acao, detalhe=detalhe)
        return Resultado(FALTA, None, quando_falta=acao, detalhe=detalhe)

    def sem_autorizacao(self, motivo: str) -> Resultado:
        return Resultado(SEM_AUTORIZACAO, None, detalhe={"motivo": motivo})

    def sinal(self, bateu: bool, **detalhe) -> Resultado:
        """Sinal sem pontos (fraude, à IA) ou marca: o valor é o sim ou não; os números vão no detalhe."""
        return Resultado(CALCULADA, bool(bateu), detalhe=detalhe)

    def medida(self, valor, **detalhe) -> Resultado:
        """Uma medida sem pontos (meses, reais, razão)."""
        return Resultado(CALCULADA, valor, detalhe=detalhe)


def ordem() -> list[str]:
    """Os ids na ordem em que podem ser calculados (cada um depois do que ele usa)."""
    _carregar_grupos()
    feitos: list[str] = []
    visitando: set[str] = set()

    def visitar(id: str):
        if id in feitos:
            return
        if id in visitando:
            raise ValueError(f"dependência circular em {id}")
        if id not in REGISTRO:
            raise KeyError(f"métrica {id} usada como dependência e não registrada")
        visitando.add(id)
        for d in REGISTRO[id].depende if REGISTRO[id].depende != ("*",) else ():
            visitar(d)
        visitando.discard(id)
        feitos.append(id)

    # depende=("*",): depois de todas as outras (a lista do que faltou).
    por_ultimo = [id for id, r in REGISTRO.items() if r.depende == ("*",)]
    for id in REGISTRO:
        if id not in por_ultimo:
            visitar(id)
    return feitos + por_ultimo


def calcular(ficha, politica: Politica, semantica: dict, autorizacao: bool = False) -> dict[str, Resultado]:
    """Todas as métricas de um pedido, na ordem das dependências.

    `semantica`: id → Metrica (motor.semantica). `autorizacao`: os dados
    autorizados (D16m) chegaram e entram na conta.
    """
    ctx = Contexto(ficha, politica, semantica, autorizacao)
    for id in ordem():
        ctx.atual = id
        resultado = REGISTRO[id].funcao(ctx)
        resultado.id = id
        if resultado.situacao == FALTA and resultado.quando_falta is None:
            resultado.quando_falta = semantica[id].quando_falta.value
        ctx.r[id] = resultado
    return ctx.r


def _carregar_grupos():
    """Importa os arquivos de cada grupo: o import é que registra as funções."""
    from motor import limite  # noqa: F401
    from motor.metricas import (cadastro, capacidade, economia, pagamento, pedido, relacao,  # noqa: F401
                                robbin)


def como_decimal(valor) -> Decimal | None:
    return None if valor is None else Decimal(valor)
