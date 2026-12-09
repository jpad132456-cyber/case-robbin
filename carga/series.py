"""Busca as três séries públicas do momento da economia (D16q) na fonte oficial.

- Vendas do setor: índice de volume de vendas, sem ajuste sazonal, do varejo de
  veículos, motos, partes e peças (IBGE, Pesquisa Mensal de Comércio, tabela 8883 do SIDRA).
- Selic: a meta do Copom (Banco Central, série 432 do SGS), diária.
- Inadimplência das empresas: a da carteira de crédito das pessoas jurídicas
  (Banco Central, série 21083 do SGS), mensal.

Cada resposta é guardada como veio, byte a byte, em
`lakehouse/series_publicas/<carimbo>/` (fora do git), com um `consulta.json` que
diz a fonte, o endereço, a hora da consulta e a impressão digital de cada
arquivo. O Python só confere que a resposta tem o formato esperado; quem lê os
valores é a pipeline (bronze → prata → ouro), com as expectativas.

Uso: uv run python -m carga.series
"""

import json
import shutil
import sys
import urllib.request
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from preenchimento.perfil import impressao_de_bytes

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "lakehouse" / "series_publicas"

INICIO = date(2010, 1, 1)  # cobre 12 meses antes do primeiro pedido possível (junho de 2012, D16u)
ANOS_POR_JANELA = 10  # a API do SGS entrega no máximo 10 anos por consulta

SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial={inicio}&dataFinal={fim}"
SIDRA = "https://apisidra.ibge.gov.br/values/t/8883/n1/all/v/7169/p/all/c11046/56736/c85/103159"

# serie → (formato, fonte, código no SGS)
SERIES = {
    "selic": ("sgs", "Banco Central, SGS 432: meta da Selic definida pelo Copom (% ao ano), diária", 432),
    "inadimplencia_empresas": ("sgs", "Banco Central, SGS 21083: inadimplência da carteira de crédito, "
                                      "pessoas jurídicas, total (%), mensal", 21083),
    "vendas_do_setor": ("sidra", "IBGE, Pesquisa Mensal de Comércio, SIDRA 8883: índice de volume de vendas no "
                                 "comércio varejista ampliado, veículos, motocicletas, partes e peças, sem ajuste "
                                 "sazonal (2022=100), mensal",
                        None),
}

# Navegador genérico: a fonte não precisa saber quem consulta.
CABECALHO = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


class ErroNaSerie(Exception):
    """A resposta não tem o formato esperado (página de erro, série vazia...)."""


# ------------------------------------------------------------------- janelas

def _mais_anos(dia: date, anos: int) -> date:
    try:
        return dia.replace(year=dia.year + anos)
    except ValueError:  # 29 de fevereiro
        return dia.replace(year=dia.year + anos, day=28)


def janelas(inicio: date, fim: date, anos: int = ANOS_POR_JANELA) -> list[tuple[date, date]]:
    """Janelas seguidas, sem sobreposição, cada uma com menos de `anos` anos, de `inicio` a `fim`."""
    partes = []
    while inicio <= fim:
        ultimo = min(_mais_anos(inicio, anos) - timedelta(days=1), fim)
        partes.append((inicio, ultimo))
        inicio = ultimo + timedelta(days=1)
    return partes


# ------------------------------------------------------------------- leitura

def _decimal(texto: str) -> Decimal | None:
    try:
        return Decimal(texto)
    except (InvalidOperation, TypeError):
        return None


def ler_sgs(conteudo: bytes) -> list[tuple[date, Decimal | None]]:
    """`[{"data": "dd/mm/aaaa", "valor": "3.36"}, ...]` → (data, valor). Valor ilegível vira None."""
    try:
        itens = json.loads(conteudo)
    except json.JSONDecodeError as erro:
        raise ErroNaSerie(f"a resposta do SGS não é JSON: {erro}") from None
    if not isinstance(itens, list) or not itens:
        raise ErroNaSerie("a resposta do SGS não é uma lista com valores")
    pontos = []
    for item in itens:
        if not isinstance(item, dict) or set(item) != {"data", "valor"}:
            raise ErroNaSerie(f"item do SGS fora do formato: {item!r:.80}")
        pontos.append((datetime.strptime(item["data"], "%d/%m/%Y").date(), _decimal(item["valor"])))
    return pontos


def coluna_do_mes(cabecalho: dict) -> str:
    """No SIDRA, a primeira linha diz o que é cada coluna; o mês vem na que se chama 'Mês (Código)'."""
    for chave, nome in cabecalho.items():
        if nome == "Mês (Código)":
            return chave
    raise ErroNaSerie("a resposta do SIDRA não tem a coluna 'Mês (Código)'")


def ler_sidra(conteudo: bytes) -> list[tuple[date, Decimal | None]]:
    """A primeira linha é o cabeçalho; nas outras, o mês (AAAAMM) e o valor `V`.

    Valor que não é número (o SIDRA usa "...", "-" ou "X") vira None.
    """
    try:
        itens = json.loads(conteudo)
    except json.JSONDecodeError as erro:
        raise ErroNaSerie(f"a resposta do SIDRA não é JSON: {erro}") from None
    if not isinstance(itens, list) or len(itens) < 2 or not isinstance(itens[0], dict):
        raise ErroNaSerie("a resposta do SIDRA não traz cabeçalho e valores")
    mes = coluna_do_mes(itens[0])
    pontos = []
    for item in itens[1:]:
        codigo = item.get(mes, "")
        if len(codigo) != 6 or not codigo.isdigit():
            raise ErroNaSerie(f"mês do SIDRA fora do formato AAAAMM: {codigo!r}")
        pontos.append((date(int(codigo[:4]), int(codigo[4:]), 1), _decimal(item.get("V"))))
    return pontos


LEITORES = {"sgs": ler_sgs, "sidra": ler_sidra}


# ------------------------------------------------------------------- busca

def _baixar(endereco: str) -> bytes:
    pedido = urllib.request.Request(endereco, headers=CABECALHO)
    with urllib.request.urlopen(pedido, timeout=120) as resposta:
        return resposta.read()


def enderecos(serie: str, hoje: date) -> list[str]:
    formato, _, codigo = SERIES[serie]
    if formato == "sidra":
        return [SIDRA]
    return [SGS.format(codigo=codigo, inicio=inicio.strftime("%d/%m/%Y"), fim=fim.strftime("%d/%m/%Y"))
            for inicio, fim in janelas(INICIO, hoje)]


def buscar(hoje: date | None = None, pasta: Path = PASTA, baixar=_baixar) -> Path:
    """Busca as três séries e grava a consulta numa pasta nova. Devolve a pasta."""
    agora = datetime.now(UTC)
    hoje = hoje or agora.date()
    carimbo = agora.strftime("%Y%m%dT%H%M%SZ")
    parcial = pasta / f".{carimbo}.parcial"
    parcial.mkdir(parents=True)
    try:
        registros = []
        for serie, (formato, fonte, _) in SERIES.items():
            for parte, endereco in enumerate(enderecos(serie, hoje), start=1):
                conteudo = baixar(endereco)
                pontos = LEITORES[formato](conteudo)  # recusa resposta fora do formato
                nome = f"{formato}.{serie}.{parte}.json"
                (parcial / nome).write_bytes(conteudo)
                registros.append({
                    "arquivo": nome, "serie": serie, "fonte": fonte, "endereco": endereco,
                    "consultado_em": agora.isoformat(timespec="seconds"),
                    "impressao": impressao_de_bytes(conteudo), "pontos": len(pontos),
                    "primeiro": pontos[0][0].isoformat(), "ultimo": pontos[-1][0].isoformat(),
                    "sem_valor": sum(1 for _, valor in pontos if valor is None),
                })
        consulta = {"carimbo": carimbo, "arquivos": registros}
        (parcial / "consulta.json").write_text(json.dumps(consulta, ensure_ascii=False, indent=1), encoding="utf-8")
        final = pasta / carimbo
        parcial.rename(final)  # a pasta só aparece com a consulta inteira
        return final
    except BaseException:
        shutil.rmtree(parcial, ignore_errors=True)
        raise


def ultima_consulta(pasta: Path = PASTA) -> Path | None:
    """A consulta completa mais recente (o carimbo ordena por data)."""
    completas = sorted(p for p in pasta.glob("*") if p.is_dir() and not p.name.startswith(".")
                       and (p / "consulta.json").exists()) if pasta.exists() else []
    return completas[-1] if completas else None


def main() -> None:
    pasta = buscar()
    consulta = json.loads((pasta / "consulta.json").read_text(encoding="utf-8"))
    print(f"Séries públicas gravadas em {pasta.relative_to(RAIZ)}")
    for registro in consulta["arquivos"]:
        print(f"- {registro['arquivo']}: {registro['pontos']} pontos, de {registro['primeiro']} "
              f"a {registro['ultimo']}" + (f", {registro['sem_valor']} sem valor" if registro["sem_valor"] else ""))


if __name__ == "__main__":
    try:
        main()
    except (ErroNaSerie, OSError) as erro:
        sys.exit(f"Erro: {erro}")
