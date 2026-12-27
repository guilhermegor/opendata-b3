"""Unit tests for the BDI ``ProventionCreditVariable`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-18.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.securities_earnings import (
    BDI_SECURITIES_EARNINGS,
)
from opendata_b3.daily_bulletin import BdiSecuritiesEarningsReader


_DATE = date(2026, 12, 18)
_COLUMNS = [
    "TckrSymb",
    "Code",
    "EarningsType",
    "DateAge",
    "Value",
    "CreditDate",
]
_RAW_ROWS = (
    "["
    '["SUZANO HOLDING S.A.","BRNEMOACNPB7 124","DIVIDENDO",null,0.00245859757,"2026-12-18T00:00:00",null],'  # noqa: E501
    '["VALID SOLU\u00c7\u00d5ES S.A.","BRVLIDACNOR5 147","JUROS SOBRE CAPITAL PR\u00d3PRIO","2025-11-18T00:00:00",0.24916646887,"2026-12-18T00:00:00",null],'  # noqa: E501
    '["VALID SOLU\u00c7\u00d5ES S.A.","BRVLIDACNOR5 147","JUROS SOBRE CAPITAL PR\u00d3PRIO","2025-11-18T00:00:00",0.12730184815,"2026-12-18T00:00:00",null]'  # noqa: E501
    "]"
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows from the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {_RAW_ROWS}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_reader_targets_its_table_on_a_single_page() -> None:
    """The URL names B3's table for the session, and one page is read."""
    str_url = BdiSecuritiesEarningsReader(_DATE).build_url(1)

    assert "/ProventionCreditVariable/2026-12-18/2026-12-18/" in str_url
    assert BdiSecuritiesEarningsReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared() -> None:
    """Each source column is typed by a declaration and the provenance key is stamped."""
    df_out = BdiSecuritiesEarningsReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_SECURITIES_EARNINGS.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiSecuritiesEarningsReader.dict_dtypes)
        | set(BdiSecuritiesEarningsReader.list_date_cols or ())
        | set(BdiSecuritiesEarningsReader.list_decimal_cols or ())
    )

    assert len(df_out) == 3
    assert set_source == set_declared == set(BDI_SECURITIES_EARNINGS.tuple_required)
    assert (df_out["source_key"] == "bdi_securities_earnings").all()


@pytest.mark.usefixtures("_patch_download")
def test_rows_can_differ_only_in_value() -> None:
    """Two real credits share issuer, code, type and dates; both are kept."""
    df_out = BdiSecuritiesEarningsReader(_DATE).read()

    df_pair = df_out.iloc[1:]
    assert len(df_pair.drop_duplicates(["CODE", "EARNINGS_TYPE", "DATE_AGE"])) == 1
    assert df_pair["VALUE"].tolist() == [
        Decimal("0.24916646887"),
        Decimal("0.12730184815"),
    ]


@pytest.mark.usefixtures("_patch_download")
def test_missing_approval_date_stays_null() -> None:
    """A null ``DateAge`` is not filled, and the credit date is still a date."""
    df_out = BdiSecuritiesEarningsReader(_DATE).read()

    assert pd.isna(df_out["DATE_AGE"].iloc[0])
    assert df_out["DATE_AGE"].iloc[1] == date(2025, 11, 18)
    assert df_out["CREDIT_DATE"].iloc[0] == date(2026, 12, 18)
