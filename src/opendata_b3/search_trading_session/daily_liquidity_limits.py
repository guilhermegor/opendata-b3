"""Pesquisa por Pregão daily liquidity limits (``LD{yymmdd}.zip``).

B3's daily liquidity limit per instrument and clearing house. The download is a ZIP holding a ZIP
holding the headerless ``LLD.txt``; the lifecycle lives in
``_base_pregao_terminated_text_reader._BasePregaoTerminatedTextReader``, so only the layout is
declared here.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.daily_liquidity_limits import (
    DAILY_LIQUIDITY_LIMITS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_terminated_text_reader import (
    _BasePregaoTerminatedTextReader,
)


class DailyLiquidityLimitsReader(_BasePregaoTerminatedTextReader):
    """Reader for B3's daily liquidity limits file.

    ``LIMITE_DE_LIQUIDEZ`` is an exact :class:`decimal.Decimal` (the layout declares ``13.4``),
    parsed from the source text, never via ``float``; the identifiers stay text so no leading
    zero or symbol is lost. The trailing ``;`` of each line is a terminator, stripped
    by the base; a value after the last documented field raises ``ValueError``.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary
        directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "daily_liquidity_limits"
    cls_contract = DAILY_LIQUIDITY_LIMITS
    str_member = "LLD.txt"
    list_columns = (
        "IDENTIFICACAO_DA_CAMARA",
        "ORIGEM_DO_INSTRUMENTO",
        "IDENTIFICACAO_DO_INSTRUMENTO",
        "SIMBOLO_DO_INSTRUMENTO",
        "LIMITE_DE_LIQUIDEZ",
    )
    dict_dtypes = {
        "IDENTIFICACAO_DA_CAMARA": "string",
        "ORIGEM_DO_INSTRUMENTO": "string",
        "IDENTIFICACAO_DO_INSTRUMENTO": "string",
        "SIMBOLO_DO_INSTRUMENTO": "string",
    }
    list_date_cols = ("DATA",)
    list_decimal_cols = ("LIMITE_DE_LIQUIDEZ",)

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=LD{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=LD{self.date_ref:%y%m%d}.zip"
