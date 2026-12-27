"""Unit tests for the equities option reference premiums reader (``PE{yymmdd}.ex_``).

The rows are verbatim lines of a real ``PE261204`` (63,678 options): a call and a put, a stock
option and an index option. The self-extracting wrapper is rebuilt around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from opendata_b3.search_trading_session import (
    equities_option_reference_premiums as module,
)
from opendata_b3.search_trading_session.equities_option_reference_premiums import (
    EquitiesOptionReferencePremiumsReader,
)


_LINES = [
    "20261204",
    "A1MDA315;C;E;20270115;315.0;28.13;50.93663598411",
    "A1MDL295;C;E;20261218;295.0;32.74;53.93389947712",
    "YDUQX986;V;E;20261218;9.86;0.17;56.75002336502",
    "YDUQX996;V;A;20261218;9.96;0.2;56.60743832588",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, list_lines: list[str]) -> None:
    """Serve ``list_lines`` wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    list_lines : list of str
        The text member's lines.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("PE261204.txt", "\r\n".join(list_lines).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("PE261204.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


@pytest.fixture
def str_url_build_url_uses_two_digit_year() -> str:
    """Arrange the case below.

    The URL names ``PE`` + yymmdd + ``.ex_`` under the pregao download endpoint.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return EquitiesOptionReferencePremiumsReader(date(2026, 12, 4)).build_url()


def test_build_url_uses_two_digit_year_date_ending_in_filelist_pe261204_ex(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date ending in filelist pe261204 ex."""
    str_url = str_url_build_url_uses_two_digit_year

    assert str_url.endswith("?filelist=PE261204.ex_")


def test_build_url_uses_two_digit_year_date_checking_module_pregao_download_base(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date checking module pregao download base."""
    str_url = str_url_build_url_uses_two_digit_year

    assert module.PREGAO_DOWNLOAD_BASE in str_url


@pytest.fixture
def df_out_read_types_every_column(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Prices are exact Decimals, dates are dates, the header date lands on every row.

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
    return EquitiesOptionReferencePremiumsReader(date(2026, 12, 4)).read()


def test_read_types_every_column_with_4_rows(df_out_read_types_every_column: pd.DataFrame) -> None:
    """Read types every column with 4 rows."""
    df_out = df_out_read_types_every_column

    assert len(df_out) == 4


def test_read_types_every_column_with_the_data_de_geracao_do_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the data de geracao do values."""
    df_out = df_out_read_types_every_column

    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].tolist() == [date(2026, 12, 4)] * 4


def test_read_types_every_column_with_the_codigo_da_opcao_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the codigo da opcao values."""
    df_out = df_out_read_types_every_column

    assert df_out["CODIGO_DA_OPCAO"].tolist()[0] == "A1MDA315"


def test_read_types_every_column_with_the_tipo_de_opcao_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the tipo de opcao values."""
    df_out = df_out_read_types_every_column

    assert df_out["TIPO_DE_OPCAO"].tolist() == ["C", "C", "V", "V"]


def test_read_types_every_column_with_the_modelo_de_opcao_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the modelo de opcao values."""
    df_out = df_out_read_types_every_column

    assert df_out["MODELO_DE_OPCAO"].tolist() == ["E", "E", "E", "A"]


def test_read_types_every_column_with_data_de_vencimento_of_the_first_row(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with data de vencimento of the first row."""
    df_out = df_out_read_types_every_column

    assert df_out["DATA_DE_VENCIMENTO"].iloc[0] == date(2027, 1, 15)


def test_read_types_every_column_with_the_preco_de_exercicio_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the preco de exercicio values."""
    df_out = df_out_read_types_every_column

    assert df_out["PRECO_DE_EXERCICIO"].tolist()[2] == Decimal("9.86")


def test_read_types_every_column_with_the_premio_de_referencia_values(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with the premio de referencia values."""
    df_out = df_out_read_types_every_column

    assert df_out["PREMIO_DE_REFERENCIA"].tolist() == [
        Decimal("28.13"),
        Decimal("32.74"),
        Decimal("0.17"),
        Decimal("0.2"),
    ]


def test_read_types_every_column_with_volatilidade_por_preco_de_of_the_first_row(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with volatilidade por preco de of the first row."""
    df_out = df_out_read_types_every_column

    assert df_out["VOLATILIDADE_POR_PRECO_DE_EXERCICIO"].iloc[0] == Decimal("50.93663598411")


def test_read_types_every_column_with_present_value(
    df_out_read_types_every_column: pd.DataFrame,
) -> None:
    """Read types every column with present value."""
    df_out = df_out_read_types_every_column

    assert not df_out.isna().any().any()


def test_read_rejects_a_record_with_the_wrong_field_count(monkeypatch: pytest.MonkeyPatch) -> None:
    """A record that is not seven fields fails loudly instead of shifting columns."""
    _serve(monkeypatch, list_lines=["20261204", "A1MDA315;C;E;20270115;315.0;28.13"])

    with pytest.raises(ValueError, match="line 2: 6 fields"):
        EquitiesOptionReferencePremiumsReader(date(2026, 12, 4)).read()


def test_read_rejects_a_first_line_that_is_not_a_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first line must be the AAAAMMDD reference date."""
    _serve(monkeypatch, list_lines=["A1MDA315;C;E;20270115;315.0;28.13;50.9"])

    with pytest.raises(ValueError, match="does not match"):
        EquitiesOptionReferencePremiumsReader(date(2026, 12, 4)).read()


@pytest.mark.parametrize(
    ("list_lines", "str_match"),
    [(["2026111", *_LINES[1:]], "does not match"), (["20261204"], "no option")],
)
def test_read_rejects_a_truncated_file(
    monkeypatch: pytest.MonkeyPatch, *, list_lines: list[str], str_match: str
) -> None:
    """A date that lost a digit, or a file with only the date, is not a session."""
    _serve(monkeypatch, list_lines=list_lines)

    with pytest.raises(ValueError, match=str_match):
        EquitiesOptionReferencePremiumsReader(date(2026, 12, 4)).read()
