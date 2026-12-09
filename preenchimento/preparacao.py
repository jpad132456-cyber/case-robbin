"""A preparação do de-para (porta B, D26), uma vez por versão da base.

Passos (plano, 5.7): PERFIL_BRUTO → DE_PARA → CHECAGENS → REVISAO →
(DUVIDA_DO_DONO) → APROVADO. Cada passo fica gravado com o de-para.

1. O Python faz o perfil bruto. Se já existe um de-para aprovado para a mesma
   impressão digital, para ali.
2. O preenchedor devolve o de-para. O Python confere as referências e, se houver
   código da IA, a expressão e a prova. Erro aqui volta ao preenchedor uma vez,
   com a lista de erros; se errar de novo, o dono dos dados escolhe.
3. O Python aplica o de-para a todas as linhas e faz as checagens.
4. O revisor aponta o que está errado e julga cada código da IA. Código aceito
   é usado e vai na hora para o registro; recusado, a coluna vira "não dá".
5. Sem apontamento, sem código recusado e com as checagens certas, o de-para é
   aprovado sozinho. Senão, o dono dos dados escolhe: aprovar, refazer (o
   preenchedor recebe a nota) ou parar. A escolha fica gravada.
6. O resultado vai para lakehouse/<ambiente>/de_para_<impressão>.json (fora do git).

Orçamento: conta "preparacao", chave = a impressão digital da base (US$ 3 e 10
chamadas, D26). Estourou: o dono dos dados escolhe parar ou liberar mais uma
vez o mesmo valor. Sem IA, a base espera (D25): nada é aprovado.
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from agentes import preenchedor_base, revisor_base
from ia.configuracao import RAIZ, abre_em
from ia.porta import Contexto, OrcamentoEstourado, Porta, SemIA
from motor import contrato as modulo_contrato
from motor.contrato import Contrato
from preenchimento import de_para as dp
from preenchimento import registro
from preenchimento.aplicar import Resultado, aplicar
from preenchimento.checagens import Relatorio, checar, quarentena_por_coluna
from preenchimento.codigo_ia import conferir_codigos
from preenchimento.perfil import Perfil, fazer_perfil, forma, identifica, ler_conjunto

CONTA = "preparacao"
LINHAS_NA_AMOSTRA = 5
LINHAS_COM_CODIGO = 2  # por coluna com código da IA, linhas em que as colunas do código têm valor
APROVADO, PARADO, SEM_IA, JA_APROVADO = "aprovado", "parado", "sem_ia", "ja_aprovado"


class ErroDePreparacao(Exception):
    """A preparação não pode começar (pasta da base, ambiente, de-para gravado inválido)."""


class _Parar(Exception):
    def __init__(self, motivo: str, quem: str = "programa"):
        super().__init__(motivo)
        self.motivo = motivo
        self.quem = quem


@dataclass
class Interacao:
    """Como falar com o dono dos dados. No terminal: `terminal()`; nos testes, um roteiro."""

    perguntar: Callable[[str, list[str]], str]
    mostrar: Callable[[str], None]


def terminal() -> Interacao:
    def perguntar(pergunta: str, opcoes: list[str]) -> str:
        while True:
            resposta = input(f"{pergunta} [{' / '.join(opcoes)}] ").strip().lower()
            if resposta in opcoes:
                return resposta
            print(f"Responda com uma destas palavras: {', '.join(opcoes)}.")

    return Interacao(perguntar=perguntar, mostrar=print)


ESPERA_POR_RESPOSTA_S = 5


def por_arquivo(pasta: Path) -> Interacao:
    """O dono dos dados responde por arquivo, quando ninguém está no terminal.

    A pergunta vai para `<pasta>/pergunta.json` (pergunta, opções e hora). O
    programa espera, sem prazo, até aparecer `<pasta>/resposta.txt` com uma das
    opções; apaga os dois e segue. Tudo o que é mostrado sai no terminal, como
    sempre, e fica no registro da preparação.
    """
    pasta.mkdir(parents=True, exist_ok=True)
    pergunta_arq, resposta_arq = pasta / "pergunta.json", pasta / "resposta.txt"

    def perguntar(pergunta: str, opcoes: list[str]) -> str:
        resposta_arq.unlink(missing_ok=True)
        pergunta_arq.write_text(json.dumps({"pergunta": pergunta, "opcoes": opcoes, "hora": _agora()},
                                           ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{pergunta} [{' / '.join(opcoes)}] (esperando {resposta_arq})", flush=True)
        while True:
            if resposta_arq.exists():
                resposta = resposta_arq.read_text(encoding="utf-8").strip().lower()
                resposta_arq.unlink()
                if resposta in opcoes:
                    pergunta_arq.unlink(missing_ok=True)
                    print(f"Resposta: {resposta}", flush=True)
                    return resposta
                print(f"Resposta {resposta!r} fora das opções; esperando outra.", flush=True)
            time.sleep(ESPERA_POR_RESPOSTA_S)

    return Interacao(perguntar=perguntar, mostrar=lambda texto: print(texto, flush=True))


@dataclass
class Desfecho:
    estado: str
    caminho: Path | None
    registro: dict = field(default_factory=dict)


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def pasta_do_lakehouse(ambiente: str) -> Path:
    return RAIZ / "lakehouse" / ambiente


def caminho_do_de_para(pasta_lakehouse: Path, impressao: str) -> Path:
    return pasta_lakehouse / f"de_para_{impressao}.json"


def carregar_aprovado(ambiente: str, impressao: str, pasta_lakehouse: Path | None = None) -> dict | None:
    """O de-para aprovado para essa versão da base, ou None.

    Um de-para feito fora da API (pelo Claude Code) vale só nos ambientes em que
    esse provedor abre: dev e staging (C27 revista). Em prod, só o da API.
    """
    caminho = caminho_do_de_para(pasta_lakehouse or pasta_do_lakehouse(ambiente), impressao)
    if not caminho.exists():
        return None
    gravado = json.loads(caminho.read_text(encoding="utf-8"))
    if gravado.get("estado") != APROVADO:
        return None
    origem = gravado.get("origem")
    if origem != "api" and ambiente not in abre_em(origem):
        raise ErroDePreparacao(
            f"{caminho.name} foi feito fora da API ({origem}); em {ambiente}, só vale o da API")
    return gravado


def pasta_da_base(porta: Porta) -> Path:
    """A pasta do conjunto do ambiente, pela configuração (D8): nunca outra."""
    relativo = porta.config.ambiente.caminhos.base
    if not relativo:
        raise ErroDePreparacao(
            f"config/{porta.config.ambiente.ambiente}.yml não diz a pasta da base (caminhos.base)")
    pasta = (RAIZ / relativo).resolve()
    if not pasta.is_relative_to((RAIZ / "dados").resolve()):
        raise ErroDePreparacao("a base precisa estar dentro de dados/")
    if not pasta.is_dir():
        raise ErroDePreparacao(f"a pasta da base não existe: {relativo}")
    return pasta


def mostrar_inteiras(porta: Porta) -> set[tuple[str, str]]:
    """As colunas que o perfil mostra inteiras, pela configuração do ambiente (D26 revista em 2026-12-08)."""
    return {(c.arquivo, c.coluna) for c in porta.config.ambiente.perfil.mostrar_inteiras}


def montar_amostra(de_para: dp.DePara, resultado: Resultado, n: int = LINHAS_NA_AMOSTRA,
                   perfil: Perfil | None = None) -> list[dict]:
    """Algumas linhas de cada parte: as colunas brutas usadas e o que elas viraram.

    Valor bruto de coluna que o perfil mostra só pelo formato vai também só
    pelo formato (perfil.py): o revisor confere a leitura, não a pessoa.
    """
    def mostrar(arquivo: str | None, coluna: str, valor: str) -> str:
        info = perfil.arquivo(arquivo).coluna(coluna) if perfil and arquivo and perfil.arquivo(arquivo) else None
        if info is not None and info.so_o_formato and identifica(valor):
            return forma(valor)
        return valor

    amostra = []
    partes: dict[str, int] = {}
    for parte in de_para.tabelas:
        partes[parte.tabela] = partes.get(parte.tabela, 0) + 1
        if parte.situacao is not dp.SituacaoTabela.vem_da_base:
            continue
        indice = partes[parte.tabela]
        refs = {f"{r.arquivo}:{r.coluna}" for c in parte.colunas for r in c.origem}
        refs |= {f"{f.coluna.arquivo}:{f.coluna.coluna}" for f in parte.filtros}
        brutas = resultado.brutas.get((parte.tabela, indice), {})
        todas = [s for s in resultado.tabelas.get(parte.tabela, []) if s.parte == indice]
        for s in _escolher_linhas(todas, brutas, parte, n):
            bruto = brutas.get(s.linha, {})
            amostra.append({"tabela": parte.tabela, "parte": indice, "arquivo": parte.arquivo, "linha": s.linha,
                            "bruto": {k: mostrar(*k.split(":", 1), v) for k, v in bruto.items() if k in refs},
                            "formato_interno": s.valores})
    return amostra


def _escolher_linhas(saidas: list, brutas: dict, parte: dp.TabelaDePara, n: int) -> list:
    """As linhas da amostra de uma parte: para cada coluna com código da IA, até LINHAS_COM_CODIGO linhas
    em que todas as colunas de origem do código têm valor (o revisor julga o código no caso que importa,
    não só em linhas vazias); depois as primeiras linhas, até `n`. Na ordem do arquivo."""
    def tem_valor(s, refs) -> bool:
        bruto = brutas.get(s.linha, {})
        return all(bruto.get(ref, "").strip() for ref in refs)

    escolhidas: dict[int, object] = {}  # id da saída → saída (uma linha separada repete o número)
    for c in parte.colunas:
        if c.operacao is not dp.Operacao.codigo_da_ia or not c.origem:
            continue
        refs = [f"{r.arquivo}:{r.coluna}" for r in c.origem]
        faltam = LINHAS_COM_CODIGO - sum(1 for s in escolhidas.values() if tem_valor(s, refs))
        for s in saidas:
            if faltam <= 0:
                break
            if id(s) not in escolhidas and tem_valor(s, refs):
                escolhidas[id(s)] = s
                faltam -= 1
    for s in saidas:
        if len(escolhidas) >= n:
            break
        escolhidas.setdefault(id(s), s)
    return sorted(escolhidas.values(), key=lambda s: s.linha)


def _para_nao_da(de_para: dp.DePara, colunas: set[tuple[str, int, str]], motivo: str) -> dp.DePara:
    """O mesmo de-para, com as colunas dadas (tabela, parte, coluna) como "não dá" (código recusado)."""
    copia = de_para.model_copy(deep=True)
    partes_vistas: dict[str, int] = {}
    for parte in copia.tabelas:
        partes_vistas[parte.tabela] = numero = partes_vistas.get(parte.tabela, 0) + 1
        for i, c in enumerate(parte.colunas):
            if (parte.tabela, numero, c.coluna) in colunas:
                parte.colunas[i] = dp.ColunaDePara(
                    coluna=c.coluna, situacao=dp.SituacaoColuna.nao_da, origem=[], operacao=None,
                    formato_data=None, separador_decimal=None, separador_milhar=None, fator=None,
                    traducao=[], valores_vazios=[], codigo=None, prova=[], somar_so_quando=None,
                    explicacao=motivo)
    return copia


# Os pedaços do de-para, em ordem: um pedido à IA para cada um. Pedidos menores
# respondem mais rápido, e cada pedaço pronto fica salvo no disco: se um falhar,
# os outros não são pedidos de novo. Os dados de pessoas (sócios, telefones,
# contas) ficam num pedaço próprio, perto do fim. Tabela do contrato que não
# estiver aqui vai num pedaço "outras".
PEDACOS = [
    ("cadastro", ["lojistas", "lojistas_atividades", "alteracoes_cadastrais", "pares_gemeos"]),
    ("pedido", ["pedidos", "pedido_produtos", "conversas", "declaracoes"]),
    ("distribuidora", ["compras", "devolucoes", "pagamentos_distribuidora", "renegociacoes", "dependencia"]),
    ("autorizados", ["autorizados_recebiveis", "autorizados_scr", "autorizados_open_finance",
                     "autorizados_notas_fiscais"]),
    ("socios_e_contatos", ["lojistas_telefones", "lojistas_contas", "socios", "empresas_dos_socios"]),
    ("bureau_e_robbin", ["bureau_empresa", "consultas_de_bureau", "bureau_socios", "creditos_robbin",
                         "parcelas_robbin", "limites_robbin"]),
]


def pedacos_do_contrato(contrato: Contrato) -> list[tuple[str, list[str]]]:
    nomes = [t.nome for t in contrato.tabelas]
    pedacos = [(nome, [t for t in tabelas if t in nomes]) for nome, tabelas in PEDACOS]
    pedacos = [(nome, tabelas) for nome, tabelas in pedacos if tabelas]
    resto = [t for t in nomes if not any(t in tabelas for _, tabelas in pedacos)]
    return pedacos + ([("outras", resto)] if resto else [])


def pasta_dos_pedacos(pasta_lakehouse: Path, impressao: str) -> Path:
    return pasta_lakehouse / f"pedacos_{impressao}"


def origem_da_porta(porta: Porta) -> str | None:
    """De onde vêm as respostas do preenchedor nesta porta (api, claude_code, estrutural)."""
    rota = porta.config.rota(porta.config.nivel(preenchedor_base.TAREFA))
    return porta.config.catalogo.provedores[rota[0].provedor].origem if rota else None


def carregar_pecas(pasta: Path, origem: str | None) -> dict[str, dict]:
    """Os pedaços já salvos para esta versão da base, da mesma origem (api não se mistura com claude_code)."""
    pecas = {}
    for arquivo in sorted(pasta.glob("*.json")) if pasta.exists() else []:
        peca = json.loads(arquivo.read_text(encoding="utf-8"))
        if peca.get("origem") == origem:
            pecas[peca["pedaco"]] = peca
    return pecas


def juntar(pecas: list[dict]) -> dp.DePara:
    tabelas, observacoes = [], []
    for peca in pecas:
        parte = dp.DePara.model_validate(peca["de_para"])
        tabelas += parte.tabelas
        if parte.observacoes.strip():
            observacoes.append(f"[{peca['pedaco']}] {parte.observacoes.strip()}")
    return dp.DePara(tabelas=tabelas, observacoes="\n".join(observacoes))


def _ligacoes(pecas: dict[str, dict], contrato: Contrato) -> list[dict]:
    """De onde vêm as chaves das tabelas dos outros pedaços: todos ligam pelo mesmo identificador.

    Vale para os pedaços já feitos nesta execução e para os salvos de antes,
    os que vêm depois na ordem incluídos: um pedaço refeito sozinho precisa dar
    a mesma chave que os outros já usam. Com o código da IA, vai a expressão.
    """
    chaves = {(t.nome, c.nome) for t in contrato.tabelas for c in t.colunas if c.chave}
    saida = []
    for peca in pecas.values():
        for parte in peca["de_para"]["tabelas"]:
            for c in parte["colunas"]:
                if (parte["tabela"], c["coluna"]) in chaves and c["situacao"] == "vem_da_base":
                    saida.append({"tabela": parte["tabela"], "coluna": c["coluna"], "origem": c["origem"],
                                  "operacao": c["operacao"], **({"codigo": c["codigo"]} if c.get("codigo") else {})})
    return saida


def _resumo_das_checagens(relatorio: Relatorio) -> str:
    linhas = ["", "Checagens do Python:"]
    for c in relatorio.checagens:
        linhas.append(f"  [{'ok' if c.passou else 'FALHOU'}] {c.nome}: {c.detalhe}")
        if not c.passou:
            linhas += [f"        {e}" for e in c.exemplos]
    return "\n".join(linhas)


def _nota(relatorio: Relatorio | None, revisao: "revisor_base.RevisaoDaBase | None", erros: list[str]) -> str:
    linhas = []
    if erros:
        linhas.append("O Python recusou a resposta anterior por estes erros:")
        linhas += [f"- {e}" for e in erros]
    if relatorio is not None:
        for c in relatorio.falhas():
            linhas.append(f"Checagem que falhou, {c.nome}: {c.detalhe}")
            linhas += [f"  - {e}" for e in c.exemplos]
    if revisao is not None:
        for a in revisao.apontamentos:
            onde = f"{a.tabela}.{a.coluna}" if a.coluna else a.tabela
            linhas.append(f"Revisor ({a.gravidade.value}), {onde}: {a.problema} Sugestão: {a.sugestao}")
        for v in revisao.codigos:
            if not v.aceito:
                linhas.append(f"Revisor recusou o código de {v.tabela}.{v.coluna} (parte {v.parte}): {v.motivo}")
    return "\n".join(linhas)


def ultima_revisao(registro_gravado: dict) -> dict | None:
    """A última revisão de um registro da preparação (aprovado ou parado), como foi gravada."""
    rodadas = [r["revisor"]["revisao"] for r in registro_gravado.get("rodadas", []) if "revisor" in r]
    return rodadas[-1] if rodadas else None


def nota_de_revisoes_anteriores(revisoes: list[dict], tabelas: list[str]) -> str | None:
    """A nota das revisões de antes sobre as tabelas de um pedaço: os apontamentos e os códigos recusados.

    Serve para pedir de novo um pedaço que já foi revisado: sem ela, o preenchedor não sabe o que o
    revisor recusou e pode repetir o erro. Vai como nota, igual à do "refazer"."""
    blocos = []
    for bruta in revisoes:  # lida como foi gravada: as revisões antigas não têm a parte do código
        for a in bruta.get("apontamentos", []):
            if a.get("tabela") in tabelas:
                onde = f"{a['tabela']}.{a['coluna']}" if a.get("coluna") else a["tabela"]
                blocos.append(f"Revisor ({a['gravidade']}), {onde}: {a['problema']} Sugestão: {a['sugestao']}")
        for v in bruta.get("codigos", []):
            if v.get("tabela") in tabelas and not v.get("aceito"):
                parte = f" (parte {v['parte']})" if v.get("parte") else ""
                blocos.append(f"Revisor recusou o código de {v['tabela']}.{v['coluna']}{parte}: {v['motivo']}")
    if not blocos:
        return None
    return ("Nota de uma revisão anterior deste pedaço (o de-para pode ter mudado depois; corrija o que ainda "
            "valer):\n" + "\n".join(blocos))


def _resumo(relatorio: Relatorio, revisao, recusados: set) -> str:
    linhas = ["", "Checagens do Python:"]
    for c in relatorio.checagens:
        linhas.append(f"  [{'ok' if c.passou else 'FALHOU'}] {c.nome}: {c.detalhe}")
        if not c.passou:
            linhas += [f"        {e}" for e in c.exemplos]
    linhas.append("Apontamentos do revisor:" if revisao.apontamentos else "O revisor não apontou nada.")
    for a in revisao.apontamentos:
        onde = f"{a.tabela}.{a.coluna}" if a.coluna else a.tabela
        linhas.append(f"  ({a.gravidade.value}) {onde}: {a.problema}")
        linhas.append(f"        sugestão: {a.sugestao}")
    for tabela, parte, coluna in sorted(recusados):
        linhas.append(f"  Código da IA recusado em {tabela}.{coluna} (parte {parte}): a coluna fica como 'não dá'.")
    linhas.append(f"Resumo do revisor: {revisao.resumo}")
    return "\n".join(linhas)


def preparar_de_para(ambiente: str, porta: Porta, interacao: Interacao, pasta: Path | None = None,
                     contrato: Contrato | None = None, pasta_lakehouse: Path | None = None,
                     arquivo_do_registro: Path = registro.ARQUIVO, ate_o_pedaco: int | None = None,
                     so_o_pedaco: int | None = None, revisar_so_o_pedaco: int | None = None,
                     revisoes_anteriores: list[dict] | None = None) -> Desfecho:
    """Prepara o de-para. Com `ate_o_pedaco`, pede só os pedaços até esse número e para (salvos).
    Com `so_o_pedaco`, pede só esse pedaço (os outros prontos entram para as ligações; os que
    faltam não são pedidos) e para: serve para pedir dois pedaços ao mesmo tempo, em dois terminais.
    Com `revisar_so_o_pedaco`, o revisor recebe o de-para e a amostra só das tabelas desse pedaço
    (os outros já foram revisados), e os códigos da IA de todos: nenhum código é usado sem veredito.
    Com `revisoes_anteriores` (revisões gravadas antes), o pedaço que for pedido por não estar salvo
    leva a nota delas sobre as tabelas dele."""
    contrato = contrato or modulo_contrato.carregar()
    # A lista de colunas que o perfil mostra inteiras e as orientações do dono dos dados são da base
    # do ambiente: com outra pasta, não valem.
    inteiras = mostrar_inteiras(porta) if pasta is None else set()
    orientacoes = list(porta.config.ambiente.orientacoes_da_base) if pasta is None else []
    pasta = pasta or pasta_da_base(porta)
    pasta_lakehouse = pasta_lakehouse or pasta_do_lakehouse(ambiente)
    passos = [{"estado": "PERFIL_BRUTO", "hora": _agora()}]
    arquivos, ignorados = ler_conjunto(pasta)
    perfil = fazer_perfil(arquivos, ignorados, inteiras)
    destino = caminho_do_de_para(pasta_lakehouse, perfil.impressao)
    ja = carregar_aprovado(ambiente, perfil.impressao, pasta_lakehouse)
    if ja is not None:
        interacao.mostrar(f"Já existe um de-para aprovado para esta versão da base ({destino.name}).")
        return Desfecho(JA_APROVADO, destino, ja)
    interacao.mostrar(f"Perfil bruto: {len(perfil.arquivos)} arquivos, versão da base {perfil.impressao}.")

    def contexto(estado: str, autor: str | None = None) -> Contexto:
        return Contexto(conta=CONTA, chave=perfil.impressao, estado=estado, modelo_do_autor=autor)

    def chamar(funcao):
        while True:
            try:
                return funcao()
            except OrcamentoEstourado as erro:
                escolha = interacao.perguntar(
                    f"O orçamento da preparação acabou ({erro.motivo}). Liberar mais uma vez o mesmo valor?",
                    ["liberar", "parar"])
                if escolha != "liberar":
                    raise _Parar("orçamento da preparação estourado") from None
                porta.orcamento.liberar_mais(CONTA, perfil.impressao)

    registro_final: dict = {
        "ambiente": ambiente, "impressao_da_base": perfil.impressao, "pasta": str(pasta.relative_to(RAIZ))
        if pasta.is_relative_to(RAIZ) else str(pasta), "perfil": perfil.model_dump(mode="json"),
        "rodadas": [], "passos": passos, "codigos_registrados": [], "orientacoes_do_dono": orientacoes,
    }

    def gravar(estado: str, escolha: dict) -> Desfecho:
        registro_final.update({"estado": estado, "escolha": escolha, "gravado_em": _agora()})
        passos.append({"estado": "APROVADO" if estado == APROVADO else "PARADO", "hora": _agora()})
        pasta_lakehouse.mkdir(parents=True, exist_ok=True)
        caminho = destino if estado == APROVADO else pasta_lakehouse / f"de_para_{perfil.impressao}_{estado}.json"
        caminho.write_text(json.dumps(registro_final, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        porta.gravar_orcamento(contexto("GRAVADO"))
        return Desfecho(estado, caminho, registro_final)

    pedacos = pedacos_do_contrato(contrato)
    for numero in (ate_o_pedaco, so_o_pedaco, revisar_so_o_pedaco):
        if numero is not None and not 1 <= numero <= len(pedacos):
            raise ErroDePreparacao(f"não existe o pedaço {numero}: são {len(pedacos)}")
    pasta_pecas = pasta_dos_pedacos(pasta_lakehouse, perfil.impressao)
    origem = origem_da_porta(porta)
    pecas: dict[str, dict] = {}

    salvas: dict[str, dict] = {}  # os pedaços salvos de antes (a cada volta, lidos de novo)

    def pedir_pedaco(numero: int, nome: str, tabelas: list[str], nota: str | None) -> dict:
        """Um pedaço do de-para: pede, confere e salva no disco assim que passa."""
        ja_corrigiu = False
        while True:
            interacao.mostrar(f"Pedaço {numero} de {len(pedacos)}, {nome} ({', '.join(tabelas)}): pedindo ao "
                              "preenchedor (o terminal fica parado enquanto a IA responde)...")
            ligacoes = _ligacoes({n: p for n, p in {**salvas, **pecas}.items() if n != nome}, contrato)
            resposta = chamar(lambda: preenchedor_base.pedir(
                porta, contrato, perfil, contexto("DE_PARA"), nota, tabelas, ligacoes, orientacoes))
            if resposta.origem == "estrutural":
                raise _Parar("o provedor simulado nunca aprova um de-para (C26)")
            de_para = resposta.objeto
            erros = dp.conferir_referencias(de_para, perfil, contrato, tabelas)
            if not erros:
                erros += conferir_codigos(de_para, arquivos, perfil, contrato)[0]
            registro_final["rodadas"].append({
                "pedaco": nome, "de_para": de_para.model_dump(mode="json"), "erros_do_python": erros,
                "preenchedor": {"provedor": resposta.provedor, "modelo": resposta.modelo, "origem": resposta.origem,
                                "custo_usd": resposta.custo_usd, "chamadas": resposta.chamadas}})
            if not erros:
                peca = {"pedaco": nome, "tabelas": tabelas, "de_para": de_para.model_dump(mode="json"),
                        "modelo": resposta.modelo, "provedor": resposta.provedor, "origem": resposta.origem,
                        "custo_usd": resposta.custo_usd, "gravado_em": _agora()}
                # Aplica este pedaço (com os já prontos, para as ligações) e confere só as tabelas dele,
                # antes de salvar: um pedaço que manda quase tudo para a quarentena não segue calado.
                interacao.mostrar(f"  Referências certas. Aplicando o pedaço {nome} a todas as linhas...")
                juntos = juntar([p for n, p in pecas.items() if n != nome] + [peca])
                aplicado = aplicar(juntos, arquivos, contrato)
                relatorio = checar(juntos, aplicado, contrato, [], tabelas)
                por_coluna = quarentena_por_coluna(aplicado, tabelas)
                peca["checagens"] = relatorio.model_dump(mode="json")
                registro_final["rodadas"][-1]["checagens"] = peca["checagens"]
                interacao.mostrar(_resumo_das_checagens(relatorio) + (
                    "\nQuarentena por coluna:\n" + "\n".join(f"  {linha}" for linha in por_coluna)
                    if por_coluna else ""))
                if not relatorio.passou:
                    passos.append({"estado": "DUVIDA_DO_DONO", "hora": _agora()})
                    escolha = interacao.perguntar(
                        f"As checagens do pedaço {nome} falharam. Refazer com a nota das checagens (uma chamada), "
                        "seguir assim (o pedaço fica salvo e a revisão vê as falhas), ou parar?",
                        ["refazer", "seguir", "parar"])
                    if escolha == "parar":
                        raise _Parar(f"as checagens do pedaço {nome} falharam", quem="dono dos dados")
                    if escolha == "refazer":
                        ja_corrigiu = True
                        nota = _nota(relatorio, None, []) + (
                            "\nQuarentena por coluna (tabela.coluna: linhas, motivo):\n"
                            + "\n".join(f"- {linha}" for linha in por_coluna) if por_coluna else "")
                        continue
                pasta_pecas.mkdir(parents=True, exist_ok=True)
                (pasta_pecas / f"{nome}.json").write_text(json.dumps(peca, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
                interacao.mostrar(f"  Pedaço {nome} pronto e salvo ({resposta.modelo}).")
                return peca
            if not ja_corrigiu:
                interacao.mostrar(f"  O Python achou {len(erros)} erro(s) no pedaço {nome}; o preenchedor tenta de novo:\n"
                                  + "\n".join(f"    - {e}" for e in erros))
                ja_corrigiu, nota = True, _nota(None, None, erros)
                continue
            interacao.mostrar(f"O pedaço {nome} tem referências que não existem:\n"
                              + "\n".join(f"  - {e}" for e in erros))
            passos.append({"estado": "DUVIDA_DO_DONO", "hora": _agora()})
            escolha = interacao.perguntar("Pedir ao preenchedor para refazer este pedaço, ou parar?",
                                          ["refazer", "parar"])
            if escolha == "parar":
                raise _Parar(f"o pedaço {nome} ficou com referências que não existem", quem="dono dos dados")
            # depois do "refazer" do dono, uma chamada só: se errar de novo, volta a ele (sem nova tentativa sozinha)
            ja_corrigiu, nota = True, _nota(None, None, erros)

    refazer: dict[str, str | None] = {nome: None for nome, _ in pedacos}  # pedaço → nota (None: sem nota)
    try:
        while True:
            passos.append({"estado": "DE_PARA", "hora": _agora()})
            salvas.clear()
            salvas.update(carregar_pecas(pasta_pecas, origem))
            for numero, (nome, tabelas) in enumerate(pedacos, start=1):
                if ate_o_pedaco is not None and numero > ate_o_pedaco:
                    raise _Parar(f"parado depois do pedaço {ate_o_pedaco} de {len(pedacos)}, como pedido; "
                                 "os prontos ficam salvos", quem="dono dos dados")
                if so_o_pedaco is not None and numero != so_o_pedaco:
                    if nome in salvas:  # pronto: entra só para as ligações e a aplicação do pedaço pedido
                        pecas[nome] = salvas[nome]
                    continue
                if nome in refazer and (refazer[nome] is not None or nome not in salvas):
                    nota = refazer[nome]
                    if nota is None and revisoes_anteriores:
                        nota = nota_de_revisoes_anteriores(revisoes_anteriores, tabelas)
                    pecas[nome] = pedir_pedaco(numero, nome, tabelas, nota)
                elif nome in salvas:
                    pecas[nome] = salvas[nome]
                    interacao.mostrar(f"Pedaço {numero} de {len(pedacos)}, {nome}: já feito antes, reaproveitado "
                                      f"({salvas[nome]['modelo']}, {salvas[nome]['gravado_em'][:16]}).")
                if so_o_pedaco is not None:
                    raise _Parar(f"parado depois do pedaço {so_o_pedaco} de {len(pedacos)}, o único pedido; "
                                 "os prontos ficam salvos", quem="dono dos dados")
            refazer = {}
            de_para = juntar([pecas[nome] for nome, _ in pedacos])
            modelos = sorted({pecas[nome]["modelo"] for nome, _ in pedacos})
            modelo_do_autor = modelos[0]
            registro_final["origem"] = origem
            erros = dp.conferir_referencias(de_para, perfil, contrato)
            conferencias = []
            if not erros:
                erros_de_codigo, conferencias = conferir_codigos(de_para, arquivos, perfil, contrato)
                erros += erros_de_codigo
            if erros:
                interacao.mostrar("Os pedaços juntos têm erros:\n" + "\n".join(f"  - {e}" for e in erros))
                raise _Parar("os pedaços juntos têm erros de referência")

            passos.append({"estado": "CHECAGENS", "hora": _agora()})
            resultado = aplicar(de_para, arquivos, contrato)
            relatorio = checar(de_para, resultado, contrato, [])
            amostra = montar_amostra(de_para, resultado, perfil=perfil)
            registro_final.update({"de_para": de_para.model_dump(mode="json"),
                                   "checagens": relatorio.model_dump(mode="json"),
                                   "contagens": [c.__dict__ for c in resultado.contagens]})

            revisores = [p.modelo for p in porta.config.rota(porta.config.nivel(revisor_base.TAREFA))]
            if not [m for m in revisores if m not in modelos]:
                interacao.mostrar(_resumo_das_checagens(relatorio))
                raise _Parar("a revisão espera: nesta execução não há revisor de outro modelo que o preenchedor "
                             f"({', '.join(modelos)}; D26). Os pedaços ficam salvos e não são pedidos de novo")

            passos.append({"estado": "REVISAO", "hora": _agora()})
            de_para_revisado, amostra_revisada, escopo = de_para, amostra, None
            if revisar_so_o_pedaco is not None:
                nome_revisado, tabelas_revisadas = pedacos[revisar_so_o_pedaco - 1]
                so = set(tabelas_revisadas)
                com_codigo_fora = {c["tabela"] for c in conferencias} - so
                de_para_revisado = dp.DePara(tabelas=[t for t in de_para.tabelas if t.tabela in so],
                                             observacoes=de_para.observacoes)
                amostra_revisada = [a for a in amostra if a["tabela"] in so | com_codigo_fora]
                escopo = (f"Só o pedaço {revisar_so_o_pedaco} ({nome_revisado}): as tabelas "
                          f"{', '.join(tabelas_revisadas)}. As outras já foram revisadas. Os códigos da IA são de "
                          "todos os pedaços; a amostra traz também as tabelas deles.")
                registro_final["revisao_so_do_pedaco"] = nome_revisado
                interacao.mostrar(f"De-para aplicado e conferido. Pedindo a revisão só do pedaço {revisar_so_o_pedaco} "
                                  f"({nome_revisado}) e dos códigos da IA (outro modelo; pode levar vários minutos)...")
            else:
                interacao.mostrar("De-para aplicado e conferido. Pedindo a revisão (outro modelo; pode levar vários "
                                  "minutos)...")
            resposta_do_revisor = chamar(lambda: revisor_base.pedir(
                porta, contrato, de_para_revisado, relatorio, amostra_revisada, conferencias,
                contexto("REVISAO", modelo_do_autor), orientacoes, escopo))
            revisao = resposta_do_revisor.objeto
            registro_final["rodadas"].append({
                "revisor": {"provedor": resposta_do_revisor.provedor, "modelo": resposta_do_revisor.modelo,
                            "mesmo_modelo_do_autor": resposta_do_revisor.mesmo_modelo_do_autor,
                            "custo_usd": resposta_do_revisor.custo_usd,
                            "revisao": revisao.model_dump(mode="json")}})

            # Cada código é julgado pela tabela, pela parte e pela coluna: numa tabela que vem de
            # vários arquivos, o veredito de uma parte não vale para as outras.
            com_codigo = {(c["tabela"], c["parte"], c["coluna"]) for c in conferencias}
            vereditos = {(v.tabela, v.parte, v.coluna): v for v in revisao.codigos}
            aceitos = {k for k in com_codigo if k in vereditos and vereditos[k].aceito}
            recusados = com_codigo - aceitos
            for c in conferencias:
                chave = (c["tabela"], c["parte"], c["coluna"])
                if chave not in aceitos:
                    continue
                numero = registro.gravar(
                    ambiente, perfil.impressao, c["tabela"], c["coluna"], c["codigo"], c["prova"],
                    c["conferencia_do_python"], vereditos[chave].model_dump(mode="json"),
                    relatorio.model_dump(mode="json")["checagens"],
                    [a for a in amostra if a["tabela"] == c["tabela"]], modelo_do_autor,
                    resposta_do_revisor.modelo, origem, arquivo_do_registro)
                registro_final["codigos_registrados"].append(numero)
                interacao.mostrar(f"Código da IA aceito pelo revisor em {c['tabela']}.{c['coluna']} (parte {c['parte']}): "
                                  f"registrado (caso #{numero}, a verificar).")
            if recusados:
                de_para = _para_nao_da(de_para, recusados, "código da IA recusado pelo revisor")
                resultado = aplicar(de_para, arquivos, contrato)
                relatorio = checar(de_para, resultado, contrato, [])
            registro_final.update({"de_para": de_para.model_dump(mode="json"),
                                   "checagens": relatorio.model_dump(mode="json"),
                                   "contagens": [c.__dict__ for c in resultado.contagens],
                                   "modelos": {"preenchedor": modelos,
                                               "revisor": resposta_do_revisor.modelo,
                                               "revisor_do_mesmo_modelo": resposta_do_revisor.mesmo_modelo_do_autor}})

            if relatorio.passou and not revisao.apontamentos and not recusados:
                interacao.mostrar("Checagens certas e nenhum apontamento do revisor: de-para aprovado.")
                return gravar(APROVADO, {"quem": "automática", "opcao": "aprovar", "hora": _agora()})

            interacao.mostrar(_resumo(relatorio, revisao, recusados))
            passos.append({"estado": "DUVIDA_DO_DONO", "hora": _agora()})
            escolha = interacao.perguntar(
                "Aprovar este de-para, pedir ao preenchedor para refazer com a nota do revisor, ou parar?",
                ["aprovar", "refazer", "parar"])
            if escolha == "aprovar":
                return gravar(APROVADO, {"quem": "dono dos dados", "opcao": "aprovar", "hora": _agora()})
            if escolha == "parar":
                return gravar(PARADO, {"quem": "dono dos dados", "opcao": "parar", "hora": _agora()})
            nota = _nota(relatorio, revisao, [])
            apontadas = {a.tabela for a in revisao.apontamentos} | {v.tabela for v in revisao.codigos if not v.aceito}
            refazer = {nome: nota for nome, tabelas in pedacos if apontadas & set(tabelas)} or {
                nome: nota for nome, _ in pedacos}
    except _Parar as parada:
        interacao.mostrar(f"Preparação parada: {parada.motivo}.")
        return gravar(PARADO, {"quem": parada.quem, "opcao": "parar", "motivo": parada.motivo, "hora": _agora()})
    except SemIA as erro:
        interacao.mostrar(f"Sem IA: a base espera até um provedor voltar (D25). {erro}")
        porta.gravar_orcamento(contexto("AGUARDANDO_IA"))
        return Desfecho(SEM_IA, None, registro_final)
