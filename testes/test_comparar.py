"""A comparação de duas rodadas (fluxo/comparar.py), sem rede e sem a base: rodadas de mentira, neutras."""

import json

from fluxo import comparar


def rodada(raiz, origem, nome, execucoes):
    """Uma rodada como o rodar.py grava: resumo.json e o arquivo de cada execução."""
    base = raiz if origem == "api" else raiz / origem
    pasta = base / "rodadas" / nome
    pasta.mkdir(parents=True)
    linhas = []
    for pedido, decisao, valor, prazo, marcada in execucoes:
        execucao = f"l_{pedido}_x"
        (base / "l").mkdir(parents=True, exist_ok=True)
        (base / "l" / f"{execucao}.json").write_text(json.dumps(
            {"decisao": {"decisao": decisao, "valor": valor, "prazo_dias": prazo}}), encoding="utf-8")
        linhas.append({"pedido_id": pedido, "execucao": execucao, "estado": "GRAVADO", "decisao": decisao,
                       "por": "x", "custo_usd": 0.1, "chamadas": 1, "revisao": ["juiz"] if marcada else []})
    (pasta / "resumo.json").write_text(json.dumps({"execucoes": linhas}), encoding="utf-8")
    return pasta


def test_compara_decisao_valor_e_prazo_dos_pedidos_em_comum(tmp_path, monkeypatch):
    monkeypatch.setattr(comparar, "RAIZ", tmp_path)
    a = rodada(tmp_path / "saidas", "api", "dev_1", [("p1", "aprovar", "10.00", 30, False),
                                                     ("p2", "recusar", None, None, True),
                                                     ("p3", "aprovar", "5", 20, False)])
    b = rodada(tmp_path / "saidas", "claude_code", "dev_2", [("p1", "aprovar", "10", 30, True),
                                                             ("p2", "mandar para analista", None, None, False),
                                                             ("p4", "aprovar", "1", 1, False)])
    assert comparar.ultima_rodada("dev", "api") == a and comparar.ultima_rodada("dev", "claude_code") == b
    linhas, so_a, so_b = comparar.comparar(comparar.ler_rodada(a), comparar.ler_rodada(b))
    assert [(l["pedido_id"], l["igual"]) for l in linhas] == [("p1", True), ("p2", False)]
    assert (so_a, so_b) == (["p3"], ["p4"])
    texto = comparar.em_texto(linhas, so_a, so_b, "api", "claude_code")
    assert "iguais em 1" in texto and "| p2 | **não** |" in texto and "não / sim" in texto


def test_sem_rodada_de_uma_origem(tmp_path, monkeypatch):
    monkeypatch.setattr(comparar, "RAIZ", tmp_path)
    assert comparar.ultima_rodada("dev", "claude_code") is None
