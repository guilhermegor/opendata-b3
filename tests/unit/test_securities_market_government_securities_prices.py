"""Unit tests for the government securities prices reader (``PU{yymmdd}.ex_``).

The rows are verbatim excerpts of a real ``PU261208`` (218 records): an LTN, an LFT, an NTN-B
and an NTN-F. The self-extracting wrapper is rebuilt around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from opendata_b3.search_trading_session import securities_market_government_securities_prices as m
from opendata_b3.search_trading_session.securities_market_government_securities_prices import (
    SecuritiesMarketGovernmentSecuritiesPricesReader,
)


_HEADER = "01;20261208;PUWEB.TXT"
_LINES = [
    "02;100000;LTN;20240118;20270101;991.43290000;991.43290000;991.43290000",
    "02;210100;LFT;20200703;20270301;20456.01440000;20456.01440000;20456.01440000",
    "02;760197;NTN-B;20130626;20270215;140.48560000;140.48560000;140.48560000",
    "02;950199;NTN-F;20260109;20370101;813.47590000;813.47590000;813.47590000",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, list_records: list[str]) -> None:
    """Serve ``list_records`` wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    list_records : list of str
        The text member's lines, header included.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("PUWEB.txt", "\r\n".join(list_records).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("PU261208.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


@pytest.fixture
def str_url_build_url_uses_two_digit_year() -> str:
    """Arrange the case below.

    The URL names ``PU`` + yymmdd + ``.ex_`` under the pregao download endpoint.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).build_url()


def test_build_url_uses_two_digit_year_date_ending_in_filelist_pu261208_ex(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date ending in filelist pu261208 ex."""
    str_url = str_url_build_url_uses_two_digit_year

    assert str_url.endswith("?filelist=PU261208.ex_")


def test_build_url_uses_two_digit_year_date_checking_m_pregao_download_base(
    str_url_build_url_uses_two_digit_year: str,
) -> None:
    """Build url uses two digit year date checking m pregao download base."""
    str_url = str_url_build_url_uses_two_digit_year

    assert m.PREGAO_DOWNLOAD_BASE in str_url


def test_build_url_without_date_raises() -> None:
    """A reader without ``date_ref`` cannot name a file."""
    with pytest.raises(ValueError, match="date_ref"):
        SecuritiesMarketGovernmentSecuritiesPricesReader().build_url()


@pytest.fixture
def df_out_read_types_every_column_and_keeps(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Prices are Decimals with 8 places; codes keep their text; dates are dates.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, list_records=[_HEADER, *_LINES])
    return SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).read()


def test_read_types_every_column_and_keeps_scale_counting_out(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale counting out."""
    df_out = df_out_read_types_every_column_and_keeps

    assert len(df_out) == len(_LINES)


def test_read_types_every_column_and_keeps_scale_with_the_descricao_do_titulo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with the descricao do titulo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DESCRICAO_DO_TITULO"].tolist() == ["LTN", "LFT", "NTN-B", "NTN-F"]


def test_read_types_every_column_and_keeps_scale_with_the_codigo_do_titulo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with the codigo do titulo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["CODIGO_DO_TITULO"].tolist()[0] == "100000"


def test_read_types_every_column_and_keeps_scale_with_the_tipo_de_registro_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with the tipo de registro values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["TIPO_DE_REGISTRO"].unique().tolist() == ["02"]


def test_read_types_every_column_and_keeps_with_data_de_emissao_do_of_the_first_row(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with data de emissao do of the first row."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_DE_EMISSAO_DO_TITULO"].iloc[0] == date(2024, 1, 18)


def test_read_types_every_column_and_with_data_de_vencimento_do_of_the_fourth_row(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and with data de vencimento do of the fourth row."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_DE_VENCIMENTO_DO_TITULO"].iloc[3] == date(2037, 1, 1)


def test_read_types_every_column_and_keeps_scale_with_the_valor_de_mercado_em_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with the valor de mercado em values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["VALOR_DE_MERCADO_EM_PU"].tolist()[1] == Decimal("20456.01440000")


def test_read_types_every_column_and_keeps_scale_with_the_valor_de_mercado_em_values_2(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with the valor de mercado em values 2."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["VALOR_DE_MERCADO_EM_PU_PARA_D_MAIS_1"].tolist()[2] == Decimal("140.48560000")


def test_read_types_every_column_and_keeps_scale_with_present_value(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps scale with present value."""
    df_out = df_out_read_types_every_column_and_keeps

    assert not df_out[list(df_out.columns[:8])].isna().any().any()


def test_read_without_the_header_record_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file not opening with the ``01`` header is not the documented layout."""
    _serve(monkeypatch, list_records=_LINES)

    with pytest.raises(ValueError, match="header"):
        SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).read()


def test_read_with_a_short_record_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A price record with fewer than the 8 documented fields fails loudly."""
    _serve(monkeypatch, list_records=[_HEADER, "02;100000;LTN;20240118"])

    with pytest.raises(ValueError, match="8 fields"):
        SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).read()


def test_each_price_lands_in_its_own_column(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real rows repeat one price three times, so a synthetic row pins the order."""
    _serve(
        monkeypatch,
        list_records=[_HEADER, "02;100000;LTN;20240118;20270101;1.10000000;2.20000000;3.30000000"],
    )

    df_out = SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).read()

    assert [str(value) for value in df_out.iloc[0, 5:8]] == [
        "1.10000000",
        "2.20000000",
        "3.30000000",
    ]


def test_header_of_another_session_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stale file is not returned as the requested session."""
    _serve(monkeypatch, list_records=[_HEADER, *_LINES])

    with pytest.raises(ValueError, match="not for session 20261209"):
        SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 9)).read()


def test_header_without_price_records_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A truncated file is not an empty session."""
    _serve(monkeypatch, list_records=[_HEADER])

    with pytest.raises(ValueError, match="no price record"):
        SecuritiesMarketGovernmentSecuritiesPricesReader(date(2026, 12, 8)).read()
