"""Data contract — B3 monthly trading summary by company and market (legacy BM&FBovespa page).

Page: ``bvmf.bmfbovespa.com.br/sig/FormConsultaNegociacoes.asp`` (*Resumo Mensal de
Negociação*). B3 publishes no layout document; the page's own labels are the contract, captured
live on 2026-12-26: ``Mercado``, ``Negociações`` and ``Volume (R$)``, the last two once for the
month and once for the 12 months ending in it (the ``_12M`` columns; approved by the owner).
The ``INFERIDO_`` columns are no column of the page: the table a row came from, the requested
company code and the requested month. A **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


B3_MONTHLY_TRADING_SUMMARY = FileContract(
    "B3 monthly trading summary",
    "b3_monthly_trading_summary",
    (
        "INFERIDO_TABELA",
        "INFERIDO_CODIGO_DA_EMPRESA",
        "INFERIDO_MES_DE_REFERENCIA",
        "MERCADO",
        "NEGOCIACOES",
        "VOLUME_R",
        "NEGOCIACOES_12M",
        "VOLUME_R_12M",
    ),
    (),
    bool_full_column=True,
)
