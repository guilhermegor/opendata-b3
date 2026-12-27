"""Unit tests for the BDI ``IOPV`` reader.

The rows are verbatim excerpts of B3's live answers: ``AGRI`` and ``AUAU`` of 2026-12-22,
``GENB`` of 2026-12-02 and ``FIND`` of 2026-12-11, the two shapes with no number.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ochl import (
    BDI_INDEXES_OCHL,
)
from opendata_b3.daily_bulletin import BdiIndexesOchlReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "TckrSymb",
    "Opening",
    "Minimum",
    "Average",
    "Maximum",
    "Closing",
    "Oscillation",
]
_RAW_ROWS = (
    "["
    '["AGRI",39.3,38.4,38.66,39.3,38.6,"-1.78",null],'
    '["AUAU",5.39,5.29,5.42,5.48,5.4,"-2.87",null],'
    '["GENB",20.43,20.3,20.41,20.5,20.38,"=",null],'
    '["FIND",159.39,159.18,159.96,161.39,159.42,"-",null]'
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
    str_url = BdiIndexesOchlReader(_DATE).build_url(1)

    assert "/IOPV/2026-12-22/2026-12-22/" in str_url
    assert BdiIndexesOchlReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared_and_keyed() -> None:
    """Each source column is typed by a declaration and the documented key is unique."""
    df_out = BdiIndexesOchlReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_INDEXES_OCHL.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiIndexesOchlReader.dict_dtypes)
        | set(BdiIndexesOchlReader.list_date_cols or ())
        | set(BdiIndexesOchlReader.list_decimal_cols or ())
    )

    assert len(df_out) == 4
    assert set_source == set_declared == set(BDI_INDEXES_OCHL.tuple_required)
    assert not df_out.duplicated(["TCKR_SYMB"]).any()
    assert (df_out["source_key"] == "bdi_indexes_ochl").all()


@pytest.mark.usefixtures("_patch_download")
def test_oscillation_stays_the_source_text() -> None:
    """The source quirk documented on the page survives the read."""
    df_out = BdiIndexesOchlReader(_DATE).read()

    assert df_out["OSCILLATION"].tolist() == ["-1.78", "-2.87", "=", "-"]
    assert df_out["CLOSING"].iloc[0] == Decimal("38.6")
