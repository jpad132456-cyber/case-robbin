"""Carga no Databricks (fase 5): do computador ao pouso, e do ouro à cópia local.

- databricks.py: a única ponte com o Databricks (SDK e CLI, C23).
- pouso.py: sobe a base como chegou e o manifesto dela; sobe as séries públicas.
- series.py: busca as séries públicas do momento da economia na fonte oficial (D16q).
- ouro_local.py: baixa o ouro para lakehouse/<ambiente>/ouro.sqlite (C24, D4).

Quem junta tudo é o preparar.py, na raiz.
"""
