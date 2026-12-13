"""B3 FX market — traded rates, opening parameters and contracted transactions (``CT{yymmdd}``).

One record per settlement day, fixed-width (139 characters), laid out as in B3's ``Ctaammdd.xls``
document. Rates carry 4 implied decimals, ``CODIGO_DO_CENARIO`` 2 and the contracted USD/BRL
amounts 2, all as exact :class:`~decimal.Decimal`. The download is a ZIP holding a ZIP holding the
text member; nothing is executed.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.fx_market_traded_rates import (
    FX_MARKET_TRADED_RATES,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class FxMarketTradedRatesReader(_BasePregaoFixedWidthReader):
    """Reader for the FX market traded rates file of a trading session."""

    str_source_key = "fx_market_traded_rates"
    cls_contract = FX_MARKET_TRADED_RATES
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 8),
        ("DATA_DE_GERACAO_DO_ARQUIVO", 9, 16),
        ("DATA_DE_CONTRATACAO_DAS_TAXAS_PRATICADAS", 17, 24),
        ("DATA_DE_LIQUIDACAO_DAS_TAXAS_PRATICADAS", 25, 32),
        ("TAXA_PRATICADA_MAXIMA", 33, 41),
        ("TAXA_PRATICADA_MINIMA", 42, 50),
        ("TAXA_PRATICADA_MEDIA", 51, 59),
        ("DATA_DE_CONTRATACAO_DOS_PARAMETROS_DE_ABERTURA", 60, 67),
        ("DATA_DE_LIQUIDACAO_DOS_PARAMETROS_DE_ABERTURA", 68, 75),
        ("TAXA_DE_ABERTURA", 76, 84),
        ("CODIGO_DO_CENARIO", 85, 89),
        ("DATA_DE_CONTRATACAO_DAS_OPERACOES_CONTRATADAS", 90, 97),
        ("DATA_DE_LIQUIDACAO_DAS_OPERACOES_CONTRATADAS", 98, 105),
        ("NUMERO_DE_OPERACOES_CONTRATADAS", 106, 113),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_US", 114, 126),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_R", 127, 139),
    )
    dict_implied_decimals = {
        "TAXA_PRATICADA_MAXIMA": 4,
        "TAXA_PRATICADA_MINIMA": 4,
        "TAXA_PRATICADA_MEDIA": 4,
        "TAXA_DE_ABERTURA": 4,
        "CODIGO_DO_CENARIO": 2,
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_US": 2,
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_R": 2,
    }
    dict_dtypes = {
        "IDENTIFICACAO_DA_TRANSACAO": "string",
        "NUMERO_DE_OPERACOES_CONTRATADAS": "Int64",
    }
    list_date_cols = (
        "DATA_DE_GERACAO_DO_ARQUIVO",
        "DATA_DE_CONTRATACAO_DAS_TAXAS_PRATICADAS",
        "DATA_DE_LIQUIDACAO_DAS_TAXAS_PRATICADAS",
        "DATA_DE_CONTRATACAO_DOS_PARAMETROS_DE_ABERTURA",
        "DATA_DE_LIQUIDACAO_DOS_PARAMETROS_DE_ABERTURA",
        "DATA_DE_CONTRATACAO_DAS_OPERACOES_CONTRATADAS",
        "DATA_DE_LIQUIDACAO_DAS_OPERACOES_CONTRATADAS",
    )
    list_decimal_cols = tuple(dict_implied_decimals)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=CT{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=CT{self.date_ref:%y%m%d}.zip"
