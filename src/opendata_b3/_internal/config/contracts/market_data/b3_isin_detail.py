"""Data contract — B3 ISIN detail (``isinProxy/IsinCall/GetDetail``).

One row per ISIN; columns are the source's JSON keys in upper-snake, a nested object prefixing its
own. Only the keys every kind of security carried are required (measured live on 2026-12-26 over
815 ISINs); the others depend on the security.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


B3_ISIN_DETAIL = FileContract(
    "B3 ISIN Detail",
    "b3_isin_detail",
    (
        "ISIN",
        "CFI",
        "FISN",
        "EMISSOR_ID",
        "EMISSOR_CODIGO",
        "EMISSOR_DESCRICAO_RAZAO_SOCIAL",
        "EMISSOR_NOME_RESUMIDO",
        "EMISSOR_CNPJ",
        "EMISSOR_SITUACAO_ATIVA",
        "SIGLA_CODIGO",
        "SIGLA_DESCRICAO_PT",
        "SIGLA_DESCRICAO_EN",
        "SIGLA_CATEGORIA_CODIGO",
        "SIGLA_CATEGORIA_DESCRICAO_PT",
        "SIGLA_CATEGORIA_DESCRICAO_EN",
        "ESPECIE_CODIGO",
        "ESPECIE_DESCRICAO_PT",
        "ESPECIE_DESCRICAO_EN",
        "MOEDA",
        "SITUACAO_ATIVA",
        "FORMA",
        "DESCRICAO_PT",
        "DESCRICAO_EN",
        "PATROCINADO",
    ),
    (),
)
