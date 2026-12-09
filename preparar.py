"""Carga de um ambiente no Databricks (fase 5; C10, C18, C24, C28).

    uv run preparar.py dev

Os passos:
1. Lê a base do ambiente (config/<ambiente>.yml, caminhos.base) e calcula a
   impressão digital da versão.
2. Pega o de-para aprovado dessa versão (fase 4) e o aplica a todas as linhas,
   no Python (C28). Sem de-para aprovado, para: ele é feito antes, com IA.
3. Gera o bronze da base (pipeline/gerado/bronze.sql) e confere que a prata
   (pipeline/prata.sql) está em dia com o contrato.
4. Confere a cota de tabelas do Databricks (C19 revista): conta as tabelas
   novas que a pipeline vai criar e para se a rodada deixar menos de 10 vagas
   livres num esquema ou 25 na conta (só segue com --cota-apertada, depois do
   sim do dono do projeto). Nada foi criado até aqui.
5. Publica esquemas, volume e pipeline (databricks bundle deploy).
6. Sobe para o pouso a base como chegou, a consulta mais recente das séries
   públicas e o resultado do de-para.
7. Roda a pipeline: primeiro só a validação do desenho, depois de verdade.
8. Confere, arquivo por arquivo, que o bronze tem as mesmas linhas, colunas e
   células preenchidas que o Python leu. Mostra as expectativas que falharam.
9. Baixa o ouro e a quarentena para lakehouse/<ambiente>/ouro.sqlite (C24).
10. Confere, linha por linha, que o que o de-para gerou está no ouro com os
    mesmos valores ou na quarentena com o motivo.
11. Grava o relatório de qualidade e o perfil da base
    (lakehouse/<ambiente>/qualidade_<impressão>.md) e mostra a cota depois.

dev e staging rodam. prod espera a rodada final (D8): o de-para do conjunto
de demonstração só é feito nela.
"""

import argparse
import json
import sys
from collections import defaultdict

from carga import conferir_prata, cota, databricks, ouro_local, pouso, prata, series
from carga.databricks import ErroNoDatabricks
from avaliacao import indicadores_dados
from ia.configuracao import ConfiguracaoInvalida, carregar
from motor import contrato as modulo_contrato
from pipeline import gerar, gerar_prata
from preenchimento.aplicar import aplicar
from preenchimento.de_para import DePara
from preenchimento.perfil import Arquivo, ErroDeLeitura, impressao_do_conjunto, ler_conjunto
from preenchimento.preparacao import ErroDePreparacao, carregar_aprovado

LINHAS = "_linhas_do_arquivo"
RESGATADAS = "_rescued_data"


def _texto(valor: str) -> str:
    return "'" + valor.replace("\\", "\\\\").replace("'", "\\'") + "'"


def esperado_no_bronze(arquivos: dict[str, Arquivo]) -> dict[str, dict[str, int]]:
    """O que o Python leu: caminho → {linhas, células preenchidas de cada coluna, linhas resgatadas}."""
    esperado = {}
    for caminho, arquivo in arquivos.items():
        contagem = {LINHAS: len(arquivo.linhas), RESGATADAS: 0}
        for coluna in arquivo.cabecalho:
            contagem[coluna] = sum(1 for linha in arquivo.linhas if linha[coluna] != "")
        esperado[caminho] = contagem
    return esperado


def sql_da_contagem(catalogo: str, impressao: str) -> str:
    """Uma consulta só: por arquivo, as linhas, as resgatadas e as células preenchidas de cada coluna."""
    tabela = f"`{catalogo}`.bronze.{gerar.TABELA_DA_BASE}"
    caminho = r"regexp_extract(_arquivo, '/base/[0-9a-f]{16}/(.*)$', 1)"
    filtro = f"_impressao_da_base = {_texto(impressao)}"
    return f"""SELECT {caminho} AS caminho, '{LINHAS}' AS coluna, count(*) AS n
FROM {tabela} WHERE {filtro} GROUP BY 1
UNION ALL
SELECT {caminho} AS caminho, '{RESGATADAS}' AS coluna, count_if(_rescued_data IS NOT NULL) AS n
FROM {tabela} WHERE {filtro} GROUP BY 1
UNION ALL
SELECT {caminho} AS caminho, coluna, count_if(nullif(texto, '') IS NOT NULL) AS n
FROM {tabela} LATERAL VIEW explode(linha) AS coluna, texto WHERE {filtro} GROUP BY 1, 2"""


def diferencas(esperado: dict[str, dict[str, int]], contado: dict[str, dict[str, int]]) -> list[str]:
    """O que não bate entre o Python e o bronze, em frases."""
    problemas = []
    for caminho, contagem in sorted(esperado.items()):
        lido = contado.get(caminho, {})
        if contagem[LINHAS] and not lido:
            problemas.append(f"{caminho}: não está no bronze")
            continue
        if contagem[LINHAS]:  # sem nenhuma linha, o bronze não tem como mostrar as colunas
            de_la = set(lido) - {LINHAS, RESGATADAS}
            daqui = set(contagem) - {LINHAS, RESGATADAS}
            if de_la != daqui:
                problemas.append(f"{caminho}: colunas diferentes; só no bronze: {sorted(de_la - daqui)}; "
                                 f"só no arquivo: {sorted(daqui - de_la)}")
        for coluna, n in contagem.items():
            if lido.get(coluna, 0) != n:
                problemas.append(f"{caminho}.{coluna}: o Python leu {n}, o bronze tem {lido.get(coluna, 0)}")
    for caminho in sorted(set(contado) - set(esperado)):
        problemas.append(f"{caminho}: está no bronze dessa versão, mas não na base")
    return problemas


def conferir_bronze(ambiente: str, arquivos: dict[str, Arquivo], impressao: str) -> list[str]:
    _, linhas = databricks.consultar(sql_da_contagem(databricks.catalogo(ambiente), impressao))
    contado: dict[str, dict[str, int]] = defaultdict(dict)
    for caminho, coluna, n in linhas:
        contado[caminho][coluna] = int(n)
    return diferencas(esperado_no_bronze(arquivos), contado)


def conferir_cota(ambiente: str) -> tuple[list[str], list[str]]:
    """A cota de tabelas antes da rodada: as linhas do relatório e os problemas (C19 revista)."""
    textos = [arquivo.read_text(encoding="utf-8")
              for arquivo in (gerar.DESTINO, gerar.PASTA / "series.sql", gerar_prata.DESTINO)]
    esquemas, conta = cota.montar(databricks.catalogo(ambiente), cota.tabelas_da_pipeline(textos),
                                  databricks.tabelas_vivas(), databricks.tabelas_apagadas(),
                                  databricks.cota_da_conta())
    return cota.conferir(esquemas, conta)


def cota_depois(ambiente: str) -> list[str]:
    """As vagas ocupadas depois da rodada, por esquema do ambiente e na conta (conta própria)."""
    vivas, apagadas = databricks.tabelas_vivas(), databricks.tabelas_apagadas()
    do_ambiente = databricks.catalogo(ambiente) + "."
    ocupadas = {e: cota.vagas(list(t.values()), apagadas.get(e, 0)) for e, t in vivas.items()}
    linhas = [f"{esquema}: {n} de {cota.LIMITE_POR_ESQUEMA}"
              for esquema, n in sorted(ocupadas.items()) if esquema.startswith(do_ambiente) and n]
    na_conta = sum(ocupadas.values())
    return linhas + [f"conta (dev, staging e prod): {na_conta} de 500"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Carga de um ambiente no Databricks (fase 5).")
    parser.add_argument("ambiente", choices=["dev", "staging", "prod"])
    parser.add_argument("--cota-apertada", action="store_true",
                        help="segue mesmo com pouca folga na cota de tabelas (só com o sim do dono do projeto)")
    argumentos = parser.parse_args()
    ambiente = argumentos.ambiente
    sys.stdout.reconfigure(line_buffering=True)  # os passos aparecem na ordem, entre as linhas da CLI
    if ambiente == "prod":
        print("prod espera a rodada final (D8): o de-para do conjunto de demonstração só é feito nela.")
        return 2

    print(f"1. Lendo a base de {ambiente}")
    configuracao = carregar(ambiente)
    if not configuracao.ambiente.caminhos.base:
        print(f"config/{ambiente}.yml não diz onde está a base (caminhos.base).")
        return 2
    pasta = configuracao.caminho("base")
    arquivos, ignorados = ler_conjunto(pasta)
    impressao = impressao_do_conjunto(arquivos)
    print(f"   {len(arquivos)} arquivos, {sum(len(a.linhas) for a in arquivos.values())} linhas, "
          f"impressão {impressao}" + (f"; fora do bronze (não são CSV): {ignorados}" if ignorados else ""))
    consulta = series.ultima_consulta()
    if consulta is None:
        print("   Nenhuma consulta das séries públicas. Rode antes: uv run python -m carga.series")
        return 2

    print("2. Aplicando o de-para aprovado (no Python, C28)")
    gravado = carregar_aprovado(ambiente, impressao)
    if gravado is None:
        print(f"   Não há de-para aprovado para esta versão da base em {ambiente}. Ele é feito antes, com IA:\n"
              f"   uv run python -m preenchimento {ambiente} --claude-code")
        return 2
    contrato = modulo_contrato.carregar()
    resultado = aplicar(DePara.model_validate(gravado["de_para"]), arquivos, contrato)
    if resultado.erros_de_codigo:
        print("   O código da IA falhou ao rodar; nada sobe:")
        for erro in resultado.erros_de_codigo:
            print(f"   - {erro}")
        return 1
    impressao_do_de_para = prata.impressao_do_de_para(gravado)
    arquivos_da_prata = prata.arquivos(resultado, contrato)
    manifesto_da_prata = prata.manifesto(resultado, contrato, impressao, impressao_do_de_para)
    saem = sum(manifesto_da_prata["tabelas"].values())
    print(f"   de-para {impressao_do_de_para}: {saem} linhas em {len(arquivos_da_prata)} arquivos, "
          f"{len(resultado.quarentena)} na quarentena do de-para")

    print("3. Gerando o bronze e conferindo a prata")
    destino = gerar.escrever(arquivos, impressao)
    print(f"   bronze gerado em {destino.relative_to(gerar.PASTA.parent)}")
    if gerar_prata.DESTINO.read_text(encoding="utf-8") != gerar_prata.gerar(contrato):
        print("   pipeline/prata.sql está velho em relação ao contrato. Rode: uv run python -m pipeline.gerar_prata")
        return 2
    print("   pipeline/prata.sql em dia com o contrato")

    print("4. Conferindo a cota de tabelas do Databricks (antes de criar qualquer tabela)")
    linhas, problemas_da_cota = conferir_cota(ambiente)
    for linha in linhas:
        print(f"   {linha}")
    if problemas_da_cota:
        for problema in problemas_da_cota:
            print(f"   - {problema}")
        if any("não cabe" in p for p in problemas_da_cota) or not argumentos.cota_apertada:
            print("   Parado antes de criar qualquer tabela. Fale com o dono do projeto antes de seguir "
                  "(C19 revista); com pouca folga, e só com o sim dele: --cota-apertada.")
            return 2
        print("   Seguindo com pouca folga (--cota-apertada).")

    print("5. Publicando esquemas, volume e pipeline (databricks bundle deploy)")
    databricks.implantar(ambiente)

    print("6. Subindo para o pouso")
    subiu = pouso.subir_base(ambiente, pasta, arquivos)
    print(f"   base {impressao}: " + ("subiu" if subiu else "já estava no pouso"))
    subiu = pouso.subir_series(ambiente, consulta)
    print(f"   séries {consulta.name}: " + ("subiram" if subiu else "já estavam no pouso"))
    raiz = pouso.subir_prata(ambiente, arquivos_da_prata, manifesto_da_prata)
    print(f"   resultado do de-para em {raiz}")

    print("7. Rodando a pipeline (primeiro só a validação)")
    databricks.rodar(ambiente, so_validar=True)
    databricks.rodar(ambiente)

    print("8. Conferindo o bronze com o que o Python leu")
    problemas = conferir_bronze(ambiente, arquivos, impressao)
    if problemas:
        print(f"   {len(problemas)} diferença(s):")
        for problema in problemas:
            print(f"   - {problema}")
    else:
        print(f"   os {len(arquivos)} arquivos batem: linhas, colunas e células preenchidas")
    expectativas = databricks.expectativas_da_ultima_rodada(ambiente)
    falhas = [e for e in expectativas if e["falharam"]]
    print(f"   expectativas: {len(expectativas)} conferidas, {len(falhas)} com falha")
    for falha in falhas:
        print(f"   - {falha['tabela']}, {falha['expectativa']}: {falha['falharam']} linha(s)")

    print("9. Baixando o ouro e a quarentena para a cópia local")
    marcas = {
        "impressao_da_base_no_bronze": impressao,
        "impressao_do_de_para": impressao_do_de_para,
        "consulta_das_series": consulta.name,
        "manifesto_da_base": json.dumps(pouso.manifesto(arquivos), ensure_ascii=False),
        "manifesto_da_prata": json.dumps(manifesto_da_prata, ensure_ascii=False),
    }
    contagem = ouro_local.baixar(ambiente, marcas, expectativas)
    copia = ouro_local.caminho(ambiente)
    print(f"   {len([t for t in contagem if not t.startswith('_')])} tabelas do ouro, "
          f"{sum(n for t, n in contagem.items() if not t.startswith('_'))} linhas, em "
          f"{copia.relative_to(gerar.PASTA.parent)}")

    print("10. Conferindo o ouro com o que o de-para gerou")
    contas, outras = conferir_prata.conferir(resultado, contrato, copia)
    do_ouro = [p for c in contas for p in c.problemas] + outras
    print(f"   do de-para: {sum(c.do_python for c in contas)}; no ouro: {sum(c.no_ouro for c in contas)}; "
          f"na quarentena: {sum(c.na_quarentena for c in contas)}; repetidas: {sum(c.repetidas for c in contas)}")
    if do_ouro:
        print(f"   {len(do_ouro)} diferença(s):")
        for problema in do_ouro[:50]:
            print(f"   - {problema}")
    else:
        print("   cada linha está no ouro com os mesmos valores, ou na quarentena com o motivo")

    print("11. Relatório de qualidade e perfil da base")
    relatorio = indicadores_dados.escrever(ambiente, copia)
    print(f"   {relatorio.relative_to(gerar.PASTA.parent)}")
    print("   cota depois da rodada (2 vagas por tabela viva do Lakeflow, 1 por apagada na lixeira):")
    for linha in cota_depois(ambiente):
        print(f"   {linha}")
    return 1 if problemas or do_ouro else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ErroNoDatabricks, ErroDeLeitura, gerar.ErroDeGeracao, gerar_prata.ErroDeGeracao, ConfiguracaoInvalida,
            ErroDePreparacao, prata.ErroNaPrata) as erro:
        sys.exit(f"Erro: {erro}")
