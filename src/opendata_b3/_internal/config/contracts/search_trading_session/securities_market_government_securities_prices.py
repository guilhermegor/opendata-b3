"""Data contract — B3 securities market, government securities prices (``PU{yymmdd}.ex_``).

Layout document: B3's ``PUWEB.xls`` ("Layout Mercado de Títulos Públicos - Preços Referenciais
para Títulos Públicos", valid from 15.12.2003, linked from "Layout dos arquivos"). Each column is
the UPPER_SNAKE form of the document's own field label, in file order:

- ``TIPO_DE_REGISTRO`` - Tipo de registro (fixed ``02``)
- ``CODIGO_DO_TITULO`` - Código do título
- ``DESCRICAO_DO_TITULO`` - Descrição do título
- ``DATA_DE_EMISSAO_DO_TITULO`` - Data de emissão do título
- ``DATA_DE_VENCIMENTO_DO_TITULO`` - Data de vencimento do título
- ``VALOR_DE_MERCADO_EM_PU`` - Valor de mercado em PU
- ``VALOR_DO_PU_EM_CENARIO_DE_ESTRESSE`` - Valor do PU em cenário de estresse
- ``VALOR_DE_MERCADO_EM_PU_PARA_D_MAIS_1`` - Valor de mercado em PU para D+1

A live ``PU261208`` (218 records) matched the document on field order and meaning. The file is
``;``-delimited (the document's start/end positions are inconsistent and describe no real
fixed-width layout), and carries one header record (``01;aaaammdd;PUWEB.TXT``) that the reader
validates and drops. No column is entirely null.

This is a **full-column** contract: the file carries exactly these fields.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


SECURITIES_MARKET_GOVERNMENT_SECURITIES_PRICES = FileContract(
    "Securities Market Government Securities Prices",
    "securities_market_government_securities_prices",
    (
        "TIPO_DE_REGISTRO",
        "CODIGO_DO_TITULO",
        "DESCRICAO_DO_TITULO",
        "DATA_DE_EMISSAO_DO_TITULO",
        "DATA_DE_VENCIMENTO_DO_TITULO",
        "VALOR_DE_MERCADO_EM_PU",
        "VALOR_DO_PU_EM_CENARIO_DE_ESTRESSE",
        "VALOR_DE_MERCADO_EM_PU_PARA_D_MAIS_1",
    ),
    (),
    bool_full_column=True,
)
