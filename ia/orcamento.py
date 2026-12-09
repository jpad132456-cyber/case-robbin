"""O orçamento compartilhado entre análises, na memória do programa (C4).

Três contas (D3, D26):
- "analise": cada análise tem o seu teto (US$ 1 e 15 chamadas), pela chave
  da análise;
- "rodada": um teto só para todas as análises da rodada, quando definido
  (hoje vazio: espera o perfil da base, D3);
- "preparacao": o teto da preparação de uma versão da base (US$ 3 e 10
  chamadas), pela impressão digital da base.

Como várias análises rodam ao mesmo tempo (C5), tudo passa por uma trava:
duas threads nunca gastam o mesmo saldo.

Como funciona uma chamada:
1. `reservar` confere o saldo e já conta a chamada (antes de ela sair, para
   que 20 threads não passem juntas pela última vaga);
2. a chamada é feita;
3. `registrar` soma o custo real.

Limitação: o custo só se sabe depois da resposta. Uma chamada que começa com
saldo pode terminar acima do teto pelo próprio custo; a seguinte é barrada.

Quando a escala crescer, este é o único arquivo que muda (Redis, plano 12.5).
"""

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from ia.configuracao import Orcamento as Tetos
from ia.configuracao import Teto
from ia.tipos import OrcamentoEstourado

CONTAS = ("analise", "preparacao")
CHAVE_RODADA = "rodada"


class Orcamento:
    def __init__(self, tetos: Tetos):
        self._tetos = tetos
        self._trava = threading.Lock()
        self._gasto: dict[tuple[str, str], dict] = {}
        self._liberado_a_mais: dict[tuple[str, str], int] = {}

    def _conta(self, conta: str, chave: str) -> dict:
        return self._gasto.setdefault((conta, chave), {"custo_usd": 0.0, "chamadas": 0})

    def _teto(self, conta: str, chave: str) -> Teto | None:
        """O teto da conta, multiplicado pelas liberações a mais."""
        base = self._tetos.rodada if conta == CHAVE_RODADA else getattr(self._tetos, conta)
        if base is None:
            return None
        vezes = 1 + self._liberado_a_mais.get((conta, chave), 0)
        return Teto(custo_usd=base.custo_usd * vezes, chamadas=base.chamadas * vezes)

    def _contas_afetadas(self, conta: str, chave: str) -> list[tuple[str, str]]:
        if conta not in CONTAS:
            raise ValueError(f"conta desconhecida: {conta!r}")
        afetadas = [(conta, chave)]
        if conta == "analise" and self._tetos.rodada is not None:
            afetadas.append((CHAVE_RODADA, CHAVE_RODADA))
        return afetadas

    def reservar(self, conta: str, chave: str) -> None:
        """Confere o saldo e conta a chamada. Sem saldo: OrcamentoEstourado."""
        with self._trava:
            afetadas = self._contas_afetadas(conta, chave)
            for c, k in afetadas:
                teto = self._teto(c, k)
                gasto = self._conta(c, k)
                if gasto["chamadas"] >= teto.chamadas:
                    raise OrcamentoEstourado(c, k, f"{gasto['chamadas']} de {teto.chamadas} chamadas")
                if gasto["custo_usd"] >= teto.custo_usd:
                    raise OrcamentoEstourado(c, k, f"US$ {gasto['custo_usd']:.4f} de {teto.custo_usd:.2f}")
            for c, k in afetadas:
                self._conta(c, k)["chamadas"] += 1

    def registrar(self, conta: str, chave: str, custo_usd: float) -> None:
        """Soma o custo real de uma chamada já reservada."""
        with self._trava:
            for c, k in self._contas_afetadas(conta, chave):
                self._conta(c, k)["custo_usd"] += custo_usd

    def liberar_mais(self, conta: str, chave: str) -> None:
        """Mais um teto inteiro para esta conta (a preparação pergunta antes, D26)."""
        with self._trava:
            self._liberado_a_mais[(conta, chave)] = self._liberado_a_mais.get((conta, chave), 0) + 1

    def saldo(self, conta: str, chave: str) -> dict:
        """Gasto e teto de cada conta afetada, para a telemetria."""
        with self._trava:
            saldo = {}
            for c, k in self._contas_afetadas(conta, chave):
                teto = self._teto(c, k)
                gasto = self._conta(c, k)
                saldo[c] = {
                    "custo_usd": round(gasto["custo_usd"], 6),
                    "chamadas": gasto["chamadas"],
                    "teto_custo_usd": teto.custo_usd,
                    "teto_chamadas": teto.chamadas,
                }
            if conta == "analise" and self._tetos.rodada is None:
                saldo["rodada"] = "sem teto definido (D3)"
            return saldo

    def gravar(self, caminho: Path, conta: str, chave: str) -> None:
        """Acrescenta ao arquivo o saldo de uma conta (ao fim da análise ou da preparação)."""
        linha = {"data_hora": datetime.now(timezone.utc).isoformat(), "conta": conta, "chave": chave,
                 "saldo": self.saldo(conta, chave)}
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with self._trava, open(caminho, "a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
