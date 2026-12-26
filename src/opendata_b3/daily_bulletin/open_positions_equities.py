"""BDI open positions — listed derivatives positions in open (*Posições em aberto*).

Reads B3's ``OpenPositionsEquities`` table from the Boletim Diário do Mercado: per instrument,
the open interest of futures and the covered, uncovered, blocked, borrowed and lent positions of
options on equities.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiOpenPositionsEquitiesReader

    df = BdiOpenPositionsEquitiesReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from opendata_b3._internal.config.contracts.daily_bulletin.open_positions_equities import (
    BDI_OPEN_POSITIONS_EQUITIES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiOpenPositionsEquitiesReader(_BaseBdiReader):
    """Reader for the BDI open positions (``OpenPositionsEquities``).

    Paginated: 38 919 rows over 39 pages of 1 000 on 2026-12-07, so ``int_max_pages`` is
    ``None`` and the read runs until the first empty page. ``str_sort`` is ``TckrSymb``: the
    instrument code is unique per row (futures and options each have their own code), which keeps
    a row from repeating or going missing at a page boundary. Despite its name the table holds
    derivatives (agribusiness futures, equity call and put options), not equities.

    The columns follow B3's glossary *Posições em Aberto em Derivativos (Listado)* (05/10/2023,
    17 fields) and live responses (2026-12-07). They differ in three ways:

    - the glossary has ``RptDt`` first; the API sends **no date**. The reader stamps ``RPT_DT``
      with the requested session, first, as the glossary orders it;
    - the API sends ``LOCKED_QTY`` and ``UNLOCKED_QTY`` (*contratos travados* and *contratos
      baixados por transferência*), which the glossary does not describe;
    - the API's own column tooltips are shifted by one position (``OpnIntrst`` is described as
      "where the asset is traded"), so the glossary, not the tooltips, gives the meaning.

    ``CUR_QTY`` and ``FWD_PRIC`` are described by the glossary but null in every row read
    (``UNLOCKED_QTY`` is always ``0`` and ``LOCKED_QTY`` null in 98%); the source simply has no
    value for those, and the columns are kept as the source sends them.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    str_sort : str
        Sort sent as ``?sort=``.
    list_date_cols : tuple of str
        The stamped report date.
    dict_dtypes : dict of {str: str}
        Text columns, and the position counts as nullable ``Int64`` (``VARTN_OPN_INTRST`` can be
        negative).
    list_decimal_cols : tuple of str
        The forward price, exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_open_positions_equities"
    str_endpoint = "OpenPositionsEquities"
    cls_contract = BDI_OPEN_POSITIONS_EQUITIES
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "TCKR_SYMB": "str",
        "ISIN": "str",
        "ASST": "str",
        "XPRTN_CD": "str",
        "SGMT_NM": "str",
        "OPN_INTRST": "Int64",
        "VARTN_OPN_INTRST": "Int64",
        "DSTRBTN_ID": "Int64",
        "CVRD_QTY": "Int64",
        "TTL_BLCKD_POS": "Int64",
        "UCVRD_QTY": "Int64",
        "TTL_POS": "Int64",
        "BRRWR_QTY": "Int64",
        "LNDR_QTY": "Int64",
        "CUR_QTY": "Int64",
        "LOCKED_QTY": "Int64",
        "UNLOCKED_QTY": "Int64",
    }
    list_decimal_cols = ("FWD_PRIC",)

    def _frame_from_payload(self, path_page: Path) -> pd.DataFrame:
        """Build the page's frame and stamp the requested session as ``RPT_DT``.

        Parameters
        ----------
        path_page : pathlib.Path
            The downloaded JSON page.

        Returns
        -------
        pd.DataFrame
            The page's rows with ``RPT_DT`` first, or an empty frame past the last page.
        """
        df_page = super()._frame_from_payload(path_page)
        if df_page.empty:
            return df_page
        df_page.insert(0, "RPT_DT", f"{self.date_ref:%Y-%m-%d}")
        return df_page
