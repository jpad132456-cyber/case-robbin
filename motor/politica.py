"""Lê e confere os números da política (semantica/politica.yml, C29).

A política de crédito está escrita em docs/politica.md, para gente ler, e os
números dela estão em semantica/politica.yml, para o motor ler. Este arquivo
lê o YAML com `yaml.safe_load` (D5) e confere cada campo com o pydantic:
campo que falta, campo a mais ou tipo errado é erro, com o nome do campo.

Números com casas (1.2, 0.8, 42.8) viram `Decimal`, para as contas e os cortes
não sofrerem com o arredondamento do `float` (94,9% nunca vira 95%).
"""

from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import Field, field_validator, model_validator

from motor.semantica import Modelo

ARQUIVO = Path(__file__).resolve().parent.parent / "semantica" / "politica.yml"

NIVEIS = ("alta", "media", "baixa")


class Pesos(Modelo):
    alta: int = Field(gt=0)
    media: int = Field(gt=0)
    baixa: int = Field(gt=0)


class Criterio(Modelo):
    importancia: str
    importancia_sem_historico_ou_um_socio: str | None = None
    escala: tuple[int, int]
    nao_se_aplica: int | None
    so_com_autorizacao: bool = False
    cortes: dict[str, Decimal]
    peso_do_declarado: int | None = None

    @field_validator("importancia", "importancia_sem_historico_ou_um_socio")
    @classmethod
    def _nivel(cls, valor):
        if valor is not None and valor not in NIVEIS:
            raise ValueError(f"importância {valor!r} não é uma de {NIVEIS}")
        return valor

    @model_validator(mode="after")
    def _escala(self):
        pior, melhor = self.escala
        if pior > 0 or melhor < 0:
            raise ValueError("a escala vai do pior (≤ 0) ao melhor (≥ 0): neutro vale 0")
        if self.nao_se_aplica is not None and not pior <= self.nao_se_aplica <= melhor:
            raise ValueError("'não se aplica' fora da escala")
        return self


class Categoria(Modelo):
    nota_a_partir_de: int = Field(ge=0, le=100)
    fracao_pct: int = Field(gt=0, le=100)


class Nota(Modelo):
    neutro: int
    minima: int
    maxima: int


class Borda(Modelo):
    distancia_do_corte: Decimal


class SemAlerta(Modelo):
    nota_para_100_pct: int = Field(ge=0, le=100)
    importancias_que_contam: list[str] = Field(min_length=1)
    sinais_de_fraude: list[str] = Field(min_length=1)

    @field_validator("importancias_que_contam")
    @classmethod
    def _niveis(cls, valor):
        errados = [v for v in valor if v not in NIVEIS]
        if errados:
            raise ValueError(f"importâncias {errados} não são de {NIVEIS}")
        return valor


class Definicoes(Modelo):
    novo_na_distribuidora_abaixo_de_meses: int
    cnpj_novo_abaixo_de_meses: int
    socio_relevante_participacao_pct: Decimal
    atraso_grave_dias: int
    inadimplencia_dias: int
    tolerancia_em_dia_dias: int = Field(ge=0)
    janela_meses: int
    historico_para_comparar_meses: int


class Setor(Modelo):
    cnae_comeca_com: list[str] = Field(min_length=1)


class Valor(Modelo):
    margem_do_setor_pct: Decimal
    compras_para_ciclo_proprio: int
    parecidos_minimo: int
    parecidos_desconto_pct: Decimal
    escada_multiplo: Decimal
    prazo_folga_dias: int
    prazo_maximo_dias: int
    momento_ruim_fator: Decimal
    liberacao_em_partes_categoria_pct: int


class NivelDeParcelas(Modelo):
    parcelas: int = Field(ge=1)
    multiplicador_do_teto: Decimal = Field(gt=0)


class NiveisDeParcelas(Modelo):
    alta: NivelDeParcelas
    media: NivelDeParcelas
    baixa: NivelDeParcelas


class PagamentoUnico(Modelo):
    multiplicador_do_teto: Decimal = Field(gt=0)


class Parcelas(Modelo):
    """As parcelas casadas com o giro (D29): o nível de confiança diz quantas e quanto do teto."""
    intervalo_dias: int = Field(gt=0)
    prazo_mais_longo_dias: int = Field(gt=0)
    alta_na_categoria_pct: int = Field(gt=0, le=100)
    baixa_na_categoria_pct: int = Field(gt=0, le=100)
    niveis: NiveisDeParcelas
    pagamento_unico: PagamentoUnico

    @model_validator(mode="after")
    def _coerente(self):
        alta, media, baixa = self.niveis.alta, self.niveis.media, self.niveis.baixa
        if not alta.parcelas >= media.parcelas >= baixa.parcelas:
            raise ValueError("as parcelas vão da alta para a baixa, sem subir")
        if not alta.multiplicador_do_teto >= media.multiplicador_do_teto >= baixa.multiplicador_do_teto:
            raise ValueError("os multiplicadores do teto vão da alta para a baixa, sem subir")
        if alta.parcelas * self.intervalo_dias > self.prazo_mais_longo_dias:
            raise ValueError("a última parcela da alta passa do prazo mais longo")
        if min(baixa.multiplicador_do_teto, self.pagamento_unico.multiplicador_do_teto) < 1:
            raise ValueError("nenhum multiplicador abaixo de 1: ninguém recebe menos que antes das parcelas (D29)")
        if self.pagamento_unico.multiplicador_do_teto > baixa.multiplicador_do_teto:
            raise ValueError("com sinal de fraude, o multiplicador não passa o da baixa (decisão 4 da D29)")
        if self.baixa_na_categoria_pct >= self.alta_na_categoria_pct:
            raise ValueError("a categoria da baixa fica abaixo da categoria da alta")
        return self

    def do_nivel(self, nivel: str) -> NivelDeParcelas:
        return getattr(self.niveis, nivel)


class Sinais(Modelo):
    pedido_fora_do_normal_acima_de_vezes: Decimal
    tipo_de_compra_recorrente_ate_vezes: Decimal
    devolucoes_acima_de_pct: Decimal
    folga_caindo_dias: Decimal
    consultas_minimo: int
    consultas_janela_dias: int
    mudanca_no_cadastro_meses: int
    mudanca_no_cadastro_campos: list[str]
    experiencia_no_setor_meses: int
    cliente_dormente_meses: int
    mix_novo_acima_de_pct: Decimal
    vendedor_minimo_de_pedidos: int
    vendedor_impreciso_a_partir_de_pct: Decimal
    carteira_minimo_de_clientes: int
    carteira_ruim_a_partir_de_pct: Decimal
    divida_relevante_quitada_acima_de: Decimal


class Contradicoes(Modelo):
    tempo_de_cliente_folga_meses: int = Field(ge=0)
    compras_por_mes_acima_de_vezes: Decimal = Field(gt=0)


class TetoDoRegime(Modelo):
    de: date
    ate: date | None
    mei: Decimal
    simples_nacional: Decimal
    lei: str


class Economia(Modelo):
    vendas_queda_pct: Decimal
    selic_alta_pontos: Decimal
    inadimplencia_alta_pontos: Decimal
    defasagem_das_mensais_meses: int
    comparar_com_meses_antes: int


class Politica(Modelo):
    versao: int = Field(ge=1)
    pesos: Pesos
    criterios: dict[str, Criterio]
    nota: Nota
    categorias: list[Categoria] = Field(min_length=1)
    sem_alerta: SemAlerta
    borda: Borda
    definicoes: Definicoes
    setor: Setor
    valor: Valor
    parcelas: Parcelas
    sinais: Sinais
    contradicoes: Contradicoes
    teto_do_regime: list[TetoDoRegime] = Field(min_length=1)
    economia: Economia

    @model_validator(mode="after")
    def _ordem(self):
        notas = [c.nota_a_partir_de for c in self.categorias]
        if notas != sorted(notas, reverse=True) or len(set(notas)) != len(notas):
            raise ValueError("as categorias vão da maior nota para a menor, sem repetir")
        if len(notas) > 1 and not notas[1] < self.sem_alerta.nota_para_100_pct <= notas[0]:
            raise ValueError("a nota para 100% sem alerta fica entre o segundo corte e o primeiro")
        vigencias = sorted(self.teto_do_regime, key=lambda t: t.de)
        for antes, depois in zip(vigencias, vigencias[1:]):
            if antes.ate is None or (depois.de - antes.ate).days != 1:
                raise ValueError(f"o teto do regime tem buraco ou sobreposição entre {antes.ate} e {depois.de}")
        if vigencias[-1].ate is not None:
            raise ValueError("a última vigência do teto do regime fica aberta (ate: null)")
        fracoes = {c.fracao_pct for c in self.categorias}
        for nome in ("alta_na_categoria_pct", "baixa_na_categoria_pct"):
            if getattr(self.parcelas, nome) not in fracoes:
                raise ValueError(f"parcelas.{nome} não é uma das categorias da nota")
        return self

    def peso(self, criterio: str, alta: bool = False) -> int:
        """O peso do critério; `alta`: vale a importância do caso especial (CPF dos sócios)."""
        c = self.criterios[criterio]
        nivel = c.importancia_sem_historico_ou_um_socio if alta and c.importancia_sem_historico_ou_um_socio else c.importancia
        return getattr(self.pesos, nivel)

    def categorias_em_vigor(self, sem_alerta: bool = False) -> list[tuple[int, int]]:
        """(nota a partir de, fração) de cada categoria; sem alerta, o 100% começa mais cedo (D16v)."""
        cortes = [(c.nota_a_partir_de, c.fracao_pct) for c in self.categorias]
        if sem_alerta:
            cortes[0] = (self.sem_alerta.nota_para_100_pct, cortes[0][1])
        return cortes

    def fracao(self, nota: Decimal, sem_alerta: bool = False) -> int:
        """A fração do valor máximo (em %) que a nota dá; 0 abaixo da menor categoria."""
        for corte, fracao in self.categorias_em_vigor(sem_alerta):
            if nota >= corte:
                return fracao
        return 0

    def cortes_da_nota(self, sem_alerta: bool = False) -> list[int]:
        return [corte for corte, _ in self.categorias_em_vigor(sem_alerta)]

    def peso_minimo_do_alerta(self) -> int:
        """O menor peso de critério em que "ruim" é alerta (D16v)."""
        return min(getattr(self.pesos, n) for n in self.sem_alerta.importancias_que_contam)

    def teto_do_regime_em(self, dia: date) -> TetoDoRegime:
        for t in self.teto_do_regime:
            if t.de <= dia and (t.ate is None or dia <= t.ate):
                return t
        raise ValueError(f"nenhuma vigência do teto do regime cobre {dia}")


@lru_cache(maxsize=1)
def carregar(arquivo: Path = ARQUIVO) -> Politica:
    """Lê e confere a política. Lida uma vez por processo (o arquivo não muda durante a rodada)."""
    with Path(arquivo).open(encoding="utf-8") as f:
        return Politica.model_validate(yaml.safe_load(f) or {})
