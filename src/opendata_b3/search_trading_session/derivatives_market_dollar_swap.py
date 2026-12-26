"""B3 derivatives market — dollar swap mark to market (``MM{yymmdd}.ex_``).

One record per dollar swap series (``SCS`` + maturity code), fixed-width (113 characters), laid
out as in B3's ``Market.xls`` document. ``TAXA_DE_MERCADO`` is the document's signed field with 7
implied decimals, ``FATOR_DE_DESCONTO`` and ``FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA`` have 15
and ``VALOR_DE_MERCADO`` has 7, all as exact :class:`~decimal.Decimal`. The Daily Bulletin
table ``DerivativesMtM`` carries the same figures with three fields fewer.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_dollar_swap import (  # noqa: E501
    DERIVATIVES_MARKET_DOLLAR_SWAP,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class DerivativesMarketDollarSwapReader(_BasePregaoFixedWidthReader):
    """Reader for the dollar swap mark-to-market file of a trading session."""

    str_source_key = "derivatives_market_dollar_swap"
    cls_contract = DERIVATIVES_MARKET_DOLLAR_SWAP
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 6),
        ("COMPLEMENTO_DA_TRANSACAO", 7, 9),
        ("TIPO_DE_REGISTRO", 10, 11),
        ("DATA_DE_GERACAO_DO_ARQUIVO", 12, 19),
        ("REFERENCIA", 20, 25),
        ("CODIGO_DO_PRODUTO", 26, 28),
        ("SERIE", 29, 32),
        ("INDICADOR_DE_AJUSTE_PERIODICO", 33, 33),
        ("DATA_DE_VENCIMENTO", 34, 41),
        ("PRAZO_EM_DIAS_CORRIDOS", 42, 46),
        ("SINAL_DA_TAXA_DE_MERCADO", 47, 47),
        ("TAXA_DE_MERCADO", 48, 59),
        ("FATOR_DE_DESCONTO", 60, 75),
        ("VALOR_DE_MERCADO", 76, 97),
        ("FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA", 98, 113),
    )
    dict_implied_decimals = {  # noqa: RUF012
        "TAXA_DE_MERCADO": 7,
        "FATOR_DE_DESCONTO": 15,
        "VALOR_DE_MERCADO": 7,
        "FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA": 15,
    }
    dict_signs = {"TAXA_DE_MERCADO": "SINAL_DA_TAXA_DE_MERCADO"}  # noqa: RUF012
    dict_dtypes = {  # noqa: RUF012
        "IDENTIFICACAO_DA_TRANSACAO": "string",
        "COMPLEMENTO_DA_TRANSACAO": "string",
        "TIPO_DE_REGISTRO": "string",
        "REFERENCIA": "string",
        "CODIGO_DO_PRODUTO": "string",
        "SERIE": "string",
        "INDICADOR_DE_AJUSTE_PERIODICO": "string",
        "PRAZO_EM_DIAS_CORRIDOS": "Int64",
    }
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO", "DATA_DE_VENCIMENTO")
    list_decimal_cols = (
        "TAXA_DE_MERCADO",
        "FATOR_DE_DESCONTO",
        "VALOR_DE_MERCADO",
        "FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=MM{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=MM{self.date_ref:%y%m%d}.ex_"
