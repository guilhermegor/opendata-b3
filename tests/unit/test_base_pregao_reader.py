"""Unit tests for the Pesquisa por Pregao section base (``_base_pregao_reader``).

The lifecycle is exercised **offline**: ``download_file`` is patched at its own module
boundary to materialise a fixture instead of hitting the network, so the test proves the
fetch → locate → read → stamp orchestration, contract enforcement, dtype coercion, and
provenance stamping — deterministically, with no real I/O.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.utils.http_downloader import url_filename
from opendata_b3._internal.utils.tabular_reader import ContractError, FileContract
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


# Contracts are normally constructed only in config/contracts (ruff TID251); tests are exempt,
# and a throwaway contract keeps this file independent of whichever real datasets exist.
_CONTRACT = FileContract("Sample Pregao", "sample_pregao", ("code", "amount"), ())
# The contract requires ("code", "amount"); the fixture below satisfies it.
_FIXTURE_CSV: bytes = b"code;amount\nABC;1.50\nDEF;2.25\n"
_FAKE_URL: str = "https://www.b3.com.br/data/sample.csv"


class _SampleReader(_BasePregaoReader):
    """Minimal concrete adapter over the throwaway contract (test-only)."""

    str_source_key = "sample_reader"
    cls_contract = _CONTRACT
    dict_dtypes = {"code": "string", "amount": "float64"}

    @staticmethod
    def build_url() -> str:
        """Return the (fake) source URL.

        Returns
        -------
        str
            A fixed http URL ending in ``.csv`` so the reader parses it as CSV.
        """
        return _FAKE_URL


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch ``download_file`` to write the CSV fixture instead of hitting the network.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary (where
        ``run`` looks it up).
    """

    def _fake_download(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(_FIXTURE_CSV)
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return _SampleReader().read()


def test_run_returns_the_contract_columns(df_out: pd.DataFrame) -> None:
    """read() yields the source columns typed as declared, plus provenance columns."""
    assert list(df_out.columns) == list(_CONTRACT.output_columns)


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """read() yields the source columns typed as declared, plus provenance columns."""
    assert len(df_out) == 2


def test_read_types_code_as_string(df_out: pd.DataFrame) -> None:
    """read() yields the source columns typed as declared, plus provenance columns."""
    assert str(df_out["code"].dtype) == "string"


def test_read_types_amount_as_float64(df_out: pd.DataFrame) -> None:
    """read() yields the source columns typed as declared, plus provenance columns."""
    assert str(df_out["amount"].dtype) == "float64"


def test_run_returns_the_amounts(df_out: pd.DataFrame) -> None:
    """read() yields the source columns typed as declared, plus provenance columns."""
    assert df_out["amount"].tolist() == [1.50, 2.25]


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Every stamped row carries the exact source URL read() fetched from."""
    assert (df_out["url"] == _FAKE_URL).all()


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Every stamped row carries the exact source URL read() fetched from."""
    assert df_out["source_key"].iloc[0] == _CONTRACT.str_source_key


def test_run_raises_contract_error_when_required_column_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A payload missing a required column fails the contract before typing."""

    def _fake_download(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(b"code\nABC\n")  # 'amount' missing
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    with pytest.raises(ContractError):
        _SampleReader().read()


def test_locate_table_default_is_identity(tmp_path: Path) -> None:
    """The default locate_table returns the downloaded path unchanged.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory (the path need not exist — identity is
        asserted on the value, not on the file).
    """
    path_in = tmp_path / "whatever.csv"
    assert _SampleReader().locate_table(path_in) == path_in


def test_missing_required_attr_raises_at_subclass_definition() -> None:
    """An adapter omitting a required class attribute fails when the class is created."""
    with pytest.raises(NotImplementedError, match="dict_dtypes"):

        class _Incomplete(_BasePregaoReader):
            str_source_key = "incomplete"
            cls_contract = _CONTRACT
            # dict_dtypes deliberately omitted

            @staticmethod
            def build_url() -> str:
                return _FAKE_URL


@pytest.mark.parametrize(
    ("str_url", "str_expected"),
    [
        ("https://www.b3.com.br/data/IN250102.zip", "IN250102.zip"),
        ("https://www.b3.com.br/pesquisapregao/download?filelist=IN.zip", "download_IN.zip"),
        ("https://x.com/download?filelist=RE261222.ex_", "download_RE261222.ex_"),
        ("https://x.com/download?filelist=..%2F..%2Fetc%2Fpasswd", "download_____etc_passwd"),
        ("https://x.com/download?filelist=..%5C..%5Cboot.ini", "download_____boot.ini"),
        ("https://x.com/download?filelist=C:%5Ca", "download_C__a"),
        ("https://x.com/download?filelist=", "download"),
        ("https://example.com/", "download"),
    ],
)
def test_url_filename_derivation(str_url: str, *, str_expected: str) -> None:
    """url_filename takes filelist or the last path segment, falling back to 'download'."""
    assert url_filename(str_url) == str_expected


def test_base_contract_type_is_filecontract() -> None:
    """The sample reader's contract is a FileContract (sanity: correct seam wired)."""
    assert isinstance(_SampleReader.cls_contract, FileContract)


@pytest.mark.usefixtures("_patch_download")
def test_raw_downloads_stay_under_the_raw_folder(tmp_path: Path) -> None:
    """Two file codes and two sessions keep their files; a hostile name stays inside."""
    path_raw = tmp_path / "raw"
    for str_name in (
        "LD261222.csv",
        "LA261222.csv",
        "LD261223.csv",
        "LD261223.csv",
        "../../x.csv",
    ):

        class _QueryReader(_SampleReader):
            str_filelist = str_name

            def build_url(self) -> str:
                return f"https://example.com/download?filelist={self.str_filelist}"

        _QueryReader(path_raw=path_raw).read()
    assert [path.name for path in tmp_path.iterdir()] == ["raw"]


@pytest.mark.usefixtures("_patch_download")
def test_raw_downloads_have_one_name_per_file_and_session(tmp_path: Path) -> None:
    """Two file codes and two sessions keep their files; a hostile name stays inside."""
    path_raw = tmp_path / "raw"
    for str_name in (
        "LD261222.csv",
        "LA261222.csv",
        "LD261223.csv",
        "LD261223.csv",
        "../../x.csv",
    ):

        class _QueryReader(_SampleReader):
            str_filelist = str_name

            def build_url(self) -> str:
                return f"https://example.com/download?filelist={self.str_filelist}"

        _QueryReader(path_raw=path_raw).read()
    assert sorted(path.name for path in path_raw.iterdir()) == [
        "download_LA261222.csv",
        "download_LD261222.csv",
        "download_LD261223.csv",
        "download_____x.csv",
    ]
