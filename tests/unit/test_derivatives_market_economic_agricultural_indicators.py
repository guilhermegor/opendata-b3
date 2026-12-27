"""Unit tests for the economic and agricultural indicators reader (``ID{yymmdd}.ex_``).

The rows are verbatim excerpts of a real ``ID261207`` (5,133 records): a value with 2 decimals,
one with 0 decimals, a negative one and one with 11 decimals. The self-extracting wrapper is
rebuilt around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3.search_trading_session import (  # noqa: E501
    derivatives_market_economic_agricultural_indicators as module,
)
from opendata_b3.search_trading_session.derivatives_market_economic_agricultural_indicators import (  # noqa: E501
    DerivativesMarketEconomicAgriculturalIndicatorsReader,
)


_FILLER = " " * 36
_LINES = [
    "0000010010120261204BBIROL                     +00000000000000002784130002" + _FILLER,
    "0000090010120261204BVIBOVESPA                 +00000000000000000017028400" + _FILLER,
    "0000170010120261204DEDE28-T10                 +00000000000000000106046804" + _FILLER,
    "0020010010120261207RTE1TN4-AJ                 -00000000000000000001340111" + _FILLER,
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("Indic.txt", "\r\n".join(_LINES).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("ID261207.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def _parse(str_line: str) -> list[str]:
    reader = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7))
    return reader._parse_line(
        str_line, int_row=1, list_out_cols=list(reader.cls_contract.tuple_required)
    )


@pytest.mark.parametrize(
    "str_line",
    [
        _LINES[0][:-1],  # wrong width
        _LINES[0][:71] + "0x" + _FILLER,  # non-numeric decimals
        _LINES[0][:71] + "99" + _FILLER,  # decimals beyond the 24 value digits
        _LINES[0][:46] + "*" + _LINES[0][47:],  # bad sign
    ],
)
def test_parse_line_rejects_malformed_record(str_line: str) -> None:
    """Width, decimal-count and sign violations raise instead of corrupting the value."""
    with pytest.raises(ValueError, match=r"^line 1: "):
        _parse(str_line)


def test_url_names_the_dated_file() -> None:
    """The URL names ``ID`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    reader = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7))
    assert reader.build_url().endswith("?filelist=ID261207.ex_")


def test_url_uses_the_pregao_download_base() -> None:
    """The URL names ``ID`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    reader = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7))
    assert module.PREGAO_DOWNLOAD_BASE in reader.build_url()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_line() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert len(df_out) == len(_LINES)


@pytest.mark.usefixtures("_patch_download")
def test_read_applies_the_sign_and_scale_of_each_record() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["VALOR_DO_INDICADOR_NA_DATA"].tolist() == [
        Decimal("278413.00"),
        Decimal("170284"),
        Decimal("106.0468"),
        Decimal("-0.00000013401"),
    ]


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_decimal_places_of_each_record() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert [format(val, "f") for val in df_out["VALOR_DO_INDICADOR_NA_DATA"]] == [
        "278413.00",
        "170284",
        "106.0468",
        "-0.00000013401",
    ]


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_number_of_decimals() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["NUMERO_DE_DECIMAIS_DO_VALOR"].tolist() == [2, 0, 4, 11]


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_data_de_geracao_do_arquivo_value_of_row_3() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[3] == date(2026, 12, 7)


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_a_hyphenated_indicator_code() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["CODIGO_DO_INDICADOR"].tolist()[3] == "E1TN4-AJ"


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_indicator_groups() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["GRUPO_DO_INDICADOR"].tolist() == ["BB", "BV", "DE", "RT"]


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_leading_zeros_in_the_transaction_id() -> None:
    """The value is digits / 10**decimals per record; sign kept; source column names."""
    df_out = DerivativesMarketEconomicAgriculturalIndicatorsReader(date(2026, 12, 7)).read()
    assert df_out["IDENTIFICACAO_DA_TRANSACAO"].tolist()[0] == "000001"
