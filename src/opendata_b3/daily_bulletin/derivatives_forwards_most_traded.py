"""BDI most traded equities in the forward market — the *mercado a termo* ranking of the session.

Reads B3's ``Forward`` table from the Boletim Diário do Pregão: usually one row per asset for a
given trading session (no key is unique), with the maturity in days, closing price, quantity
traded, the volume traded and a share in percent whose denominator B3 does not state.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (session 2026-12-09); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesForwardsMostTradedReader

    df = BdiDerivativesForwardsMostTradedReader(date(2026, 12, 9)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Ações mais negociadas - a termo"
   (``https://arquivos.b3.com.br/bdi/table/Forward/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_forwards_most_traded import (  # noqa: E501
    BDI_DERIVATIVES_FORWARDS_MOST_TRADED,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesForwardsMostTradedReader(_BaseBdiReader):
    """Reader for the BDI most traded equities in the forward market (``Forward``).

    A short ranking (five rows on 2026-12-09) served on one page. Asking for a second page does
    not end the read: the endpoint echoes page 1, so ``int_max_pages`` stays at ``1``. No
    column set is a key: in 19 sessions (2026-11-27 to 2026-12-23) an asset came with two
    maturities in 4, and as the same row under two ``COD`` values in 2; :meth:`read` logs a
    warning on the latter and returns the rows as served.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page: the endpoint echoes page 1 for any page number.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB`` is the equity name with its class, as B3 pads it, and ``COD`` the class
        alone, both text; ``TERM`` is the maturity in days and ``TRAD_QTY`` the quantity traded,
        nullable ``Int64``.
    list_decimal_cols : tuple of str
        The closing price, the volume in BRL thousand and the share in percent, kept as exact
        :class:`decimal.Decimal` at the source's own scale (the share arrives with 16 digits).
    """

    str_source_key = "bdi_derivatives_forwards_most_traded"
    str_endpoint = "Forward"
    cls_contract = BDI_DERIVATIVES_FORWARDS_MOST_TRADED
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "COD": "str",
        "TERM": "Int64",
        "TRAD_QTY": "Int64",
    }
    list_decimal_cols = ("CLOSING", "VLM_TRADED_DAY", "PART")

    def read(self) -> pd.DataFrame:
        """Read the table and warn when B3 repeats a row under two class codes.

        Rows equal in every column but ``COD`` and ``PART`` are one trade served twice, so
        summing ``VLM_TRADED_DAY`` counts it twice. Nothing is dropped or merged.

        Returns
        -------
        pandas.DataFrame
            The rows exactly as served, typed and provenance-stamped.
        """
        df_out = super().read()
        series_repeated = df_out.drop(columns=["COD", "PART"]).duplicated(keep=False)
        if series_repeated.any():
            list_assets = sorted({str(name) for name in df_out.loc[series_repeated, "TCKR_SYMB"]})
            self._cls_logger.log_message(
                f"{self.str_source_key}: {self.date_ref} has rows that differ only in COD and "
                f"PART, so their volume counts twice if summed: {', '.join(list_assets)}",
                str_level="warning",
            )
        return df_out
