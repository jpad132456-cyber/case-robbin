"""O resultado do de-para, pronto para subir ao pouso e virar a prata (C28).

O Python aplica o de-para aprovado a todas as linhas da base
(`preenchimento/aplicar.py`). Aqui o resultado vira arquivos JSONL, um por
tabela do contrato, uma linha por linha da tabela:

    {"tabela": ..., "parte": ..., "linha": ..., "arquivo": ..., "valores": {coluna: texto}}

- `valores` traz todas as colunas do contrato, como texto: reais e percentuais
  sem zeros sobrando (nada é arredondado), datas AAAA-MM-DD, sim ou não como
  `true`/`false`, vazio como `null`. A prata lê cada uma no tipo do contrato e
  confere (`pipeline/gerar_prata.py`).
- `parte`, `linha` e `arquivo` dizem de onde a linha veio na base.
- O que o de-para mandou para a quarentena vai em `_quarentena_do_de_para.jsonl`,
  com a coluna e o motivo, sem nenhum valor.

As linhas brutas que o Python guarda para as checagens (`Resultado.brutas`)
nunca sobem: telefone, conta, documento e endereço chegam à prata já como
códigos (D26).
"""

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal

from motor.contrato import Contrato
from preenchimento.aplicar import Resultado

QUARENTENA = "_quarentena_do_de_para"


class ErroNaPrata(Exception):
    """O resultado do de-para não tem a forma do contrato."""


def texto(valor) -> str | None:
    """Um valor do de-para como texto, sem perder nem arredondar nada."""
    if valor is None:
        return None
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, Decimal):
        return format(valor.normalize(), "f")
    if isinstance(valor, (int, str)):
        return str(valor)
    raise ErroNaPrata(f"valor de tipo inesperado: {type(valor).__name__}")


def impressao_do_de_para(gravado: dict) -> str:
    """A impressão digital do de-para aprovado: muda se qualquer regra muda."""
    texto_do_de_para = json.dumps(gravado["de_para"], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto_do_de_para.encode("utf-8")).hexdigest()[:16]


def _arquivo_da_parte(resultado: Resultado) -> dict[tuple[str, int], str]:
    return {(c.tabela, c.parte): c.arquivo for c in resultado.contagens}


def linhas(resultado: Resultado, contrato: Contrato) -> dict[str, list[dict]]:
    """Tabela → as linhas como sobem. Recusa linha sem as colunas do contrato."""
    origem = _arquivo_da_parte(resultado)
    saida: dict[str, list[dict]] = {}
    for tabela in contrato.tabelas:
        nomes = [c.nome for c in tabela.colunas]
        for s in resultado.tabelas.get(tabela.nome, []):
            if set(s.valores) != set(nomes):
                faltam = sorted(set(nomes) - set(s.valores))
                sobram = sorted(set(s.valores) - set(nomes))
                raise ErroNaPrata(f"{tabela.nome}, linha {s.linha}: faltam {faltam}, sobram {sobram}")
            saida.setdefault(tabela.nome, []).append({
                "tabela": tabela.nome, "parte": s.parte, "linha": s.linha,
                "arquivo": origem[(tabela.nome, s.parte)],
                "valores": {n: texto(s.valores[n]) for n in nomes},
            })
    fora = sorted(set(resultado.tabelas) - {t.nome for t in contrato.tabelas})
    if fora:
        raise ErroNaPrata(f"tabelas fora do contrato: {fora}")
    return saida


def quarentena(resultado: Resultado) -> list[dict]:
    return [{"tabela": q.tabela, "parte": q.parte, "linha": q.linha, "arquivo": q.arquivo,
             "coluna": q.coluna, "motivo": q.motivo} for q in resultado.quarentena]


def _jsonl(registros: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros).encode("utf-8")


def arquivos(resultado: Resultado, contrato: Contrato) -> dict[str, bytes]:
    """Nome do arquivo → conteúdo. Tabela sem nenhuma linha não tem arquivo."""
    saida = {f"{tabela}.jsonl": _jsonl(registros) for tabela, registros in linhas(resultado, contrato).items()}
    recusadas = quarentena(resultado)
    if recusadas:
        saida[f"{QUARENTENA}.jsonl"] = _jsonl(recusadas)
    return saida


def manifesto(resultado: Resultado, contrato: Contrato, impressao_da_base: str, impressao_do_de_para: str,
              gravado_em: datetime | None = None) -> dict:
    """O que subiu: a versão e quantas linhas tem cada tabela. Sobe por último."""
    contagem = {t.nome: len(resultado.tabelas.get(t.nome, [])) for t in contrato.tabelas}
    return {
        "impressao_da_base": impressao_da_base,
        "impressao_do_de_para": impressao_do_de_para,
        "gravado_em": (gravado_em or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ"),
        "tabelas": contagem,
        "quarentena_do_de_para": len(resultado.quarentena),
        "contagens": [asdict(c) for c in resultado.contagens],  # o que o de-para fez com cada arquivo
    }
