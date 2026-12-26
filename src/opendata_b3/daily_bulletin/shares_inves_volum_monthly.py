"""BDI monthly investor participation.

Reads B3's ``SharesInvesVolumMonthly`` table from the Boletim Diário do Pregão.

Layout inferido do payload ao vivo (layout inferred from the live payload, 19 sessions from
2026-11-27 to 2026-12-23); B3 publishes no document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSharesInvesVolumMonthlyReader

    df = BdiSharesInvesVolumMonthlyReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Participação dos investidores mensal"
   (``https://arquivos.b3.com.br/bdi/table/SharesInvesVolumMonthly/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re

import pandas as pd

from opendata_b3._internal.config.contracts.daily_bulletin.shares_inves_volum_monthly import (  # noqa: E501
    BDI_SHARES_INVES_VOLUM_MONTHLY,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


# The text names the month only, in Portuguese.
_RE_REFERENCE = re.compile(r"do mês anterior\s+\((\w+)\)")
_MONTHS = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)


class BdiSharesInvesVolumMonthlyReader(_BaseBdiReader):
    """Reader for the BDI table ``SharesInvesVolumMonthly``, served on one page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page.
    dict_field_renames : dict of {str: str}
        ``TckrSymb`` holds the investor type.
    list_date_cols : tuple of str
        The reference month, as its first day.
    dict_dtypes : dict of {str: str}
        The investor type and the null header groups.
    list_decimal_cols : tuple of str
        Volumes in BRL and shares in percent.
    """

    str_source_key = "bdi_shares_inves_volum_monthly"
    str_endpoint = "SharesInvesVolumMonthly"
    cls_contract = BDI_SHARES_INVES_VOLUM_MONTHLY
    int_max_pages = 1
    dict_field_renames = {  # noqa: RUF012 - declarative class-level config
        "TckrSymb": "InvestorType",
    }
    list_date_cols = ("REFERENCE_MONTH",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INVESTOR_TYPE": "str",
        "VISTA": "str",
        "TERM": "str",
        "OPTIONS": "str",
        "OPTIONS_EXERCISE": "str",
        "BLOCK": "str",
        "GENERAL_TOTAL": "str",
    }
    list_decimal_cols = (
        "VISTA_RS",
        "VISTA_PART",
        "TERM_RS",
        "TERM_PART",
        "OPTIONS_RS",
        "OPTIONS_PART",
        "OPTIONS_EXERCISE_RS",
        "OPTIONS_EXERCISE_PART",
        "BLOCK_RS",
        "BLOCK_PART",
        "GENERAL_TOTAL_RS",
        "GENERAL_TOTAL_PART",
    )

    def _frame_from_payload(self, path_page: Path) -> pd.DataFrame:
        """Build the page's frame and add ``REFERENCE_MONTH``, read from the table's text.

        Parameters
        ----------
        path_page : pathlib.Path
            The downloaded JSON page.

        Returns
        -------
        pandas.DataFrame
            The page's rows with ``REFERENCE_MONTH``, or an empty frame when there is no data.

        Raises
        ------
        ValueError
            When the table's text does not state the reference month in the expected shape.
        """
        df_page = super()._frame_from_payload(path_page)
        if df_page.empty:
            return df_page
        dict_payload = json.loads(path_page.read_text(encoding="utf-8"), parse_float=Decimal)
        str_text = " ".join(
            str(dict_text.get("textPt")) for dict_text in dict_payload["table"].get("texts") or []
        )
        cls_match = _RE_REFERENCE.search(str_text)
        if cls_match is None or cls_match[1] not in _MONTHS:
            raise ValueError(f"no reference month in the table text: {str_text!r}")
        int_month = _MONTHS.index(cls_match[1]) + 1
        if int_month == self.date_ref.month:
            raise ValueError(f"the previous month cannot be the session's: {str_text!r}")
        # A month later in the calendar than the session's belongs to the year before.
        int_year = self.date_ref.year - (int_month > self.date_ref.month)
        df_page["REFERENCE_MONTH"] = date(int_year, int_month, 1)
        return df_page
