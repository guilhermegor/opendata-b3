"""Unit tests for the BDI section's paginated-JSON base (``daily_bulletin._base_bdi_reader``).

Exercised **offline**: ``download_file`` is patched at its own module boundary to materialise
JSON page fixtures instead of hitting the network, so the tests prove pagination, the positional
values → named columns mapping, raw-page retention, contract enforcement, dtype coercion and
provenance stamping — deterministically, with no real I/O.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.utils.retry import LogEmitter
from opendata_b3._internal.utils.tabular_reader import ContractError, FileContract
from opendata_b3.daily_bulletin._base_bdi_reader import (
    BDI_TABLE_BASE,
    _BaseBdiReader,
)


# Contracts are normally built only in config/contracts (ruff TID251); tests are exempt, and a
# throwaway contract keeps this file independent of whichever real datasets exist.
_CONTRACT = FileContract("Sample BDI", "sample_bdi", ("TCKR_SYMB", "VLM_TRADED_DAY"), ())
_DATE = date(2025, 1, 2)


def _page(list_rows: list[list[object]]) -> bytes:
    """Render a BDI API page payload.

    Parameters
    ----------
    list_rows : list of list
        Positional row values, exactly as the API returns them.

    Returns
    -------
    bytes
        The encoded JSON payload.
    """
    dict_payload = {
        "table": {
            "columns": [{"name": "TckrSymb"}, {"name": "VlmTradedDay"}],
            "values": list_rows,
        }
    }
    return json.dumps(dict_payload).encode("utf-8")


class _SampleBdiReader(_BaseBdiReader):
    """Minimal concrete BDI adapter over the throwaway contract (test-only).

    Declares itself **paginated** so the pagination tests below exercise the multi-page path;
    the single-page default is covered separately by :class:`_DefaultPagingReader`.
    """

    str_source_key = "sample_bdi"
    str_endpoint = "DailyAverageStocks"
    cls_contract = _CONTRACT
    dict_dtypes = {"TCKR_SYMB": "str", "VLM_TRADED_DAY": "float64"}
    int_max_pages = None


class _DefaultPagingReader(_BaseBdiReader):
    """Adapter that declares no pagination, so it inherits the single-page default."""

    str_source_key = "default_paging"
    str_endpoint = "DailyAverageStocks"
    cls_contract = _CONTRACT
    dict_dtypes = {"TCKR_SYMB": "str", "VLM_TRADED_DAY": "float64"}


@pytest.fixture
def _patch_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve two rows on page 1, two on page 2, then an empty page 3.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    dict_pages = {
        1: _page([["PETR4", 1.5], ["VALE3", 2.5]]),
        2: _page([["ITUB4", 3.5], ["BBAS3", 4.5]]),
    }

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.rstrip("/").split("/")[-2])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(dict_pages.get(int_page, _page([])))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_pages: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return _SampleBdiReader(_DATE).read()


def test_read_requests_each_page_as_a_json_post(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every page is fetched with POST and an empty JSON body — the bulletin rejects GET.

    Measured against the live service: a GET returns **405 Method Not Allowed**, with or without
    browser headers and cookies, so the whole section downloads nothing. Pins the *wiring*: the
    seam only sends a body when a caller passes one, and this reader is the caller that knows
    the bulletin is a POST API whose query travels in the URL path.
    """
    list_calls: list[tuple[bytes | None, str | None]] = []

    def _fake_download(
        str_url: str,  # noqa: ARG001
        *,
        path_dest: Path,
        int_timeout_s: int = 30,  # noqa: ARG001
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        list_calls.append((bytes_payload, str_content_type))
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(_page([["PETR4", 1.5]]))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )

    _DefaultPagingReader(_DATE).read()

    assert list_calls == [(b"{}", "application/json")]


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Pages are concatenated, and the empty page ends the loop rather than being appended."""
    assert len(df_out) == 4


def test_read_concatenates_the_pages_in_order(df_out: pd.DataFrame) -> None:
    """Pages are concatenated, and the empty page ends the loop rather than being appended."""
    assert df_out["TCKR_SYMB"].tolist() == ["PETR4", "VALE3", "ITUB4", "BBAS3"]


@pytest.mark.usefixtures("_patch_pages")
def test_single_page_is_the_default() -> None:
    """A reader that does not declare pagination reads exactly one page.

    32 of the 38 BDI datasets are single-page, so this is the safe default: it cannot
    multiply an echoing endpoint, and a genuinely paginated dataset opts in explicitly.
    """
    _DefaultPagingReader(_DATE).read()
    assert _DefaultPagingReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_pages")
def test_a_single_page_reader_stops_after_page_one() -> None:
    """A reader that does not declare pagination reads exactly one page.

    32 of the 38 BDI datasets are single-page, so this is the safe default: it cannot
    multiply an echoing endpoint, and a genuinely paginated dataset opts in explicitly.
    """
    df_out = _DefaultPagingReader(_DATE).read()
    assert df_out["TCKR_SYMB"].tolist() == ["PETR4", "VALE3"], "only page 1"


def test_an_echoing_endpoint_is_not_multiplied(monkeypatch: pytest.MonkeyPatch) -> None:
    """An endpoint serving the SAME rows for every page number stops at the first repeat.

    Three BDI endpoints behave this way. Without the digest check an unbounded read would
    append the same rows once per page up to the 500-page ceiling — a corruption no contract
    check could catch, because every duplicated row is individually valid.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(_page([["PETR4", 1.5], ["VALE3", 2.5]]))  # same, every page
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )

    class _EchoingReader(_SampleBdiReader):
        """Wrongly declared as paginated against an endpoint that echoes."""

        int_max_pages = None

    df_out = _EchoingReader(_DATE).read()

    assert len(df_out) == 2, "the echoed page must be read once, not once per page number"


def test_read_names_the_symbol_column(df_out: pd.DataFrame) -> None:
    """Values arrive as positional arrays; ``columns`` is what gives them names.

    The regression this guards is silent column misalignment — the worst failure mode here,
    because it produces a plausible frame with the data under the wrong headers.
    """
    assert "TCKR_SYMB" in df_out.columns


def test_read_names_the_traded_volume_column(df_out: pd.DataFrame) -> None:
    """Values arrive as positional arrays; ``columns`` is what gives them names.

    The regression this guards is silent column misalignment — the worst failure mode here,
    because it produces a plausible frame with the data under the wrong headers.
    """
    assert "VLM_TRADED_DAY" in df_out.columns


def test_read_maps_each_value_to_its_column(df_out: pd.DataFrame) -> None:
    """Values arrive as positional arrays; ``columns`` is what gives them names.

    The regression this guards is silent column misalignment — the worst failure mode here,
    because it produces a plausible frame with the data under the wrong headers.
    """
    assert df_out.loc[df_out["TCKR_SYMB"] == "PETR4", "VLM_TRADED_DAY"].iloc[0] == 1.5


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """Declared dtypes are enforced, never left to pandas' inference."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_vlm_traded_day_as_float64(df_out: pd.DataFrame) -> None:
    """Declared dtypes are enforced, never left to pandas' inference."""
    assert str(df_out["VLM_TRADED_DAY"].dtype) == "float64"


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Rows carry the source URL they came from and the dataset's source key."""
    assert df_out["url"].str.startswith(BDI_TABLE_BASE).all()


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Rows carry the source URL they came from and the dataset's source key."""
    assert df_out["source_key"].iloc[0] == _CONTRACT.str_source_key


@pytest.mark.usefixtures("_patch_pages")
def test_every_requested_page_is_kept_in_path_raw(tmp_path: Path) -> None:
    """Every raw JSON page survives the read — this is the datalake's bronze record.

    The whole point of persisting the untouched payload is that a *future* parser version can
    re-interpret an artifact fetched today. So this asserts the bytes on disk are the API's
    own payload, not a re-serialised or transformed copy.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided directory standing in for a bronze-layer location.
    """
    path_bronze = tmp_path / "bronze" / "bdi" / "20250102"
    _SampleBdiReader(_DATE, path_raw=path_bronze).read()
    list_pages = sorted(path_bronze.glob("*_page_*.json"))
    assert len(list_pages) == 3, "two data pages plus the terminating empty page"


@pytest.mark.usefixtures("_patch_pages")
def test_raw_page_keeps_the_values_as_sent(tmp_path: Path) -> None:
    """Every raw JSON page survives the read — this is the datalake's bronze record.

    The whole point of persisting the untouched payload is that a *future* parser version can
    re-interpret an artifact fetched today. So this asserts the bytes on disk are the API's
    own payload, not a re-serialised or transformed copy.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided directory standing in for a bronze-layer location.
    """
    path_bronze = tmp_path / "bronze" / "bdi" / "20250102"
    _SampleBdiReader(_DATE, path_raw=path_bronze).read()
    list_pages = sorted(path_bronze.glob("*_page_*.json"))
    dict_first = json.loads(list_pages[0].read_text(encoding="utf-8"))
    assert dict_first["table"]["values"] == [["PETR4", 1.5], ["VALE3", 2.5]]


@pytest.mark.usefixtures("_patch_pages")
def test_raw_page_keeps_the_original_column_names(tmp_path: Path) -> None:
    """Every raw JSON page survives the read — this is the datalake's bronze record.

    The whole point of persisting the untouched payload is that a *future* parser version can
    re-interpret an artifact fetched today. So this asserts the bytes on disk are the API's
    own payload, not a re-serialised or transformed copy.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided directory standing in for a bronze-layer location.
    """
    path_bronze = tmp_path / "bronze" / "bdi" / "20250102"
    _SampleBdiReader(_DATE, path_raw=path_bronze).read()
    list_pages = sorted(path_bronze.glob("*_page_*.json"))
    dict_first = json.loads(list_pages[0].read_text(encoding="utf-8"))
    assert dict_first["table"]["columns"][0]["name"] == "TckrSymb", (
        "the ORIGINAL PascalCase name must survive on disk — the snake_case mapping is this "
        "library's interpretation, and a future version must be free to redo it"
    )


def test_content_hash_covers_every_page_not_just_the_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Drift on a LATER page changes content_hash — the whole read is fingerprinted.

    The regression this guards, end to end: the base once stamped ``hash_artifact(page_1)``, so
    a source whose first page was byte-identical but whose second page gained a row produced
    the *same* ``content_hash``. The lake would then report "source unchanged" for a source
    that had drifted — a silent failure in the mechanism built to catch silent failures.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """

    def _make_download(list_page_two_rows: list[list[object]]) -> object:
        def _fake_download(
            str_url: str,
            *,
            path_dest: Path,
            int_timeout_s: int = 30,
            bytes_payload: bytes | None = None,
            str_content_type: str | None = None,
        ) -> Path:
            int_page = int(str_url.rstrip("/").split("/")[-2])
            dict_pages = {
                1: _page([["PETR4", 1.5]]),  # identical across both reads
                2: _page(list_page_two_rows),  # this is what drifts
            }
            path_dest.parent.mkdir(parents=True, exist_ok=True)
            path_dest.write_bytes(dict_pages.get(int_page, _page([])))
            return path_dest

        return _fake_download

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file",
        _make_download([["VALE3", 2.5]]),
    )
    str_hash_before = _SampleBdiReader(_DATE).read()["content_hash"].iloc[0]

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file",
        _make_download([["VALE3", 2.5], ["ITUB4", 3.5]]),
    )
    str_hash_after = _SampleBdiReader(_DATE).read()["content_hash"].iloc[0]

    assert str_hash_before != str_hash_after


@pytest.mark.usefixtures("_patch_pages")
def test_read_from_the_default_workspace_returns_every_row() -> None:
    """Without path_raw the pages are temporary — nothing persists."""
    cls_reader = _SampleBdiReader(_DATE)
    df_out = cls_reader.read()
    assert len(df_out) == 4


@pytest.mark.usefixtures("_patch_pages")
def test_no_raw_path_is_set_by_default() -> None:
    """Without path_raw the pages are temporary — nothing persists."""
    cls_reader = _SampleBdiReader(_DATE)
    cls_reader.read()
    assert cls_reader.path_raw is None


def test_read_raises_contract_error_when_a_required_column_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A payload missing a contract column fails before typing.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.rstrip("/").split("/")[-2])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        dict_payload = {
            "table": {
                "columns": [{"name": "TckrSymb"}],  # VlmTradedDay missing
                "values": [["PETR4"]] if int_page == 1 else [],
            }
        }
        path_dest.write_bytes(json.dumps(dict_payload).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    with pytest.raises(ContractError, match="VLM_TRADED_DAY"):
        _SampleBdiReader(_DATE).read()


def test_an_added_column_keeps_its_name_and_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column B3 adds does not break the read; it arrives untyped, as parsed.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    dict_payload = {
        "table": {
            "columns": [{"name": "TckrSymb"}, {"name": "VlmTradedDay"}, {"name": "NewCol"}],
            "values": [["PETR4", 1.5, 7], ["VALE3", 2.5, None]],
        }
    }

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps(dict_payload).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = _DefaultPagingReader(_DATE).read()
    assert df_out["NEW_COL"].tolist() == [7, None]


def test_an_added_column_keeps_the_object_dtype(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column B3 adds does not break the read; it arrives untyped, as parsed.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    dict_payload = {
        "table": {
            "columns": [{"name": "TckrSymb"}, {"name": "VlmTradedDay"}, {"name": "NewCol"}],
            "values": [["PETR4", 1.5, 7], ["VALE3", 2.5, None]],
        }
    }

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps(dict_payload).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = _DefaultPagingReader(_DATE).read()
    assert df_out["NEW_COL"].dtype == object


def test_missing_required_attr_raises_at_subclass_definition() -> None:
    """An adapter omitting a required class attribute fails when the class is created."""
    with pytest.raises(NotImplementedError, match="str_endpoint"):

        class _Incomplete(_BaseBdiReader):
            str_source_key = "incomplete"
            cls_contract = _CONTRACT
            dict_dtypes = {"TCKR_SYMB": "str"}
            # str_endpoint deliberately omitted


def test_build_url_carries_endpoint_date_page_and_size() -> None:
    """The URL is composed off the shared base, with the session date repeated start/end."""
    str_url = _SampleBdiReader(date(2025, 1, 2)).build_url(3)

    assert str_url == f"{BDI_TABLE_BASE}/DailyAverageStocks/2025-01-02/2025-01-02/3/1000"


def _page_wide(list_rows: list[list[object]], *, int_extra: int) -> bytes:
    """Serialize a page whose rows carry ``int_extra`` positions past the named columns."""
    dict_page = {
        "table": {
            "columns": [{"name": "TckrSymb"}, {"name": "VlmTradedDay"}],
            "values": [[*list_row, *([None] * int_extra)] for list_row in list_rows],
        }
    }
    return json.dumps(dict_page).encode("utf-8")


def _patch_bytes(monkeypatch: pytest.MonkeyPatch, *, bytes_page: bytes) -> None:
    """Serve one fixed page for page 1 and an empty page afterwards."""

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,  # noqa: ARG001
        bytes_payload: bytes | None = None,  # noqa: ARG001
        str_content_type: str | None = None,  # noqa: ARG001
    ) -> Path:
        int_page = int(str_url.rstrip("/").split("/")[-2])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(bytes_page if int_page == 1 else _page([]))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_rows_wider_than_the_header_drop_their_empty_tail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A table shipping more positions than it names still reads, when the surplus is empty.

    `DailyAverageStocks` declares four columns and sends five positions per row, the fifth
    always null, while `EconomicIndicators` matches exactly — so this is per-table, not a
    property of the payload format, and a reader cannot assume either shape.
    """
    _patch_bytes(monkeypatch, bytes_page=_page_wide([["PETR4", 1.5], ["VALE3", 2.5]], int_extra=1))

    df_out = _DefaultPagingReader(_DATE).read()

    assert df_out["TCKR_SYMB"].tolist() == ["PETR4", "VALE3"]


def test_a_value_with_no_column_name_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    """A populated position past the header is an error, never a silent trim.

    The payload is positional, so a surplus value cannot be named — and dropping it quietly is
    exactly how a source column stops arriving without anything going red.
    """
    dict_page = {
        "table": {
            "columns": [{"name": "TckrSymb"}, {"name": "VlmTradedDay"}],
            "values": [["PETR4", 1.5, "orphan"]],
        }
    }
    _patch_bytes(monkeypatch, bytes_page=json.dumps(dict_page).encode("utf-8"))

    with pytest.raises(ValueError, match="unnamed tail is not empty"):
        _DefaultPagingReader(_DATE).read()


class _SortedReader(_SampleBdiReader):
    """Paginated adapter that asks B3 for a deterministic order."""

    str_sort = "TckrSymb,Market"


class _RecordingLogger(LogEmitter):
    """Log sink that keeps every message, so a test can assert on warnings."""

    def __init__(self) -> None:
        super().__init__()
        self.list_messages: list[tuple[str, str]] = []

    def log_message(self, str_message: str, *, str_level: str) -> None:
        """Record the message instead of emitting it."""
        self.list_messages.append((str_level, str_message))


def test_build_url_without_a_sort_is_unchanged() -> None:
    """No sort declared: the URL ends at the page size, exactly as before."""
    assert "?" not in _SampleBdiReader(_DATE).build_url(1)


def test_build_url_with_a_sort_appends_it_after_the_page_size() -> None:
    """A declared sort travels as ``?sort=`` after the page size, in the source's names."""
    str_url = _SortedReader(_DATE).build_url(2)

    assert (
        str_url
        == f"{BDI_TABLE_BASE}/DailyAverageStocks/2025-01-02/2025-01-02/2/1000?sort=TckrSymb,Market"
    )


def test_sorted_pages_are_saved_under_distinct_names_without_the_query(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Raw page names hold table, session and page, and no ``?sort=``."""
    _patch_sorted_pages(monkeypatch)

    _SortedReader(_DATE, path_raw=tmp_path).read()

    list_names = sorted(path_file.name for path_file in tmp_path.rglob("*.json"))
    assert list_names == [
        f"sample_bdi_2025-01-02_page_{int_page:04d}.json" for int_page in (1, 2, 3)
    ]


def _patch_sorted_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve two rows on page 1 and one on page 2, then an empty page."""
    dict_pages = {1: _page([["A1", 1.5], ["B1", 2.5]]), 2: _page([["C1", 3.5]])}

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,  # noqa: ARG001
        bytes_payload: bytes | None = None,  # noqa: ARG001
        str_content_type: str | None = None,  # noqa: ARG001
    ) -> Path:
        int_page = int(str_url.split("?", maxsplit=1)[0].rstrip("/").split("/")[-2])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(dict_pages.get(int_page, _page([])))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_sorted_read_returns_every_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sorted, paginated read still concatenates all pages."""
    _patch_sorted_pages(monkeypatch)
    df_out = _SortedReader(_DATE).read()
    assert list(df_out["TCKR_SYMB"]) == ["A1", "B1", "C1"]


def test_sorted_read_stamps_the_page_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sorted, paginated read still concatenates all pages."""
    _patch_sorted_pages(monkeypatch)
    df_out = _SortedReader(_DATE).read()
    assert df_out["url"].iloc[0].endswith("/1/1000?sort=TckrSymb,Market")


def test_single_page_reader_raises_when_the_page_is_full(monkeypatch: pytest.MonkeyPatch) -> None:
    """A single-page reader receiving a full page may be cut off, so the read fails."""
    _patch_bytes(monkeypatch, bytes_page=_page([["PETR4", 1.5], ["VALE3", 2.5]]))

    class _TwoRowPage(_DefaultPagingReader):
        int_page_size = 2

    with pytest.raises(ValueError, match="single page is full"):
        _TwoRowPage(_DATE).read()


def test_single_page_reader_is_silent_when_the_page_is_not_full(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fewer rows than the page size: the read succeeds without a warning."""
    _patch_bytes(monkeypatch, bytes_page=_page([["PETR4", 1.5]]))
    cls_logger = _RecordingLogger()

    _DefaultPagingReader(_DATE, cls_logger=cls_logger).read()

    assert not [str_lvl for str_lvl, _ in cls_logger.list_messages if str_lvl == "warning"]


class _DecimalReader(_DefaultPagingReader):
    """Adapter whose second column is an exact decimal, like every BDI rate or quantity."""

    dict_dtypes = {"TCKR_SYMB": "str"}  # noqa: RUF012 - declarative class-level config
    list_decimal_cols = ("VLM_TRADED_DAY",)


def test_a_whole_number_keeps_its_value(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whole numbers beside a ``null`` must not be widened to float64 before they are typed.

    Excerpt of the live ``InstrumentRegistration`` response (2026-11-12): the indexer percentage
    arrives as ``96`` or ``null``. Built positionally, pandas turned that column into float64
    (``96`` became ``96.0``), and ``apply_dtypes`` refused it, so the read failed.
    """
    _patch_bytes(monkeypatch, bytes_page=_page([["13I0049561", 96], ["07F0006634", None]]))
    df_out = _DecimalReader(_DATE).read()
    assert df_out["VLM_TRADED_DAY"].iloc[0] == Decimal("96")


def test_a_whole_number_beside_nulls_is_a_decimal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whole numbers beside a ``null`` must not be widened to float64 before they are typed.

    Excerpt of the live ``InstrumentRegistration`` response (2026-11-12): the indexer percentage
    arrives as ``96`` or ``null``. Built positionally, pandas turned that column into float64
    (``96`` became ``96.0``), and ``apply_dtypes`` refused it, so the read failed.
    """
    _patch_bytes(monkeypatch, bytes_page=_page([["13I0049561", 96], ["07F0006634", None]]))
    df_out = _DecimalReader(_DATE).read()
    assert isinstance(df_out["VLM_TRADED_DAY"].iloc[0], Decimal)


def test_a_null_beside_whole_numbers_stays_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whole numbers beside a ``null`` must not be widened to float64 before they are typed.

    Excerpt of the live ``InstrumentRegistration`` response (2026-11-12): the indexer percentage
    arrives as ``96`` or ``null``. Built positionally, pandas turned that column into float64
    (``96`` became ``96.0``), and ``apply_dtypes`` refused it, so the read failed.
    """
    _patch_bytes(monkeypatch, bytes_page=_page([["13I0049561", 96], ["07F0006634", None]]))
    df_out = _DecimalReader(_DATE).read()
    assert pd.isna(df_out["VLM_TRADED_DAY"].iloc[1])


def _leaf(
    str_name: str, *, list_rows: list[list[object]], str_second: str = "VlmTradedDay"
) -> dict:
    """Build one synthetic child table named ``str_name``."""
    return {
        "friendlyName": str_name,
        "columns": [{"name": "TckrSymb"}, {"name": str_second}],
        "values": list_rows,
        "children": [],
    }


def _tree(list_children: list[dict]) -> bytes:
    """Render a synthetic payload whose root has no rows, only ``children``."""
    return json.dumps({"table": {"columns": [], "values": [], "children": list_children}}).encode(
        "utf-8"
    )


class _ChildReader(_DefaultPagingReader):
    """Adapter reading one level of child tables."""

    tuple_child_cols = ("INDEX_CODE",)


class _TwoLevelReader(_DefaultPagingReader):
    """Adapter reading two levels of child tables."""

    tuple_child_cols = ("PREVIEW", "INDEX_CODE")


def test_an_empty_child_adds_no_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """One frame over every child; a child with no rows is not an error."""
    _patch_bytes(
        monkeypatch,
        bytes_page=_tree(
            [
                _leaf("AA", list_rows=[["PETR4", 1.5]]),
                _leaf("BB", list_rows=[]),
                _leaf("CC", list_rows=[["PETR4", 2.5]]),
            ]
        ),
    )
    df_out = _ChildReader(_DATE).read()
    assert df_out["INDEX_CODE"].tolist() == ["AA", "CC"]


def test_child_rows_keep_their_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """One frame over every child; a child with no rows is not an error."""
    _patch_bytes(
        monkeypatch,
        bytes_page=_tree(
            [
                _leaf("AA", list_rows=[["PETR4", 1.5]]),
                _leaf("BB", list_rows=[]),
                _leaf("CC", list_rows=[["PETR4", 2.5]]),
            ]
        ),
    )
    df_out = _ChildReader(_DATE).read()
    assert df_out["TCKR_SYMB"].tolist() == ["PETR4", "PETR4"]


def test_two_levels_of_children_give_one_column_each(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each level of nesting becomes its own leading column."""
    _patch_bytes(
        monkeypatch,
        bytes_page=_tree(
            [{"friendlyName": "P1", "children": [_leaf("AA", list_rows=[["PETR4", 1.5]])]}]
        ),
    )

    df_out = _TwoLevelReader(_DATE).read()

    assert df_out.iloc[0][["PREVIEW", "INDEX_CODE"]].tolist() == ["P1", "AA"]


def test_all_children_empty_is_an_empty_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """A session without data yields the contract columns and no rows."""
    _patch_bytes(
        monkeypatch, bytes_page=_tree([_leaf("AA", list_rows=[]), _leaf("BB", list_rows=[])])
    )

    assert _ChildReader(_DATE).read().empty


@pytest.mark.parametrize(
    ("list_children", "str_match"),
    [
        (
            [
                _leaf("AA", list_rows=[["A", 1]]),
                _leaf("BB", list_rows=[["B", 1]], str_second="Other"),
            ],
            "different headers",
        ),
        (
            [_leaf("AA", list_rows=[["A", 1]]), _leaf("BB", list_rows=[], str_second="Other")],
            "different headers",
        ),
        (
            [_leaf("AA", list_rows=[["A", 1]]), _leaf("AA", list_rows=[["B", 1]])],
            "same friendlyName",
        ),
        ([{"friendlyName": "AA", "children": [_leaf("BB", list_rows=[])]}], "undeclared children"),
        ([], "the root has no children"),
        ([{"friendlyName": "AA", "columns": [], "children": []}], "has no values list"),
        ([_leaf("  ", list_rows=[["A", 1]])], "has no friendlyName"),
        ([{**_leaf("AA", list_rows=[["A", 1]]), "friendlyName": None}], "has no friendlyName"),
    ],
)
def test_a_tree_that_does_not_fit_the_declaration_fails(
    monkeypatch: pytest.MonkeyPatch, *, list_children: list[dict], str_match: str
) -> None:
    """Rows are never merged, mislabelled or dropped in silence."""
    _patch_bytes(monkeypatch, bytes_page=_tree(list_children))

    with pytest.raises(ValueError, match=str_match):
        _ChildReader(_DATE).read()


def test_two_parents_with_one_name_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    """Repeated names are refused at every level, even when the leaves below them differ."""
    list_parents = [
        {"friendlyName": "P1", "children": [_leaf(str_leaf, list_rows=[["A", 1]])]}
        for str_leaf in "AB"
    ]
    _patch_bytes(monkeypatch, bytes_page=_tree(list_parents))

    with pytest.raises(ValueError, match="same friendlyName"):
        _TwoLevelReader(_DATE).read()


def test_rows_above_the_leaf_level_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A root with rows of its own would be dropped, so it fails."""
    _patch_bytes(monkeypatch, bytes_page=_page([["PETR4", 1.5]]))

    with pytest.raises(ValueError, match="above the leaf level"):
        _ChildReader(_DATE).read()


def test_a_full_total_does_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page size applies to each child table, not to their sum."""
    list_rows = [["PETR4", 1.5]]
    _patch_bytes(
        monkeypatch,
        bytes_page=_tree([_leaf("AA", list_rows=list_rows), _leaf("BB", list_rows=list_rows)]),
    )

    class _Two(_ChildReader):
        int_page_size = 2

    class _One(_ChildReader):
        int_page_size = 1

    assert len(_Two(_DATE).read()) == 2


def test_a_full_child_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page size applies to each child table, not to their sum."""
    list_rows = [["PETR4", 1.5]]
    _patch_bytes(
        monkeypatch,
        bytes_page=_tree([_leaf("AA", list_rows=list_rows), _leaf("BB", list_rows=list_rows)]),
    )

    class _Two(_ChildReader):
        int_page_size = 2

    class _One(_ChildReader):
        int_page_size = 1

    with pytest.raises(ValueError, match="single page is full"):
        _One(_DATE).read()


@pytest.mark.usefixtures("_patch_pages")
def test_raw_pages_of_other_tables_and_sessions_are_kept_apart(tmp_path: Path) -> None:
    """One directory holds two tables and two sessions; the same read replaces its own files."""

    class _OtherTableReader(_SampleBdiReader):
        str_source_key = "other_bdi"

    for cls_reader, date_ref in (
        (_SampleBdiReader, _DATE),
        (_SampleBdiReader, _DATE),
        (_SampleBdiReader, date(2025, 1, 3)),
        (_OtherTableReader, _DATE),
    ):
        cls_reader(date_ref, path_raw=tmp_path).read()
    list_names = sorted(path.name for path in tmp_path.glob("*_page_0001.json"))
    assert list_names == [
        "other_bdi_2025-01-02_page_0001.json",
        "sample_bdi_2025-01-02_page_0001.json",
        "sample_bdi_2025-01-03_page_0001.json",
    ]
