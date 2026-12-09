"""B3 FX market — volume settled on a net basis (``CV{yymmdd}``).

One record per settlement day, fixed-width (50 characters), laid out as in B3's ``Cvaammdd.xls``
document. The USD and BRL amounts carry 2 implied decimals, as exact :class:`~decimal.Decimal`.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.fx_market_net_settled_volume import (  # noqa: E501
    FX_MARKET_NET_SETTLED_VOLUME,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class FxMarketNetSettledVolumeReader(_BasePregaoFixedWidthReader):
    """Reader for the FX market net settled volume file of a trading session."""

    str_source_key = "fx_market_net_settled_volume"
    cls_contract = FX_MARKET_NET_SETTLED_VOLUME
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 8),
        ("DATA_DE_GERACAO_DO_ARQUIVO", 9, 16),
        ("DATA_DE_LIQUIDACAO", 17, 24),
        ("VALOR_LIQUIDO_COMPENSADO_EM_US", 25, 37),
        ("VALOR_LIQUIDO_COMPENSADO_EM_R", 38, 50),
    )
    dict_implied_decimals = {
        "VALOR_LIQUIDO_COMPENSADO_EM_US": 2,
        "VALOR_LIQUIDO_COMPENSADO_EM_R": 2,
    }
    dict_dtypes = {"IDENTIFICACAO_DA_TRANSACAO": "string"}
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO", "DATA_DE_LIQUIDACAO")
    list_decimal_cols = tuple(dict_implied_decimals)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=CV{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=CV{self.date_ref:%y%m%d}.zip"
