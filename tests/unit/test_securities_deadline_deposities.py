"""Unit tests for the BDI ``DeadlineDepositSecurities`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-03.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.securities_deadline_deposities import (
    BDI_SECURITIES_DEADLINE_DEPOSITIES,
)
from opendata_b3.daily_bulletin import BdiSecuritiesDeadlineDepositiesReader


_DATE = date(2026, 12, 3)
_COLUMNS = [
    "UpdateDate",
    "TckrSymb",
    "Code",
    "Earnings",
]
_RAW_ROWS = (
    "["
    '["2026-12-04T00:00:00","AMETEK INC","BRA1MEBDR000 128","DIVIDENDO",null],'
    '["2026-12-04T00:00:00","FDO INV IMOB - FII RBR RENDIMENTO HIGH GRADE","BRRBRRCTF008 210","ATUALIZACAO",null],'  # noqa: E501
    '["2026-12-04T00:00:00","PATRIA CR\u00c9D IMOB \u00cdNDICE DE PRE\u00c7OS FII - RESP LIM","BRRBRRCTF008 210","ATUALIZACAO",null]'  # noqa: E501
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
    str_url = BdiSecuritiesDeadlineDepositiesReader(_DATE).build_url(1)

    assert "/DeadlineDepositSecurities/2026-12-03/2026-12-03/" in str_url
    assert BdiSecuritiesDeadlineDepositiesReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared() -> None:
    """Each source column is typed by a declaration and the provenance key is stamped."""
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_SECURITIES_DEADLINE_DEPOSITIES.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiSecuritiesDeadlineDepositiesReader.dict_dtypes)
        | set(BdiSecuritiesDeadlineDepositiesReader.list_date_cols or ())
        | set(BdiSecuritiesDeadlineDepositiesReader.list_decimal_cols or ())
    )

    assert len(df_out) == 3
    assert set_source == set_declared == set(BDI_SECURITIES_DEADLINE_DEPOSITIES.tuple_required)
    assert not df_out.duplicated(["TCKR_SYMB", "CODE", "EARNINGS"]).any()
    assert (df_out["source_key"] == "bdi_securities_deadline_deposities").all()


@pytest.mark.usefixtures("_patch_download")
def test_text_date_becomes_the_next_business_day() -> None:
    """``UpdateDate`` is text in the source and dated after the session."""
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()

    assert df_out["UPDATE_DATE"].iloc[0] == date(2026, 12, 4)


@pytest.mark.usefixtures("_patch_download")
def test_one_code_and_event_can_carry_two_names() -> None:
    """(CODE, EARNINGS) alone is not a key: two real rows share it."""
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()

    df_pair = df_out[df_out["CODE"] == "BRRBRRCTF008 210"]
    assert df_pair["EARNINGS"].tolist() == ["ATUALIZACAO", "ATUALIZACAO"]
    assert df_pair["TCKR_SYMB"].nunique() == 2
