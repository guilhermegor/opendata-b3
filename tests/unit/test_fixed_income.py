"""Unit tests for the fixed income reader (``RF{yymmdd}.ex_``).

The rows are verbatim excerpts of a real ``RF261204``. The self-extracting wrapper is rebuilt
around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from opendata_b3.search_trading_session import fixed_income as module
from opendata_b3.search_trading_session.fixed_income import FixedIncomeReader


_LINES = [
    "20261204",
    "03BKETF11;20500815;5934;8655;53.0;1.0;1.0;1.0",
    "B5MBETF11;20500815;5934;8655;138.53;1.0;1.0;1.0",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, list_lines: list[str]) -> None:
    """Serve ``list_lines`` wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    list_lines : list of str
        The text lines of the file.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("RF261204.txt", "\r\n".join(list_lines).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("RF261204.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


@pytest.fixture
def str_url_build_url_uses_two_digit_year() -> str:
    """Arrange the case below.

    The URL names ``RF`` + yymmdd + ``.ex_`` under the pregao download endpoint.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return FixedIncomeReader(date(2026, 12, 4)).build_url()


def test_build_url_uses_two_digit_year_date_ending_in_filelist_rf261204_ex(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date ending in filelist rf261204 ex."""
    str_url = str_url_build_url_uses_two_digit_year

    assert str_url.endswith("?filelist=RF261204.ex_")


def test_build_url_uses_two_digit_year_date_checking_module_pregao_download_base(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date checking module pregao download base."""
    str_url = str_url_build_url_uses_two_digit_year

    assert module.PREGAO_DOWNLOAD_BASE in str_url


def test_build_url_requires_date() -> None:
    """Without ``date_ref`` the URL cannot be built."""
    with pytest.raises(ValueError, match="date_ref"):
        FixedIncomeReader().build_url()


@pytest.fixture
def df_out_read_types_every_column_and_keeps(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Prices and rates are exact Decimals, dates are dates, the header date reaches each row.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, list_lines=_LINES)
    return FixedIncomeReader(date(2026, 12, 4)).read()


def test_read_types_every_column_and_keeps_header_date_with_2_rows(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps header date with 2 rows."""
    df_out = df_out_read_types_every_column_and_keeps

    assert len(df_out) == 2


def test_read_types_every_column_and_keeps_with_the_inferido_data_arquivo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido data arquivo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_DATA_ARQUIVO"].tolist() == [date(2026, 12, 4)] * 2


def test_read_types_every_column_and_with_inferido_data_vencimento_of_the_first_row(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and with inferido data vencimento of the first row."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_DATA_VENCIMENTO"].iloc[0] == date(2050, 8, 15)


def test_read_types_every_column_and_keeps_with_the_inferido_codigo_ativo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido codigo ativo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_CODIGO_ATIVO"].tolist() == ["03BKETF11", "B5MBETF11"]


def test_read_types_every_column_and_keeps_with_the_inferido_prazo_dias_uteis_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido prazo dias uteis values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_PRAZO_DIAS_UTEIS"].tolist() == [5934, 5934]


def test_read_types_every_column_and_with_the_inferido_prazo_dias_corridos_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and with the inferido prazo dias corridos values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_PRAZO_DIAS_CORRIDOS"].tolist() == [8655, 8655]


def test_read_types_every_column_and_keeps_with_the_inferido_preco_unitario_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido preco unitario values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_PRECO_UNITARIO"].tolist() == [Decimal("53.0"), Decimal("138.53")]


def test_read_types_every_column_and_keeps_with_the_inferido_taxa_indicativa_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido taxa indicativa values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_TAXA_INDICATIVA"].tolist() == [Decimal("1.0")] * 2


def test_read_rejects_malformed_record(monkeypatch: pytest.MonkeyPatch) -> None:
    """A record without 8 fields fails loudly."""
    _serve(monkeypatch, list_lines=[_LINES[0], "03BKETF11;20500815;5934"])
    with pytest.raises(ValueError, match="fields"):
        FixedIncomeReader(date(2026, 12, 4)).read()


def test_read_rejects_bad_header_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """A first line that is not a YYYYMMDD date fails loudly."""
    _serve(monkeypatch, list_lines=["not-a-date", _LINES[1]])
    with pytest.raises(ValueError, match="file date"):
        FixedIncomeReader(date(2026, 12, 4)).read()
