"""Unit tests for the BDI most traded forward-market equities reader (``Forward``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against the rows of a live
response (session 2026-12-09). The excerpt keeps the source's irregularities: each row carries an
eighth value with no column, the names are padded with spaces and the share has 16 digits.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_FORWARDS_MOST_TRADED
from opendata_b3._internal.utils.retry import LogEmitter
from opendata_b3.daily_bulletin import BdiDerivativesForwardsMostTradedReader


_DATE = date(2026, 12, 9)
_COLUMNS = ["TckrSymb", "Cod", "Term", "Closing", "TradQty", "VlmTradedDay", "Part"]
_RAW_ROWS = (
    '[["INVESTOUTIL CI","CI",47,122.03,50000,6101.5,0.6488451400006671,null],'
    '["ENEVA       ON      NM","ON      NM",35,28.05,244000,6844.2,3.1663642832032544,null],'
    '["XPETFACWI   CI","CI",181,19.4,300597,5831.5818,3.90081805097561,null],'
    '["TENDA       ON      NM","ON      NM",124,15.02,620000,9312.4,8.045679736008271,null],'
    '["VIBRA       ON      NM","ON      NM",120,33.88,3077000,104248.76000000001,'
    "39.929929915641054,null]]"
)

# Verbatim rows of the session 2026-11-30: one trade, two COD values.
_NOV_PAIR = (
    '[["NVIDIA CORP DRN ED","DRN '
    'ED",91,18.01,114100,2054.9410000000003,5.2417884008089155,null],'
    '["NVIDIA CORP DRN ED","DRN",91,18.01,114100,2054.9410000000003,5.254050131282181,null]]'
)
# Verbatim rows of the session 2026-12-07: one trade, two COD values.
_DEC_PAIR = (
    '[["PETROBRAS   PN  ED  N2","PN  ED  '
    'N2",16,42.91,125500,5385.205,2.699678318808133,null],'
    '["PETROBRAS   PN  ED  N2","PN      N2",16,42.91,125500,5385.205,2.699794471423268,null]]'
)
# Verbatim rows of the session 2026-12-08: one asset, two maturities.
_TWO_MATURITIES = (
    '[["VALE        ON      NM","ON      NM",64,59.86,43000,2573.98,1.147009240093041,null],'
    '["VALE        ON      NM","ON      NM",20,58.98,43000,2536.14,1.1470092400930414,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows for every page number, as the real endpoint does.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {_RAW_ROWS}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiDerivativesForwardsMostTradedReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's Forward table for the requested session."""
    str_url = BdiDerivativesForwardsMostTradedReader(_DATE).build_url(1)
    assert "/Forward/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's Forward table for the requested session."""
    str_url = BdiDerivativesForwardsMostTradedReader(_DATE).build_url(1)
    assert "/2026-12-09/2026-12-09/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiDerivativesForwardsMostTradedReader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Five rows, five distinct tickers — the echoed pages are never requested."""
    assert len(df_out) == 5


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """Five rows, five distinct tickers — the echoed pages are never requested."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_FORWARDS_MOST_TRADED.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_term_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert str(df_out["TERM"].dtype) == "Int64"


def test_read_types_trad_qty_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"


def test_read_keeps_the_term_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert df_out["TERM"].iloc[0] == 47


def test_read_keeps_the_trad_qty_value_of_row_4(df_out: pd.DataFrame) -> None:
    """The frame carries the seven source columns, the eighth unnamed value dropped."""
    assert df_out["TRAD_QTY"].iloc[4] == 3077000


def test_read_keeps_the_tckr_symb_value_of_row_1(df_out: pd.DataFrame) -> None:
    """The ticker and class keep B3's own padding — no data is rewritten."""
    assert df_out["TCKR_SYMB"].iloc[1] == "ENEVA       ON      NM"


def test_read_keeps_the_cod_value_of_row_1(df_out: pd.DataFrame) -> None:
    """The ticker and class keep B3's own padding — no data is rewritten."""
    assert df_out["COD"].iloc[1] == "ON      NM"


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_FORWARDS_MOST_TRADED.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = set(BdiDerivativesForwardsMostTradedReader.dict_dtypes) | set(
        BdiDerivativesForwardsMostTradedReader.list_decimal_cols
    )
    assert set_source_cols == set_declared


def test_closing_price_is_exact(df_out: pd.DataFrame) -> None:
    """Closing price, volume and share equal the source's printed digits — no float noise."""
    sr_last = df_out.iloc[4]
    assert sr_last["CLOSING"] == Decimal("33.88")


def test_traded_volume_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """Closing price, volume and share equal the source's printed digits — no float noise."""
    sr_last = df_out.iloc[4]
    assert sr_last["VLM_TRADED_DAY"] == Decimal("104248.76000000001")


def test_share_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """Closing price, volume and share equal the source's printed digits — no float noise."""
    sr_last = df_out.iloc[4]
    assert sr_last["PART"] == Decimal("39.929929915641054")


def test_read_returns_part_as_decimals(df_out: pd.DataFrame) -> None:
    """Closing price, volume and share equal the source's printed digits — no float noise."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PART"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_forwards_most_traded").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert (
        daily_bulletin.BdiDerivativesForwardsMostTradedReader
        is BdiDerivativesForwardsMostTradedReader
    )


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesForwardsMostTradedReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesForwardsMostTradedReader")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_closing_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXX       ON      NM","ON      NM",30,64.50,100,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesForwardsMostTradedReader(_DATE).read()
    assert str(df_out["CLOSING"].iloc[0]) == "64.50"


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_vlm_traded_day_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXX       ON      NM","ON      NM",30,64.50,100,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesForwardsMostTradedReader(_DATE).read()
    assert str(df_out["VLM_TRADED_DAY"].iloc[0]) == "1.10"


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_part_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXX       ON      NM","ON      NM",30,64.50,100,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesForwardsMostTradedReader(_DATE).read()
    assert df_out["PART"].iloc[0] == Decimal("0.123456789012345678")


def _read_logging(
    monkeypatch: pytest.MonkeyPatch, *, str_rows: str
) -> tuple[pd.DataFrame, list[str]]:
    """Read the given raw rows and collect the warnings the reader logs.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to swap the served rows.
    str_rows : str
        The raw ``values`` array to serve.

    Returns
    -------
    tuple of (pandas.DataFrame, list of str)
        The frame and the warning messages.
    """
    monkeypatch.setattr(f"{__name__}._RAW_ROWS", str_rows)
    cls_logger = Mock(spec=LogEmitter)
    df_out = BdiDerivativesForwardsMostTradedReader(_DATE, cls_logger=cls_logger).read()
    list_warnings = [
        cls_call.args[0]
        for cls_call in cls_logger.log_message.call_args_list
        if cls_call.kwargs["str_level"] == "warning"
    ]
    return df_out, list_warnings


@pytest.mark.parametrize(
    ("str_rows", "str_asset"),
    [(_NOV_PAIR, "NVIDIA CORP DRN ED"), (_DEC_PAIR, "PETROBRAS   PN  ED  N2")],
)
@pytest.mark.usefixtures("_patch_download")
def test_a_row_repeated_under_two_codes_is_kept(
    monkeypatch: pytest.MonkeyPatch, *, str_rows: str, str_asset: str
) -> None:
    """One warning names the asset; both rows come back as served.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to swap the served rows.
    str_rows : str
        The two real rows.
    str_asset : str
        The asset the warning must name.
    """
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=str_rows)
    list_served = [list_row[:7] for list_row in json.loads(str_rows, parse_float=Decimal)]
    assert df_out.iloc[:, :7].to_numpy().tolist() == list_served


@pytest.mark.parametrize(
    ("str_rows", "str_asset"),
    [(_NOV_PAIR, "NVIDIA CORP DRN ED"), (_DEC_PAIR, "PETROBRAS   PN  ED  N2")],
)
@pytest.mark.usefixtures("_patch_download")
def test_a_row_repeated_under_two_codes_warns_once(
    monkeypatch: pytest.MonkeyPatch, *, str_rows: str, str_asset: str
) -> None:
    """One warning names the asset; both rows come back as served.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to swap the served rows.
    str_rows : str
        The two real rows.
    str_asset : str
        The asset the warning must name.
    """
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=str_rows)
    assert len(list_warnings) == 1


@pytest.mark.parametrize(
    ("str_rows", "str_asset"),
    [(_NOV_PAIR, "NVIDIA CORP DRN ED"), (_DEC_PAIR, "PETROBRAS   PN  ED  N2")],
)
@pytest.mark.usefixtures("_patch_download")
def test_the_warning_names_the_repeated_asset(
    monkeypatch: pytest.MonkeyPatch, *, str_rows: str, str_asset: str
) -> None:
    """One warning names the asset; both rows come back as served.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to swap the served rows.
    str_rows : str
        The two real rows.
    str_asset : str
        The asset the warning must name.
    """
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=str_rows)
    assert str_asset in list_warnings[0]


@pytest.mark.usefixtures("_patch_download")
def test_one_asset_in_two_maturities_keeps_both_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """Different terms are different trades."""
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=_TWO_MATURITIES)
    assert len(df_out) == 2


@pytest.mark.usefixtures("_patch_download")
def test_one_asset_in_two_maturities_repeats_the_symbol(monkeypatch: pytest.MonkeyPatch) -> None:
    """Different terms are different trades."""
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=_TWO_MATURITIES)
    assert not df_out["TCKR_SYMB"].is_unique


@pytest.mark.usefixtures("_patch_download")
def test_one_asset_in_two_maturities_does_not_warn(monkeypatch: pytest.MonkeyPatch) -> None:
    """Different terms are different trades."""
    df_out, list_warnings = _read_logging(monkeypatch, str_rows=_TWO_MATURITIES)
    assert list_warnings == []


@pytest.mark.parametrize(("str_second", "int_warnings"), [("null", 1), ("18.01", 0)])
@pytest.mark.usefixtures("_patch_download")
def test_a_null_neither_hides_nor_invents_a_repetition(
    monkeypatch: pytest.MonkeyPatch,
    *,
    str_second: str,
    int_warnings: int,
) -> None:
    """Synthetic rows: two nulls are equal, a null and a price are not.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to swap the served rows.
    str_second : str
        The second row's closing price, as JSON.
    int_warnings : int
        Warnings expected.
    """
    str_rows = f'[["X","ON",30,null,100,1.1,0.5],["X","ON ED",30,{str_second},100,1.1,0.4]]'
    _, list_warnings = _read_logging(monkeypatch, str_rows=str_rows)

    assert len(list_warnings) == int_warnings
