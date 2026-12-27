"""Unit tests for ``_base_pregao_terminated_text_reader`` and the daily liquidity limits reader.

The fixture is an excerpt of the real ``LD261204`` file. The download is faked offline by building
the same nested ZIP-in-ZIP B3 serves.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.config.contracts import DAILY_LIQUIDITY_LIMITS
from opendata_b3.search_trading_session._base_pregao_terminated_text_reader import (
    _BasePregaoTerminatedTextReader,
)
from opendata_b3.search_trading_session.daily_liquidity_limits import DailyLiquidityLimitsReader


_TEXT = (
    "04/12/2026\n"
    "BVMF;8;10000001;BRL;999999999;\n"
    "BVMF;8;100000055906;TF574;100;\n"
    "BVMF;8;409606;DI1F27;1066300;\n"
    "BVMF;8;400000146475;25K03169047;9999999999999;\n"
)


def _nested_zip(str_text: str) -> bytes:
    """Build ``outer.zip`` holding ``LD261204.zip`` holding ``LLD.txt``.

    Parameters
    ----------
    str_text : str
        Content of the ``.txt`` member.

    Returns
    -------
    bytes
        The outer archive.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("LLD.txt", str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("LD261204.zip", buf_inner.getvalue())
    return buf_outer.getvalue()


def _patch_download(monkeypatch: pytest.MonkeyPatch, *, str_text: str) -> None:
    """Make ``download_file`` write the nested archive instead of hitting the network.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    str_text : str
        Content of the ``.txt`` the fake archive carries.
    """

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(_nested_zip(str_text))
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_read_puts_the_contract_columns_first_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``;`` terminator is not a column; the date is broadcast; the limit is exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert list(df_out.columns)[:6] == list(DAILY_LIQUIDITY_LIMITS.tuple_required)


def test_read_stamps_the_session_date_on_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``;`` terminator is not a column; the date is broadcast; the limit is exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]


def test_read_strips_the_terminator_from_instrument_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``;`` terminator is not a column; the date is broadcast; the limit is exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO"].tolist() == [
        "10000001",
        "100000055906",
        "409606",
        "400000146475",
    ]


def test_read_returns_the_liquidity_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``;`` terminator is not a column; the date is broadcast; the limit is exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert df_out["LIMITE_DE_LIQUIDEZ"].tolist() == [
        Decimal("999999999"),
        Decimal("100"),
        Decimal("1066300"),
        Decimal("9999999999999"),
    ]


def test_read_returns_limite_de_liquidez_as_decimals(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``;`` terminator is not a column; the date is broadcast; the limit is exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert all(isinstance(v, Decimal) for v in df_out["LIMITE_DE_LIQUIDEZ"])


def test_liquidity_limit_keeps_the_fractional_part(monkeypatch: pytest.MonkeyPatch) -> None:
    """``9999999999999.9999`` and ``100.5000`` read exactly, not through a float."""
    _patch_download(
        monkeypatch,
        str_text="04/12/2026\nBVMF;8;1;A;100.5000;\nBVMF;8;2;B;9999999999999.9999;\nBVMF;8;3;C;7;\n",
    )
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert df_out["LIMITE_DE_LIQUIDEZ"].tolist() == [
        Decimal("100.5000"),
        Decimal("9999999999999.9999"),
        Decimal("7"),
    ]


def test_read_keeps_the_limite_de_liquidez_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``9999999999999.9999`` and ``100.5000`` read exactly, not through a float."""
    _patch_download(
        monkeypatch,
        str_text="04/12/2026\nBVMF;8;1;A;100.5000;\nBVMF;8;2;B;9999999999999.9999;\nBVMF;8;3;C;7;\n",
    )
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert str(df_out["LIMITE_DE_LIQUIDEZ"].iloc[0]) == "100.5000"


def test_build_url_uses_the_ld_file_code() -> None:
    """The URL carries ``LD`` plus the session date as ``yymmdd``."""
    str_url = DailyLiquidityLimitsReader(date(2026, 12, 4)).build_url()
    assert str_url.endswith("?filelist=LD261204.zip")


def test_build_url_requires_date_ref() -> None:
    """The endpoint is addressed by date, so ``date_ref`` is mandatory."""
    with pytest.raises(ValueError, match="date_ref is required"):
        DailyLiquidityLimitsReader().build_url()


@pytest.mark.parametrize(
    ("str_row", "str_match"),
    [
        ("BVMF;8;409606;DI1F27;1066300;EXTRA;", "value after the last documented field"),
        ("BVMF;8;409606;DI1F27;1066300;EXTRA", "value after the last documented field"),
        ("BVMF;8;409606;DI1F27;1066300", "terminator"),
        ("BVMF;8;409606;DI1F27;", "4 fields"),
    ],
)
def test_malformed_record_fails_loudly(
    monkeypatch: pytest.MonkeyPatch, *, str_row: str, str_match: str
) -> None:
    """A value past the last field, a missing terminator or a short record raises."""
    _patch_download(monkeypatch, str_text=f"04/12/2026\n{str_row}\n")
    with pytest.raises(ValueError, match=str_match):
        DailyLiquidityLimitsReader(date(2026, 12, 4)).read()


def test_first_line_must_be_a_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """A first line that is not ``dd/mm/aaaa`` is rejected."""
    _patch_download(monkeypatch, str_text="01;04/12/2026\nBVMF;8;1;X;1;\n")
    with pytest.raises(ValueError, match="first line is not a date"):
        DailyLiquidityLimitsReader(date(2026, 12, 4)).read()


def test_error_line_number_counts_blank_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    """Blank lines are skipped but still counted, so the message names the file line."""
    _patch_download(monkeypatch, str_text="04/12/2026\n\nBVMF;8;1;A;1;\n\n\nBVMF;8;2;B;2\n")
    with pytest.raises(ValueError, match="line 6: no ';' terminator"):
        DailyLiquidityLimitsReader(date(2026, 12, 4)).read()


@pytest.mark.parametrize(
    "str_date_line",
    ["  04/12/2026 ", "\N{ZERO WIDTH NO-BREAK SPACE}04/12/2026"],
    ids=["padded", "bom"],
)
def test_date_line_padding_and_bom_are_tolerated(
    monkeypatch: pytest.MonkeyPatch, *, str_date_line: str
) -> None:
    """Whitespace or a BOM around the date line does not make it an invalid date."""
    _patch_download(monkeypatch, str_text=f"{str_date_line}\nBVMF;8;1;A;1;\n")
    df_out = DailyLiquidityLimitsReader(date(2026, 12, 4)).read()
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]


def test_date_line_without_records_reads_as_an_empty_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``LD`` keeps its lenient default: only ``LA`` sets ``bool_records_required``."""
    _patch_download(monkeypatch, str_text="04/12/2026\n")
    assert DailyLiquidityLimitsReader(date(2026, 12, 4)).read().empty


def test_subclass_missing_attribute_fails_at_class_creation() -> None:
    """A subclass that leaves a required attribute unset cannot even be defined."""
    with pytest.raises(NotImplementedError, match="str_member"):

        class _Incomplete(_BasePregaoTerminatedTextReader):
            str_source_key = "x"
            cls_contract = DAILY_LIQUIDITY_LIMITS
            dict_dtypes = {}  # noqa: RUF012
            list_columns = ("A",)
