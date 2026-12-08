"""Data contract — B3 derivatives market, consideration factors (``GL{yymmdd}.zip``).

B3 publishes **no layout** for this file. The document on the download page ("Mercado de
Derivativos - GTSLiNe - Fatores de Ponderação", valid 23/09/2008 to 24/05/2009) is
``RILPrecOpcoesAjuste.xls``, which describes a different file (``;``-separated, 79 characters, an
option price per stress scenario) and matches none of the real records. The data wins: every
column is **inferred** from live files (2017-2026, up to 10,333 records each) and carries the
``INFERIDO_`` prefix; none is in B3's layout. Evidence per column is in the reader docstring.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_CONSIDERATION_FACTORS = FileContract(
    "Derivatives Market Consideration Factors",
    "derivatives_market_consideration_factors",
    (
        "INFERIDO_DATA_BASE",
        "INFERIDO_CODIGO_FPR",
        "INFERIDO_DATA_VENCIMENTO",
        "INFERIDO_CODIGO_INSTRUMENTO",
        "INFERIDO_TIPO",
        "INFERIDO_CAMPO_48",
        "INFERIDO_PRECO_EXERCICIO",
        "INFERIDO_FATOR_PONDERACAO",
    ),
    (),
    bool_full_column=True,
)
