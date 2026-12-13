"""Pesquisa por Pregão margin scenarios for liquid assets (``CN{yymmdd}.zip``).

Each body record gives one primitive risk factor's value under one scenario and vertex. The
download is a ZIP holding a ZIP holding the headerless ``CENLIQWEB.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``. Two things differ from the other text files:
the header record has three fields (``01;aaaammdd;CENLIQWEB.TXT``), and every amount is a signed
17-digit integer whose last four digits are decimals (layout 17.4), rescaled here as text so the
read stays exact.

Layout document: ``CenariosdeMargemparaAtivosLiquidos-Atualizado.xlsx``. The same table is served
by the BDI ``MarginScenarios`` dataset (verified equal row for row, 2026-12-07); this file is one
download instead of 137 requests.
"""

from __future__ import annotations

from decimal import Decimal

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_margin_scenarios import (  # noqa: E501
    DERIVATIVES_MARKET_MARGIN_SCENARIOS,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


_AMOUNT_INDEXES: tuple[int, ...] = (4, 5, 6, 7)
_AMOUNT_DECIMALS: int = 4


class DerivativesMarketMarginScenariosReader(_BasePregaoTextReader):
    """Reader for B3's margin scenarios for liquid assets file.

    ``VAL`` and the three always-zero amount columns are exact ``Decimal`` (four places);
    ``VRTX_CD`` and ``SCNRO_ID`` are ``Int64``; the factor name is stripped of its padding.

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

    str_source_key = "derivatives_market_margin_scenarios"
    cls_contract = DERIVATIVES_MARKET_MARGIN_SCENARIOS
    str_member = "CENLIQWEB.txt"
    int_header_fields = 3
    str_header_date_format = "%Y%m%d"
    list_columns = (
        "RCRD_TP",
        "FPR_NM",
        "VRTX_CD",
        "SCNRO_ID",
        "VAL",
        "SCNRO_FACTR",
        "SCNRO_SHOCK_POS",
        "SCNRO_SHOCK_NEG",
        "SHOCK_TP",
    )
    dict_dtypes = {
        "RCRD_TP": "string",
        "FPR_NM": "string",
        "VRTX_CD": "Int64",
        "SCNRO_ID": "Int64",
        "SHOCK_TP": "string",
    }
    list_date_cols = ("DT_REF",)
    list_decimal_cols = ("VAL", "SCNRO_FACTR", "SCNRO_SHOCK_POS", "SCNRO_SHOCK_NEG")

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=CN{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=CN{self.date_ref:%y%m%d}.zip"

    def _to_csv(self, str_text: str) -> str:
        """Strip the factor name and rescale the amounts, then render the headered CSV.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            The base's CSV, with each amount as a four-place decimal string.

        Raises
        ------
        ValueError
            If an amount is not a signed integer, besides the base's own checks.
        """
        sep = self.str_csv_sep
        list_out = []
        for str_line in str_text.split("\n"):
            list_fields = str_line.removesuffix("\r").split(sep)
            if list_fields[0] == self.str_body_type and len(list_fields) == len(self.list_columns):
                list_fields[1] = list_fields[1].strip()
                for int_idx in _AMOUNT_INDEXES:
                    # int() first, so a malformed amount fails here and not downstream.
                    dec_val = Decimal(int(list_fields[int_idx])).scaleb(-_AMOUNT_DECIMALS)
                    list_fields[int_idx] = f"{dec_val:.{_AMOUNT_DECIMALS}f}"
            list_out.append(sep.join(list_fields))
        return super()._to_csv("\n".join(list_out))
