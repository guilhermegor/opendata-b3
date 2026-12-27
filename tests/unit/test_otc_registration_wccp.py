"""Unit tests for the BDI OTC registration without CCP reader (``OTCRegistrationWCCP``).

The fixture rows are excerpts of **live** responses (queried 2026-12-08), irregularities kept.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import BDI_OTC_REGISTRATION_WCCP
from opendata_b3.daily_bulletin import BdiOtcRegistrationWccpReader


_DATE = date(2026, 12, 7)
# Header exactly as the API sends it.
_COLUMNS = ["TckrSymb", "TradQty", "FinancialVol"]
_ROWS = [
    ["BOX", 0, 0],
    ["Opção Flexível", 2058, 25746926317.54],
    ["Swap", 467, 4738347052.45],
]


def _install_download(monkeypatch: pytest.MonkeyPatch, *, list_rows: list[list[object]]) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    list_rows : list of list of object
        Positional rows of the single page.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, list_rows=_ROWS)


def test_reader_targets_the_endpoint_in_one_page() -> None:
    """A single, unsorted page, so the URL has no ``?sort=``."""
    str_url = BdiOtcRegistrationWccpReader(_DATE).build_url(1)

    assert str_url.endswith("/OTCRegistrationWCCP/2026-12-07/2026-12-07/1/1000")
    assert BdiOtcRegistrationWccpReader.int_max_pages == 1
    assert BdiOtcRegistrationWccpReader.str_sort is None


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The source columns arrive typed as declared, in the source order."""
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()
    int_n = len(BDI_OTC_REGISTRATION_WCCP.tuple_required)

    assert len(df_out) == 3
    assert list(df_out.columns[:int_n]) == list(BDI_OTC_REGISTRATION_WCCP.tuple_required)
    for str_col in BdiOtcRegistrationWccpReader.list_decimal_cols:
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("_patch_download")
def test_values_are_exact_and_the_first_row_is_untouched() -> None:
    """Decimals equal the source text, never a binary float."""
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()

    assert str(df_out["TCKR_SYMB"].iloc[0]) == "BOX"
    assert str(df_out["FINANCIAL_VOL"].iloc[0]) == "0"
    assert df_out["FINANCIAL_VOL"].iloc[1] == Decimal("25746926317.54")


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()
    set_provenance = set(BDI_OTC_REGISTRATION_WCCP.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiOtcRegistrationWccpReader.dict_dtypes)
        | set(BdiOtcRegistrationWccpReader.list_date_cols or ())
        | set(BdiOtcRegistrationWccpReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])

    df_out = BdiOtcRegistrationWccpReader(date(2026, 11, 20)).read()

    assert df_out.empty
    assert list(df_out.columns[: len(BDI_OTC_REGISTRATION_WCCP.tuple_required)]) == list(
        BDI_OTC_REGISTRATION_WCCP.tuple_required
    )


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the page URL."""
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_otc_registration_wccp").all()
    assert df_out["url"].iloc[0].endswith("/OTCRegistrationWCCP/2026-12-07/2026-12-07/1/1000")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiOtcRegistrationWccpReader is BdiOtcRegistrationWccpReader
    assert "BdiOtcRegistrationWccpReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiOtcRegistrationWccpReader")
