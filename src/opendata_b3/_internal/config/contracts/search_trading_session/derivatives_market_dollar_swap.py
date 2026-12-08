"""Data contract — B3 derivatives market, dollar swap mark to market (``MM{yymmdd}.ex_``).

Pinned to B3's layout document ``Market.xls`` ("Mercado de Derivativos - Swap Cambial - Mark to
Market", ref. ``PS/RP/E025/0199``, linked from "Layout dos arquivos"): a fixed-width text file of
113 characters per record, no header. Column names are the document's own Portuguese field labels
in ``UPPER_SNAKE_CASE``, without accents. The 15 fields of the document become 14 columns — the
sign field (``Sinal da taxa de mercado``) is folded into the signed ``TAXA_DE_MERCADO``.

Checked against real files of 2008, 2010, 2012, 2017, 2020, 2023, 2025 and 2026: every record is
113 characters wide, every field sits at the documented positions, and no column is entirely null.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_DOLLAR_SWAP = FileContract(
    "Derivatives Market Dollar Swap",
    "derivatives_market_dollar_swap",
    (
        "IDENTIFICACAO_DA_TRANSACAO",
        "COMPLEMENTO_DA_TRANSACAO",
        "TIPO_DE_REGISTRO",
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "REFERENCIA",
        "CODIGO_DO_PRODUTO",
        "SERIE",
        "INDICADOR_DE_AJUSTE_PERIODICO",
        "DATA_DE_VENCIMENTO",
        "PRAZO_EM_DIAS_CORRIDOS",
        "TAXA_DE_MERCADO",
        "FATOR_DE_DESCONTO",
        "VALOR_DE_MERCADO",
        "FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA",
    ),
    (),
    bool_full_column=True,
)
