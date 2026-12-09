"""A exceção da porta B: uma expressão escrita pela IA, quando a lista fechada não serve.

Regra (D26, revista): o preenchedor só escreve código para uma coluna quando
nenhuma operação da lista serve, e precisa provar por que, dizendo quais
operações tentou e por que cada uma falhou. Antes de qualquer coisa:

1. `conferir_expressao`: o Python examina a expressão pela árvore de sintaxe
   (`ast`). É uma expressão de uma linha, que recebe as colunas brutas de uma
   linha por `col("nome da coluna")` e devolve um valor. Só passam operações
   de texto e de conta, uma lista curta de funções e de métodos de texto.
   Ficam de fora: import, abrir arquivo, rede, nomes com "__", laços,
   funções definidas na hora, potência, multiplicação que não seja de
   números, replace() de texto vazio e zfill() de tamanho lido da linha (para
   um texto não crescer até encher a memória).
2. `conferir_prova`: o Python roda de novo, na coluna inteira, cada operação
   que o preenchedor diz ter tentado. Se alguma lê todas as linhas, a prova
   é falsa e o código é recusado: a operação da lista serve.
3. `executar`: a expressão roda num processo Python separado, isolado
   (`python -I`, sem variáveis de ambiente, numa pasta temporária), sem
   nenhuma função embutida além das da lista, e com tempo máximo.

Depois disso, o revisor da base julga o código; aceito, ele é usado e vai
para o registro (registro.py), para ser verificado depois.
"""

import ast
import json
import subprocess
import sys
import tempfile

from motor.contrato import Coluna, Contrato, Tipo
from preenchimento import de_para as dp
from preenchimento.perfil import Perfil

FUNCOES = {"len", "int", "float", "str", "round", "abs", "min", "max", "bool"}
METODOS = {"strip", "lstrip", "rstrip", "lower", "upper", "casefold", "title", "replace", "split",
           "startswith", "endswith", "isdigit", "zfill", "count", "find"}
NOS_PERMITIDOS = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Name,
    ast.Load, ast.Constant, ast.Attribute, ast.Subscript, ast.Slice, ast.Tuple, ast.List,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.USub, ast.UAdd, ast.Not,
    ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    ast.Is, ast.IsNot,
)
TAMANHO_MAXIMO = 500  # caracteres da expressão
MAIOR_NUMERO = 1_000_000  # maior número escrito na expressão
MAIOR_TEXTO = 100  # maior texto escrito na expressão
TEMPO_MAXIMO_S = 20.0  # para a coluna inteira


class TempoEsgotado(Exception):
    """A expressão passou do tempo máximo e foi interrompida."""


def _numerica(no: ast.AST) -> bool:
    """A expressão certamente dá um número (para permitir multiplicar)."""
    if isinstance(no, ast.Constant):
        return isinstance(no.value, (int, float)) and not isinstance(no.value, bool)
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Name):
        return no.func.id in {"int", "float", "round", "abs", "len"}
    if isinstance(no, ast.BinOp):
        return _numerica(no.left) and _numerica(no.right)
    if isinstance(no, ast.UnaryOp):
        return isinstance(no.op, (ast.USub, ast.UAdd)) and _numerica(no.operand)
    return False


def conferir_expressao(codigo: str, colunas: set[str]) -> list[str]:
    """Erros da expressão (vazia: passou). `colunas` são os nomes que `col()` pode pedir."""
    if len(codigo) > TAMANHO_MAXIMO:
        return [f"a expressão tem mais de {TAMANHO_MAXIMO} caracteres"]
    try:
        arvore = ast.parse(codigo, mode="eval")
    except SyntaxError as erro:
        return [f"não é uma expressão Python de uma linha: {erro.msg}"]
    erros: list[str] = []
    chamadas_de_metodo = {id(no.func) for no in ast.walk(arvore)
                          if isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)}
    usa_coluna = False
    for no in ast.walk(arvore):
        if not isinstance(no, NOS_PERMITIDOS):
            erros.append(f"não permitido: {type(no).__name__}")
            continue
        if isinstance(no, ast.Name):
            if no.id not in FUNCOES and no.id != "col":
                erros.append(f"nome não permitido: {no.id}")
        elif isinstance(no, ast.Attribute):
            if id(no) not in chamadas_de_metodo or no.attr not in METODOS:
                erros.append(f"método não permitido: {no.attr}")
        elif isinstance(no, ast.Call):
            if no.keywords:
                erros.append("argumento com nome não é permitido")
            if isinstance(no.func, ast.Name) and no.func.id == "col":
                arg = no.args[0] if len(no.args) == 1 else None
                if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
                    erros.append("col() recebe só o nome de uma coluna, escrito na expressão")
                elif arg.value not in colunas:
                    erros.append(f"col({arg.value!r}): a coluna não está na origem desta coluna")
                else:
                    usa_coluna = True
            elif isinstance(no.func, ast.Attribute) and no.func.attr == "replace":
                primeiro = no.args[0] if no.args else None
                if not (isinstance(primeiro, ast.Constant) and isinstance(primeiro.value, str) and primeiro.value):
                    erros.append("replace() troca um texto escrito na expressão, e não vazio")
            elif isinstance(no.func, ast.Attribute) and no.func.attr == "zfill":
                if not (len(no.args) == 1 and isinstance(no.args[0], ast.Constant)):
                    erros.append("zfill() recebe só um número escrito na expressão")
            elif not isinstance(no.func, (ast.Name, ast.Attribute)):
                erros.append("só se chamam as funções e os métodos da lista")
        elif isinstance(no, ast.Constant):
            v = no.value
            if isinstance(v, bool) or v is None:
                pass
            elif isinstance(v, (int, float)):
                if abs(v) > MAIOR_NUMERO:
                    erros.append(f"número grande demais na expressão: {v}")
            elif isinstance(v, str):
                if len(v) > MAIOR_TEXTO:
                    erros.append("texto grande demais na expressão")
                if "__" in v:
                    erros.append("texto com '__' na expressão")
            else:
                erros.append(f"constante não permitida: {type(v).__name__}")
        elif isinstance(no, ast.BinOp) and isinstance(no.op, (ast.Mult, ast.Mod)):
            if not (_numerica(no.left) and _numerica(no.right)):
                erros.append("multiplicação e resto só entre números (int(), float() ou número escrito)")
    if not usa_coluna:
        erros.append("a expressão não usa nenhuma coluna da linha (col(...)): seria um valor escrito pela IA")
    return sorted(set(erros))


_EXECUTOR = r"""
import json, math, sys
try:
    import resource  # teto de memória do processo, onde o sistema permite
    resource.setrlimit(resource.RLIMIT_AS, (2 ** 31, 2 ** 31))
except Exception:
    pass
dados = json.load(sys.stdin)
codigo = compile(dados["codigo"], "<expressao da IA>", "eval")
funcoes = {"len": len, "int": int, "float": float, "str": str, "round": round,
           "abs": abs, "min": min, "max": max, "bool": bool}
saida = []
for linha in dados["linhas"]:
    ambiente = dict(funcoes)
    ambiente["col"] = lambda nome, _linha=linha: _linha[nome]
    try:
        valor = eval(codigo, {"__builtins__": {}}, ambiente)
        if isinstance(valor, float) and not math.isfinite(valor):
            raise ValueError("número não finito")
        if not (valor is None or isinstance(valor, (str, int, float, bool))):
            raise TypeError("resultado do tipo " + type(valor).__name__)
        saida.append([valor, None])
    except Exception as erro:
        saida.append([None, type(erro).__name__ + ": " + str(erro)[:200]])
json.dump(saida, sys.stdout)
"""


def executar(codigo: str, linhas: list[dict[str, str]], tempo_maximo_s: float = TEMPO_MAXIMO_S
             ) -> list[tuple[object, str | None]]:
    """Roda a expressão em cada linha, num processo separado. (valor, erro) por linha."""
    if not linhas:
        return []
    with tempfile.TemporaryDirectory() as pasta:
        try:
            processo = subprocess.run(
                [sys.executable, "-I", "-c", _EXECUTOR],
                input=json.dumps({"codigo": codigo, "linhas": linhas}),
                capture_output=True, text=True, timeout=tempo_maximo_s, cwd=pasta, env={})
        except subprocess.TimeoutExpired:
            raise TempoEsgotado(f"a expressão passou de {tempo_maximo_s:g} s") from None
    if processo.returncode != 0:
        raise RuntimeError(f"o processo da expressão falhou: {processo.stderr[-500:]}")
    return [(valor, erro) for valor, erro in json.loads(processo.stdout)]


def nomes_da_origem(c: dp.ColunaDePara) -> set[str]:
    return {r.coluna for r in c.origem}


def _origem_das_linhas(c: dp.ColunaDePara, linhas: list[dict[str, str]] | None) -> list[list[str]] | None:
    """Os valores das colunas de origem, linha a linha, quando todas vêm do mesmo arquivo (as linhas dele)."""
    if linhas is None or len({r.arquivo for r in c.origem}) != 1:
        return None
    return [[linha.get(r.coluna, "") for r in c.origem] for linha in linhas]


def _le_como_cnpj(origem: list[list[str]]) -> list[str] | None:
    """ler_cnpj em cada linha com valor; None se alguma não for CNPJ (ou se não há nenhuma)."""
    lidos = []
    for valores in origem:
        if all(not v.strip() for v in valores):
            continue
        try:
            lidos.append(dp.ler_cnpj(valores))
        except dp.ErroDeValor:
            return None
    return lidos or None


def mesmo_que_ler_cnpj(c: dp.ColunaDePara, linhas: list[dict[str, str]] | None) -> bool:
    """O código dá, em todas as linhas com valor, o mesmo que a operação ler_cnpj: então ele não serve."""
    origem = _origem_das_linhas(c, linhas)
    if origem is None or len(c.origem) not in (1, len(dp.PARTES_DO_CNPJ)) or c.codigo is None:
        return False
    com_valor = [v for v in origem if any(x.strip() for x in v)]
    esperados = _le_como_cnpj(com_valor)
    if esperados is None:
        return False
    nomes = [r.coluna for r in c.origem]
    try:
        saidas = executar(c.codigo, [dict(zip(nomes, v)) for v in com_valor])
    except (TempoEsgotado, RuntimeError):
        return False
    return all(erro is None and isinstance(valor, str) and valor.strip() == esperado
               for (valor, erro), esperado in zip(saidas, esperados))


def conferir_prova(c: dp.ColunaDePara, coluna: Coluna, valores: list[str], perfil: Perfil,
                   contrato: Contrato, linhas: list[dict[str, str]] | None = None
                   ) -> tuple[list[str], list[dict]]:
    """Roda de novo cada tentativa na coluna inteira. Devolve (erros, o que o Python viu)."""
    erros, vistas = [], []
    preenchidos = [v for v in valores if v.strip() and v not in c.valores_vazios]
    for t in c.prova:
        visto = {"operacao": t.operacao.value, "por_que_falhou": t.por_que_falhou,
                 "linhas": len(preenchidos), "falhas": None, "verificavel": True}
        if t.operacao not in dp.OPERACOES_DO_TIPO[coluna.tipo] or t.operacao is dp.Operacao.codigo_da_ia:
            # tentativa que nem serve para o tipo não prova nada, mas também não desmente: fica anotada
            visto.update(verificavel=False, nao_se_aplica_ao_tipo=True)
            vistas.append(visto)
            continue
        usados = {p for p in dp.PARAMETROS if getattr(t, p) is not None}
        esperados = dp.PARAMETROS_DA_OPERACAO.get(t.operacao, set())
        if usados != esperados:
            erros.append(f"tentativa {t.operacao.value}: parâmetros {sorted(usados)}, esperados {sorted(esperados)}")
            continue
        if t.operacao in (dp.Operacao.copiar, dp.Operacao.juntar_textos):
            visto["verificavel"] = False  # copiar sempre lê; só o revisor julga se o resultado faz sentido
        elif t.operacao is dp.Operacao.ler_cnpj:
            origem = _origem_das_linhas(c, linhas)
            if origem is None:
                visto["verificavel"] = False
            else:
                lidos = _le_como_cnpj([v for v in origem if any(x.strip() for x in v)])
                visto["falhas"] = 0 if lidos is not None else len(preenchidos)
                if lidos is not None:
                    erros.append("prova falsa: ler_cnpj lê todas as linhas")
        elif t.operacao is dp.Operacao.traduzir:
            # traduzir lê uma coluna só: se o código combina duas ou mais, traduzir não serve
            # (por exemplo, o regime vem de "optou pelo MEI" e "optou pelo Simples" juntos).
            _, todos = dp._valores_listados(perfil, c.origem[0])
            serve = todos and len(c.origem) == 1
            visto["falhas"] = 0 if serve else len(preenchidos)
            if serve:
                erros.append("prova falsa: o perfil lista todos os valores da coluna, e traduzir um a um serve")
        else:
            falhas = 0
            for v in preenchidos:
                try:
                    if t.operacao is dp.Operacao.ler_data:
                        dp.ler_data(v, t.formato_data, coluna.tipo)
                    else:
                        dp.ler_numero(v, t.separador_decimal, t.separador_milhar, t.fator)
                except dp.ErroDeValor:
                    falhas += 1
            visto["falhas"] = falhas
            if falhas == 0 and preenchidos:
                erros.append(f"prova falsa: {t.operacao.value} com esses parâmetros lê todas as linhas")
        vistas.append(visto)
    if not c.prova:
        erros.append("código sem prova: diga quais operações da lista tentou e por que falharam")
    if c.prova and all(v.get("nao_se_aplica_ao_tipo") for v in vistas):
        erros.append(f"a prova não tem nenhuma operação da lista que sirva para o tipo {coluna.tipo.value}")
    return erros, vistas


def como_o_perfil_le(origem: list, perfil: Perfil) -> list[dict]:
    """Para o revisor: como o perfil vê cada coluna de origem do código (vazios, formatos e o
    "lê como" testado em todos os valores). Só nomes e contagens, nunca valor."""
    vistas = []
    for r in origem:
        arquivo = perfil.arquivo(r.arquivo)
        info = arquivo.coluna(r.coluna) if arquivo else None
        if info is None:
            vistas.append({"arquivo": r.arquivo, "coluna": r.coluna, "no_perfil": False})
            continue
        vistas.append({"arquivo": r.arquivo, "coluna": r.coluna, "no_perfil": True, "linhas": arquivo.linhas,
                       "vazios": info.vazios, "formatos": dict(info.formatos), "le_como": list(info.le_como)})
    return vistas


def conferir_codigos(de_para: dp.DePara, arquivos: dict, perfil: Perfil, contrato: Contrato
                     ) -> tuple[list[str], list[dict]]:
    """Confere a expressão e a prova de cada coluna com código. (erros, conferências)."""
    erros, conferencias = [], []
    por_nome = {t.nome: t for t in contrato.tabelas}
    partes_vistas: dict[str, int] = {}
    for parte in de_para.tabelas:
        # A parte de uma tabela (1, 2, ...), na ordem do de-para: o revisor julga cada código pela
        # tabela, pela coluna e pela parte, porque uma tabela pode vir de vários arquivos.
        partes_vistas[parte.tabela] = numero_da_parte = partes_vistas.get(parte.tabela, 0) + 1
        tabela = por_nome.get(parte.tabela)
        if tabela is None or parte.situacao is not dp.SituacaoTabela.vem_da_base:
            continue
        colunas = {c.nome: c for c in tabela.colunas}
        for c in parte.colunas:
            if c.operacao is not dp.Operacao.codigo_da_ia or c.codigo is None or c.coluna not in colunas:
                continue
            onde = f"{parte.tabela}.{c.coluna}"
            nomes = [r.coluna for r in c.origem]
            erros_da_coluna = []
            if len(nomes) != len(set(nomes)):
                erros_da_coluna.append("colunas de origem com o mesmo nome em arquivos diferentes")
            erros_da_coluna += conferir_expressao(c.codigo, set(nomes))
            arquivo = arquivos.get(c.origem[0].arquivo) if c.origem else None
            valores = [linha.get(c.origem[0].coluna, "") for linha in arquivo.linhas] if arquivo else []
            linhas = arquivo.linhas if arquivo else None
            erros_da_prova, vistas = conferir_prova(c, colunas[c.coluna], valores, perfil, contrato, linhas)
            erros_da_coluna += erros_da_prova
            if not erros_da_coluna and colunas[c.coluna].tipo is Tipo.codigo and mesmo_que_ler_cnpj(c, linhas):
                erros_da_coluna.append("o código dá o mesmo que ler_cnpj em todas as linhas: use ler_cnpj")
            erros += [f"{onde}: {e}" for e in erros_da_coluna]
            conferencias.append({"tabela": parte.tabela, "parte": numero_da_parte, "arquivo": parte.arquivo,
                                 "coluna": c.coluna, "codigo": c.codigo,
                                 "prova": [t.model_dump(mode="json") for t in c.prova],
                                 "colunas_de_origem": como_o_perfil_le(c.origem, perfil),
                                 "conferencia_do_python": vistas, "erros": erros_da_coluna})
    return erros, conferencias


__all__ = ["como_o_perfil_le", "conferir_expressao", "conferir_prova", "conferir_codigos", "executar", "TempoEsgotado", "Tipo"]
