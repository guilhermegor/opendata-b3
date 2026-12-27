"""Unit tests for the BDI electronic forward reader.

The fixture rows are copied from **live** ``EletronicTerm`` responses (queried 2026-12-10),
irregularities kept: each row is one position **wider** than the five-column header (the extra
one always ``null``), the expiration is an ISO timestamp at midnight, and the ticker is the
constant text ``Termo de Taxa de Câmbio``, not an instrument code.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_ELETRONIC_TERM
from opendata_b3.daily_bulletin import BdiEletronicTermReader


_DATE = date(2026, 12, 9)
# Header exactly as the API sends it.
_COLUMNS = ["TckrSymb", "DueDate", "NmbrBusinesses", "NationalVol", "InternationalVol"]
# The 2026-12-09 session; each row is six positions wide against five columns.
_ROWS = [
    ["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, 5772600, 1015355, None],
    ["Termo de Taxa de Câmbio", "2027-03-15T00:00:00", 1, 2886300, 507678, None],
    ["Termo de Taxa de Câmbio", "2027-04-23T00:00:00", 1, 177746, 31264, None],
]


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    list_rows: list[list[object]],
    list_urls: list[str] | None = None,
    str_raw_body: str | None = None,
) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    list_rows : list of list of object
        Positional rows of the single page.
    list_urls : list of str, optional
        When given, every requested URL is appended to it.
    str_raw_body : str, optional
        Raw JSON text served verbatim as page 1 (page 2 stays empty), to control number literals.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        if list_urls is not None:
            list_urls.append(str_url)
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            str_raw_body
            if str_raw_body is not None and int_page == 1
            else json.dumps({"table": dict_table}),
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the real rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, list_rows=_ROWS)


def test_reader_targets_the_endpoint_sorted_on_every_column() -> None:
    """The URL names ``EletronicTerm`` and sorts on all five fields (the ticker is constant)."""
    str_url = BdiEletronicTermReader(_DATE).build_url(1)

    assert "/EletronicTerm/2026-12-09/2026-12-09/1/1000" in str_url
    assert str_url.endswith(f"?sort={BdiEletronicTermReader.str_sort}")
    assert BdiEletronicTermReader.str_sort == (
        "TckrSymb,DueDate,NmbrBusinesses,NationalVol,InternationalVol"
    )
    assert BdiEletronicTermReader.int_max_pages is None


def test_read_stops_at_the_first_empty_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """A short session costs two requests: the page, then the empty page that ends it."""
    list_urls: list[str] = []
    _install_download(monkeypatch, list_rows=_ROWS, list_urls=list_urls)

    df_out = BdiEletronicTermReader(_DATE).read()

    assert len(df_out) == 3
    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in list_urls] == ["1", "2"]


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The five source columns arrive typed as declared, in the source order."""
    df_out = BdiEletronicTermReader(_DATE).read()

    assert list(df_out.columns[:5]) == list(BDI_ELETRONIC_TERM.tuple_required)
    assert df_out["TCKR_SYMB"].iloc[0] == "Termo de Taxa de Câmbio"
    assert df_out["DUE_DATE"].iloc[0] == date(2027, 3, 11)
    assert df_out["NMBR_BUSINESSES"].dtype.name == "Int64"
    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("5772600")
    assert df_out["INTERNATIONAL_VOL"].iloc[2] == Decimal("31264")
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["NATIONAL_VOL"])
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["INTERNATIONAL_VOL"])


def test_fractional_volumes_stay_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    """A fractional volume equals its source text; these literals do not survive binary64."""
    str_body = (
        '{"table": {"columns": [{"name": "TckrSymb"}, {"name": "DueDate"}, '
        '{"name": "NmbrBusinesses"}, {"name": "NationalVol"}, {"name": "InternationalVol"}], '
        '"values": [["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, '
        "12345678901234567.89, 0.1234567890123456789, null]]}}"
    )
    _install_download(monkeypatch, list_rows=[], str_raw_body=str_body)

    df_out = BdiEletronicTermReader(_DATE).read()

    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("12345678901234567.89")
    assert df_out["INTERNATIONAL_VOL"].iloc[0] == Decimal("0.1234567890123456789")


@pytest.mark.usefixtures("_patch_download")
def test_the_unnamed_null_tail_is_trimmed_not_published() -> None:
    """The sixth position is dropped: it is always null, and no column names it."""
    df_out = BdiEletronicTermReader(_DATE).read()

    assert len(df_out.columns) == len(_COLUMNS) + len(BDI_ELETRONIC_TERM.PROVENANCE_COLUMNS)


def test_an_unnamed_value_is_an_error_not_a_silent_drop(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real value in the position no column names fails loudly instead of vanishing."""
    _install_download(
        monkeypatch, list_rows=[["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, 1, 1, 7]]
    )

    with pytest.raises(ValueError, match="unnamed tail"):
        BdiEletronicTermReader(_DATE).read()


@pytest.mark.usefixtures("_patch_download")
def test_field_names_are_kept_as_the_source_sends_them() -> None:
    """No column is renamed: they follow the source's own identifiers."""
    df_out = BdiEletronicTermReader(_DATE).read()

    assert BdiEletronicTermReader.dict_field_renames is None
    assert {"NMBR_BUSINESSES", "NATIONAL_VOL", "INTERNATIONAL_VOL"} <= set(df_out.columns)


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiEletronicTermReader(_DATE).read()
    set_provenance = set(BDI_ELETRONIC_TERM.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiEletronicTermReader.dict_dtypes)
        | set(BdiEletronicTermReader.list_decimal_cols)
        | set(BdiEletronicTermReader.list_date_cols)
    )

    assert set_source_cols == set_declared


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds."""
    _install_download(monkeypatch, list_rows=[])

    df_out = BdiEletronicTermReader(date(2026, 11, 20)).read()

    assert isinstance(df_out, pd.DataFrame)
    assert df_out.empty
    assert list(df_out.columns[:5]) == list(BDI_ELETRONIC_TERM.tuple_required)


def test_the_contract_is_full_column() -> None:
    """A column B3 adds is reported as drift."""
    assert BDI_ELETRONIC_TERM.bool_full_column is True
    assert len(BDI_ELETRONIC_TERM.tuple_required) == len(_COLUMNS)


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the first page URL."""
    df_out = BdiEletronicTermReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_eletronic_term").all()
    assert "/EletronicTerm/2026-12-09/2026-12-09/1/1000" in df_out["url"].iloc[0]


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiEletronicTermReader is BdiEletronicTermReader
    assert "BdiEletronicTermReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiEletronicTermReader")
