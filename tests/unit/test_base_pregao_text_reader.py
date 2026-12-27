"""Unit tests for ``_base_pregao_text_reader`` and the primitive risk factors reader.

The fixture is an excerpt of the real ``FP261204`` file (irregularities kept: an empty group id,
``252``/``360`` bases, a zero base). The download is faked offline by building the same nested
ZIP-in-ZIP B3 serves.
"""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.config.contracts import PRIMITIVE_RISK_FACTORS
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader


_MEMBER = "FatoresPrimitivosRisco.txt"
_TEXT = (
    "01;04/12/2026\n"
    "02;1422;VLRAPT4;2;1;BVMF;200000008810;8;0;0;0\n"
    "02;2941;CFC;1;1;BVMF;10008788;8;360;252;2\n"
    "02;7496;MDIA3AJ;1;;BVMF;100000133782;8;0;0;0\n"
)


def _nested_zip(str_text: str) -> bytes:
    """Build ``outer.zip`` holding ``FP261204.zip`` holding the ``.txt``.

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
        zip_inner.writestr(_MEMBER, str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("FP261204.zip", buf_inner.getvalue())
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
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert list(df_out.columns)[:12] == list(PRIMITIVE_RISK_FACTORS.tuple_required)


def test_read_stamps_the_header_date_on_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]


def test_read_returns_the_risk_factor_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["ID_DO_FPR"].tolist() == [1422, 2941, 7496]


def test_read_keeps_the_instrument_ids_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR"].tolist() == [
        "200000008810",
        "10008788",
        "100000133782",
    ]


def test_read_marks_a_missing_risk_factor_group(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["ID_DO_GRUPO_DE_FPR"].isna().tolist() == [False, False, True]


def test_read_returns_the_base_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["BASE"].tolist() == [0, 360, 0]


def test_read_types_id_do_fpr_as_int64(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header date is ISO-parsed day-first and broadcast; codes stay exact."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert str(df_out["ID_DO_FPR"].dtype) == "Int64"


def test_url_uses_two_digit_year_date() -> None:
    """The download URL names the file FP<yymmdd>."""
    assert (
        PrimitiveRiskFactorsReader(date(2026, 12, 4)).build_url().endswith("filelist=FP261204.zip")
    )


@pytest.mark.parametrize(
    "str_text",
    [
        "02;1;A;1;1;BVMF;X;8;0;0;0\n",
        "01;04/12/2026\n02;1;A;1;1;BVMF;X;8;0;0\n",
        "01;04/12/2026\n03;1;A;1;1;BVMF;X;8;0;0;0\n",
        "",
    ],
)
def test_malformed_file_raises(monkeypatch: pytest.MonkeyPatch, *, str_text: str) -> None:
    """A missing header, a short row or a foreign record type fails loudly."""
    _patch_download(monkeypatch, str_text=str_text)
    with pytest.raises(
        ValueError, match=r"first line is not a 01 header|expected a 02 record with 11 fields"
    ):
        PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()


def test_subclass_without_layout_attributes_fails() -> None:
    """A reader that forgets the file-specific attributes fails at class creation."""
    with pytest.raises(NotImplementedError):

        class _Bad(_BasePregaoTextReader):
            str_source_key = "bad"
            cls_contract = PRIMITIVE_RISK_FACTORS
            dict_dtypes = {}  # noqa: RUF012

            @staticmethod
            def build_url() -> str:
                return ""


def test_read_keeps_a_leading_quote_and_a_line_separator(monkeypatch: pytest.MonkeyPatch) -> None:
    """Quotes are plain text and only LF ends a record, so odd characters survive intact."""
    str_text = (
        "01;04/12/2026\r\n"
        '02;1;"QUOTED;2;1;BVMF;A\x85B;8;0;0;0\r\n'
        "02;2;SEP\u2028X;2;1;BVMF;C;8;0;0;0\r\n"
    )
    _patch_download(monkeypatch, str_text=str_text)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["NOME_DO_FPR"].tolist() == ['"QUOTED', "SEP\u2028X"]


def test_read_keeps_a_next_line_character(monkeypatch: pytest.MonkeyPatch) -> None:
    """Quotes are plain text and only LF ends a record, so odd characters survive intact."""
    str_text = (
        "01;04/12/2026\r\n"
        '02;1;"QUOTED;2;1;BVMF;A\x85B;8;0;0;0\r\n'
        "02;2;SEP\u2028X;2;1;BVMF;C;8;0;0;0\r\n"
    )
    _patch_download(monkeypatch, str_text=str_text)
    df_out = PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO_DO_INDICADOR"].tolist() == ["A\x85B", "C"]
