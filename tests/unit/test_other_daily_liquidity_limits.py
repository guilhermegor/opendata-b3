"""Unit tests for the other daily liquidity limits reader.

The fixture is an excerpt of the real ``LA261207`` file (six fields, no ``;`` terminator). The
download is faked offline by building the same nested ZIP-in-ZIP B3 serves.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.config.contracts import OTHER_DAILY_LIQUIDITY_LIMITS
from opendata_b3.search_trading_session.other_daily_liquidity_limits import (
    OtherDailyLiquidityLimitsReader,
)


_TEXT = (
    "07/12/2026\n"
    "BVMF;8;409606;DI1F27;0;0\n"
    "BVMF;8;409614;DDIF27;0;15180\n"
    "BVMF;8;320118;DDIF30;0;550\n"
    "BVMF;8;100000071820;DDIF28;0;2290\n"
)


def _nested_zip(str_text: str) -> bytes:
    """Build ``outer.zip`` holding ``LA261207.zip`` holding ``LLDAdicional.txt``.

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
        zip_inner.writestr("LLDAdicional.txt", str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("LA261207.zip", buf_inner.getvalue())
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


def test_read_types_the_six_field_records(monkeypatch: pytest.MonkeyPatch) -> None:
    """Six fields, no terminator: the date is broadcast and the limit is an exact decimal."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()

    assert list(df_out.columns) == list(OTHER_DAILY_LIQUIDITY_LIMITS.output_columns)
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 7)]
    assert df_out["SIMBOLO_DO_INSTRUMENTO"].tolist() == ["DI1F27", "DDIF27", "DDIF30", "DDIF28"]
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO"].tolist()[-1] == "100000071820"
    assert df_out["INFERIDO_CAMPO_5"].tolist() == ["0"] * 4
    assert df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"].tolist() == [
        Decimal("0"),
        Decimal("15180"),
        Decimal("550"),
        Decimal("2290"),
    ]
    assert all(isinstance(v, Decimal) for v in df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"])


def test_limits_keep_the_fractional_part_exactly(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ``13.4``-shaped value (``LD``'s precision, assumed here) reads exactly, not as float."""
    _patch_download(
        monkeypatch,
        str_text="07/12/2026\nBVMF;8;1;A;0;100.5000\nBVMF;8;2;B;0;9999999999999.9999\nBVMF;8;3;C;0;7\n",
    )
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
    assert df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"].tolist() == [
        Decimal("100.5000"),
        Decimal("9999999999999.9999"),
        Decimal("7"),
    ]
    assert str(df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"].iloc[0]) == "100.5000"


def test_padded_fields_are_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whitespace around a field is dropped from the output, not kept in the strings."""
    _patch_download(monkeypatch, str_text="07/12/2026\nBVMF; 8;409614; DDIF27 ;0; 15180 \n")
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
    assert df_out["ORIGEM_DO_INSTRUMENTO"].tolist() == ["8"]
    assert df_out["SIMBOLO_DO_INSTRUMENTO"].tolist() == ["DDIF27"]
    assert df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"].tolist() == [Decimal("15180")]


@pytest.mark.parametrize(
    "str_limit",
    ["abc", "1,5", "NaN", "sNaN", "Infinity", "-5", "+7", "1E+3", ".5", "5.", "1.2.3"],
)
def test_limit_must_be_a_plain_non_negative_decimal(
    monkeypatch: pytest.MonkeyPatch, *, str_limit: str
) -> None:
    """A sign, exponent, ``NaN``, ``Infinity`` or non-number raises, never a missing value."""
    _patch_download(monkeypatch, str_text=f"07/12/2026\nBVMF;8;1;A;0;{str_limit}\n")
    with pytest.raises(ValueError, match="line 2: limit .* is not a non-negative decimal"):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()


def test_build_url_uses_the_la_file_code() -> None:
    """The URL carries ``LA`` plus the session date as ``yymmdd``."""
    str_url = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).build_url()
    assert str_url.endswith("?filelist=LA261207.zip")


def test_build_url_requires_date_ref() -> None:
    """The endpoint is addressed by date, so ``date_ref`` is mandatory."""
    with pytest.raises(ValueError, match="date_ref is required"):
        OtherDailyLiquidityLimitsReader().build_url()


@pytest.mark.parametrize(
    ("str_row", "str_match"),
    [
        ("BVMF;8;409606;DI1F27;0;0;", "line 2: 7 fields, expected 6"),
        ("BVMF;8;409606;DI1F27;0;0;EXTRA", "line 2: 7 fields, expected 6"),
        ("BVMF;8;409606;DI1F27;0", "line 2: 5 fields, expected 6"),
        ("BVMF;8;409606;DI1F27;", "line 2: 5 fields, expected 6"),
        ("BVMF;8;409606;DI1F27;0;", "line 2: empty field"),
        ("BVMF;8;409606;DI1F27;15180;", "line 2: empty field"),
        ("BVMF;8;409606;DI1F27;0; ", "line 2: empty field"),
    ],
)
def test_malformed_record_fails_loudly(
    monkeypatch: pytest.MonkeyPatch, *, str_row: str, str_match: str
) -> None:
    """A terminator, a value past the sixth field or a short record raises its own message."""
    _patch_download(monkeypatch, str_text=f"07/12/2026\n{str_row}\n")
    with pytest.raises(ValueError, match=str_match):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()


def test_error_line_number_counts_blank_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    """Blank lines are skipped but still counted, so the message names the file line."""
    _patch_download(monkeypatch, str_text="07/12/2026\n\nBVMF;8;1;A;0;1\n\n\nBVMF;8;2;B;0\n")
    with pytest.raises(ValueError, match="line 6: 5 fields, expected 6"):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()


def test_blank_lines_between_records_are_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    """A blank line between valid records is ignored, as in the sibling ``LD`` reader."""
    _patch_download(monkeypatch, str_text="07/12/2026\nBVMF;8;1;A;0;1\n\nBVMF;8;2;B;0;2\n")
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
    assert df_out["SIMBOLO_DO_INSTRUMENTO"].tolist() == ["A", "B"]


def test_crlf_line_endings_are_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    """CRLF line endings, including the date line, read like LF."""
    _patch_download(monkeypatch, str_text="07/12/2026\r\nBVMF;8;1;A;0;1\r\nBVMF;8;2;B;0;2\r\n")
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 7)]
    assert df_out["INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL"].tolist() == [Decimal("1"), Decimal("2")]


@pytest.mark.parametrize(
    "str_date_line",
    ["  07/12/2026 ", "\N{ZERO WIDTH NO-BREAK SPACE}07/12/2026"],
    ids=["padded", "bom"],
)
def test_date_line_padding_and_bom_are_tolerated(
    monkeypatch: pytest.MonkeyPatch, *, str_date_line: str
) -> None:
    """Whitespace or a BOM around the date line does not make it an invalid date."""
    _patch_download(monkeypatch, str_text=f"{str_date_line}\nBVMF;8;1;A;0;1\n")
    df_out = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 7)]


def test_first_line_must_be_a_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """A first line that is not ``dd/mm/aaaa`` is rejected."""
    _patch_download(monkeypatch, str_text="01;07/12/2026\nBVMF;8;1;X;0;0\n")
    with pytest.raises(ValueError, match="first line is not a date"):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()


def test_empty_file_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file with no lines at all raises instead of returning an empty frame."""
    _patch_download(monkeypatch, str_text="\n")
    with pytest.raises(ValueError, match="empty file"):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()


def test_date_line_without_records_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file holding only the date line raises instead of returning an empty frame."""
    _patch_download(monkeypatch, str_text="07/12/2026\n")
    with pytest.raises(ValueError, match="no records"):
        OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
