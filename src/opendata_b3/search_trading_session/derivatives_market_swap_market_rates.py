"""B3 derivatives market — swap market rates (``TS{yymmdd}.ex_``).

One record per curve vertex, fixed-width (72 characters), laid out as in B3's ``TaxaSwap.xls``
document. ``TAXA_TEORICA`` is the document's signed field with 7 implied decimals, as an
exact :class:`~decimal.Decimal`; ``CODIGO_DO_VERTICE`` keeps its zero padding as text.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_swap_market_rates import (  # noqa: E501
    DERIVATIVES_MARKET_SWAP_MARKET_RATES,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class DerivativesMarketSwapMarketRatesReader(_BasePregaoFixedWidthReader):
    """Reader for the swap market rates file of a trading session."""

    str_source_key = "derivatives_market_swap_market_rates"
    cls_contract = DERIVATIVES_MARKET_SWAP_MARKET_RATES
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 6),
        ("COMPLEMENTO_DA_TRANSACAO", 7, 9),
        ("TIPO_DE_REGISTRO", 10, 11),
        ("DATA_DE_GERACAO_DO_ARQUIVO", 12, 19),
        ("CODIGO_DAS_CURVAS_A_TERMO", 20, 21),
        ("CODIGO_DA_TAXA", 22, 26),
        ("DESCRICAO_DA_TAXA", 27, 41),
        ("NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO", 42, 46),
        ("NUMERO_DE_SAQUES_DA_TAXA_DE_JURO", 47, 51),
        ("SINAL_DA_TAXA_TEORICA", 52, 52),
        ("TAXA_TEORICA", 53, 66),
        ("CARACTERISTICA_DO_VERTICE", 67, 67),
        ("CODIGO_DO_VERTICE", 68, 72),
    )
    dict_implied_decimals = {"TAXA_TEORICA": 7}
    dict_signs = {"TAXA_TEORICA": "SINAL_DA_TAXA_TEORICA"}
    dict_dtypes = {
        "IDENTIFICACAO_DA_TRANSACAO": "string",
        "COMPLEMENTO_DA_TRANSACAO": "string",
        "TIPO_DE_REGISTRO": "string",
        "CODIGO_DAS_CURVAS_A_TERMO": "string",
        "CODIGO_DA_TAXA": "string",
        "DESCRICAO_DA_TAXA": "string",
        "NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO": "Int64",
        "NUMERO_DE_SAQUES_DA_TAXA_DE_JURO": "Int64",
        "CARACTERISTICA_DO_VERTICE": "string",
        "CODIGO_DO_VERTICE": "string",
    }
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO",)
    list_decimal_cols = ("TAXA_TEORICA",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=TS{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=TS{self.date_ref:%y%m%d}.ex_"
