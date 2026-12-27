"""Tests for the price report reader (BVBG.086.01, ``PR{yymmdd}.zip``).

``tests/fixtures/price_report_PR_sample.zip`` is a 10-record slice of a genuine ``PR261207.zip``
with its real shape (a ZIP holding a ZIP holding a UTF-8 XML with a byte-order mark). Its declared
``TtlNbOfMsg``/``NbOfMsg`` were set to 10 to match the slice; every record is untouched. The slice
keeps the file's irregularities:

- ``FLRYA166`` (first record of the file): an option with no bid/ask and no adjustment;
- ``PETR4T`` twice: a term-market instrument sent once per ``DaysToSttlm`` (150 and 197);
- ``BGIF27``: a future dated ``2026-12-08`` inside the 2026-12-07 file;
- ``PACB11``: the only kind of record carrying non-regular-session counts and volumes;
- ``JAPZ26``: prices in ``JPY``; ``DAIK37Q40``: negative prices; ``ICFZ26``: prices in ``USD``;
- ``OC1F31``: an adjusted quote in rate terms, no market-data stream, no price;
- ``DIRRM115``: attributes holding nothing but the open interest.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import re
import zipfile

from _downloads import serve_downloads
import pandas as pd
import pytest

from opendata_b3._internal.config.contracts import PRICE_REPORT
from opendata_b3.search_trading_session import PriceReportReader


_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "price_report_PR_sample.zip"
_SESSION = date(2026, 12, 7)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the download seam to drop the real sample ``PR.zip`` where the reader expects it."""
    serve_downloads(monkeypatch, fn_answer=lambda _url: _FIXTURE.read_bytes())


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Read the sample once per test."""
    return PriceReportReader(_SESSION).read()


def _row(df_all: pd.DataFrame, *, str_ticker: str) -> pd.Series:
    """Return the single row of ``str_ticker``."""
    df_hit = df_all[df_all["TCKR_SYMB"] == str_ticker]
    assert len(df_hit) == 1, str_ticker
    return df_hit.iloc[0]


def test_build_url_is_date_addressed() -> None:
    """The download URL carries the session date as ``PR{yymmdd}.zip``."""
    assert PriceReportReader(_SESSION).build_url().endswith("filelist=PR261207.zip")


def test_read_yields_one_row_per_record_and_stamps_provenance_with_10_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read yields one row per record and stamps provenance with 10 rows."""
    assert len(df_out) == 10


def test_read_yields_one_row_per_record_and_stamps_provenance_with_the_source_key(
    df_out: pd.DataFrame,
) -> None:
    """Read yields one row per record and stamps provenance with the source key."""
    assert (df_out["source_key"] == "price_report").all()


@pytest.mark.parametrize("str_col", PRICE_REPORT.PROVENANCE_COLUMNS)
def test_read_yields_one_row_per_record_and_stamps_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read yields one row per record and stamps checking col for each col."""
    assert str_col in df_out.columns


@pytest.mark.parametrize("str_col", PRICE_REPORT.tuple_required)
def test_read_yields_one_row_per_record_and_stamps_with_df_out_notna_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read yields one row per record and stamps with df out notna for each col."""
    assert df_out[str_col].notna().all(), str_col


def test_read_yields_one_row_per_record_and_stamps_provenance_with_othr_id_tp(
    df_out: pd.DataFrame,
) -> None:
    """Read yields one row per record and stamps provenance with othr id tp."""
    assert (df_out["OTHR_ID_TP"] == "8").all()


def test_read_yields_one_row_per_record_and_stamps_provenance_with_mkt_idr_cd(
    df_out: pd.DataFrame,
) -> None:
    """Read yields one row per record and stamps provenance with mkt idr cd."""
    assert (df_out["MKT_IDR_CD"] == "BVMF").all()


def test_trade_date_is_per_record_with_trad_dt(df_out: pd.DataFrame) -> None:
    """Trade date is per record with trad dt."""
    assert _row(df_out, str_ticker="BGIF27")["TRAD_DT"] == date(2026, 12, 8)


def test_trade_date_is_per_record_with_trad_dt_tckr_symb(df_out: pd.DataFrame) -> None:
    """Trade date is per record with trad dt tckr symb."""
    assert (df_out[df_out["TCKR_SYMB"] != "BGIF27"]["TRAD_DT"] == _SESSION).all()


@pytest.mark.parametrize("str_col", PriceReportReader.list_decimal_cols)
def test_amounts_and_quantities_are_exact_decimals(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Prices, volumes and quantities are ``Decimal``."""
    assert all(isinstance(val, Decimal) for val in df_out[str_col].dropna())


@pytest.mark.parametrize(
    ("str_ticker", "str_col", "str_value"),
    [
        ("JAPZ26", "ADJSTD_VAL_CTRCT", "-90.731642736"),
        ("JAPZ26", "ADJSTD_QT", "160209.365"),
        ("FLRYA166", "INTL_FIN_VOL", "892.45"),
    ],
)
def test_amounts_keep_the_digits_the_file_sent(
    df_out: pd.DataFrame, *, str_ticker: str, str_col: str, str_value: str
) -> None:
    """The digits the file sent survive."""
    assert _row(df_out, str_ticker=str_ticker)[str_col] == Decimal(str_value)


@pytest.fixture
def row_neg_negative_prices_are_kept_as_sent(df_out: pd.DataFrame) -> object:
    """Arrange the case below.

    Some instruments (spreads) trade at a negative price; it is not clamped or dropped.

    Parameters
    ----------
    df_out : pd.DataFrame
        Input of the arrangement.

    Returns
    -------
    object
        row_neg, as arranged.
    """
    return _row(df_out, str_ticker="DAIK37Q40")


def test_negative_prices_are_kept_as_sent_with_min_pric(
    row_neg_negative_prices_are_kept_as_sent: object,
) -> None:
    """Negative prices are kept as sent with min pric."""
    row_neg = row_neg_negative_prices_are_kept_as_sent

    assert row_neg["MIN_PRIC"] == Decimal("-0.115")


def test_negative_prices_are_kept_as_sent_with_min_trad_lmt(
    row_neg_negative_prices_are_kept_as_sent: object,
) -> None:
    """Negative prices are kept as sent with min trad lmt."""
    row_neg = row_neg_negative_prices_are_kept_as_sent

    assert row_neg["MIN_TRAD_LMT"] == Decimal("-4.115")


@pytest.fixture
def list_ccy(df_out: pd.DataFrame) -> list:
    """List the currency columns.

    Parameters
    ----------
    df_out : pd.DataFrame
        The frame.

    Returns
    -------
    list
        Column names ending in ``_CCY``.
    """
    return [str_col for str_col in df_out.columns if str_col.endswith("_CCY")]


def test_there_is_a_currency_column_per_amount(list_ccy: list) -> None:
    """The frame has 22 currency columns."""
    assert len(list_ccy) == 22


def test_each_currency_is_null_with_its_amount(df_out: pd.DataFrame, *, list_ccy: list) -> None:
    """``<COL>_CCY`` is null with its amount."""
    df_amounts = df_out[[str_col.removesuffix("_CCY") for str_col in list_ccy]]

    assert (df_out[list_ccy].isna().to_numpy() == df_amounts.isna().to_numpy()).all()


def test_each_currency_is_a_code(df_out: pd.DataFrame, *, list_ccy: list) -> None:
    """``<COL>_CCY`` is the attribute, not the element text."""
    series_codes = pd.Series(df_out[list_ccy].to_numpy().ravel()).dropna()

    assert series_codes.str.fullmatch(r"[A-Z]{3}").all()


@pytest.mark.parametrize(
    ("str_ticker", "str_col", "str_code"),
    [
        ("JAPZ26", "LAST_PRIC_CCY", "JPY"),
        ("ICFZ26", "LAST_PRIC_CCY", "USD"),
        ("FLRYA166", "NTL_FIN_VOL_CCY", "BRL"),
        ("FLRYA166", "INTL_FIN_VOL_CCY", "USD"),
    ],
)
def test_the_currency_of_a_record(
    df_out: pd.DataFrame, *, str_ticker: str, str_col: str, str_code: str
) -> None:
    """Each record names the currency it was sent in."""
    assert _row(df_out, str_ticker=str_ticker)[str_col] == str_code


@pytest.fixture
def df_term_a_term_instrument_is_one_row(df_out: pd.DataFrame) -> pd.DataFrame:
    """Arrange the case below.

    ``DaysToSttlm`` keeps its text (``150``) and tells apart rows sharing an identifier.

    Parameters
    ----------
    df_out : pd.DataFrame
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_term, as arranged.
    """
    return df_out[df_out["TCKR_SYMB"] == "PETR4T"]


def test_a_term_instrument_is_one_row_per_days_to_with_othr_id_of_the_first_row(
    df_term_a_term_instrument_is_one_row: pd.DataFrame,
) -> None:
    """A term instrument is one row per days to with othr id of the first row."""
    df_term = df_term_a_term_instrument_is_one_row

    assert (df_term["OTHR_ID"] == df_term["OTHR_ID"].iloc[0]).all()


def test_a_term_instrument_is_one_row_per_days_to_with_the_days_to_sttlm_values(
    df_term_a_term_instrument_is_one_row: pd.DataFrame,
) -> None:
    """A term instrument is one row per days to with the days to sttlm values."""
    df_term = df_term_a_term_instrument_is_one_row

    assert df_term["DAYS_TO_STTLM"].tolist() == ["150", "197"]


@pytest.mark.usefixtures("df_term_a_term_instrument_is_one_row")
def test_a_term_instrument_is_one_row_per_days_to_settlement_with_days_to_sttlm(
    df_out: pd.DataFrame,
) -> None:
    """A term instrument is one row per days to settlement with days to sttlm."""
    assert df_out["DAYS_TO_STTLM"].isna().sum() == 8


def test_a_term_instrument_is_one_row_per_days_to_settlement_with_mkt_data_strm_id(
    df_term_a_term_instrument_is_one_row: pd.DataFrame,
) -> None:
    """A term instrument is one row per days to settlement with mkt data strm id."""
    df_term = df_term_a_term_instrument_is_one_row

    assert (df_term["MKT_DATA_STRM_ID"] == "T").all()


def test_fields_a_record_omits_keep_the_one_it_sends(df_out: pd.DataFrame) -> None:
    """The open-interest record keeps its open interest."""
    assert _row(df_out, str_ticker="DIRRM115")["OPN_INTRST"] == Decimal("179400")


def test_fields_a_record_omits_stay_null(df_out: pd.DataFrame) -> None:
    """Optional (``[0..1]``) fields missing from a record are null on its row only."""
    series_row = _row(df_out, str_ticker="DIRRM115").drop(
        ["TRAD_DT", "TCKR_SYMB", "OTHR_ID", "OTHR_ID_TP", "MKT_IDR_CD"]
    )

    assert series_row.filter(regex="^(?!OPN_INTRST$)[A-Z_]+$").isna().all()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [("ADJSTD_QT_TAX", Decimal("14.157")), ("PRVS_ADJSTD_QT_STIN", "U")],
)
def test_the_rate_record_keeps_its_fields(
    df_out: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """The rate record keeps what it sends."""
    assert _row(df_out, str_ticker="OC1F31")[str_col] == expected


@pytest.mark.parametrize("str_col", ["MKT_DATA_STRM_ID", "LAST_PRIC"])
def test_the_rate_record_has_nulls_where_it_omits(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The rate record omits these."""
    assert pd.isna(_row(df_out, str_ticker="OC1F31")[str_col])


@pytest.fixture
def list_cols_non_regular_session_figures_exist_only(df_out: pd.DataFrame) -> list:
    """Arrange the case below.

    Counts and volumes of the non-regular session appear on the one record that has them.

    Parameters
    ----------
    df_out : pd.DataFrame
        Input of the arrangement.

    Returns
    -------
    list
        list_cols, as arranged.
    """
    return [
        "NON_RGLR_TXS_QTY",
        "NON_RGLR_TRADD_CTRCTS",
        "NTL_NON_RGLR_VOL",
        "INTL_NON_RGLR_VOL",
    ]


def test_non_regular_session_figures_exist_only_checking_out_list_cols_notna_sum(
    list_cols_non_regular_session_figures_exist_only: list, *, df_out: pd.DataFrame
) -> None:
    """Non regular session figures exist only checking out list cols notna sum."""
    list_cols = list_cols_non_regular_session_figures_exist_only

    assert df_out[list_cols].notna().sum(axis=1).tolist() == [0, 0, 0, 0, 4, 0, 0, 0, 0, 0]


@pytest.mark.usefixtures("list_cols_non_regular_session_figures_exist_only")
def test_non_regular_session_figures_exist_only_where_sent_with_ntl_non_rglr_vol(
    df_out: pd.DataFrame,
) -> None:
    """Non regular session figures exist only where sent with ntl non rglr vol."""
    assert _row(df_out, str_ticker="PACB11")["NTL_NON_RGLR_VOL"] == Decimal("1179.47")


def _serve_edited(monkeypatch: pytest.MonkeyPatch, *, fn_edit: Callable[[str], str]) -> None:
    """Serve the sample archive with its XML text passed through ``fn_edit``."""
    with zipfile.ZipFile(_FIXTURE) as cls_outer:
        bytes_inner = cls_outer.read("PR261207.zip")
    with zipfile.ZipFile(io.BytesIO(bytes_inner)) as cls_inner:
        str_name = cls_inner.namelist()[0]
        str_xml = fn_edit(cls_inner.read(str_name).decode("utf-8-sig"))
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as cls_inner:
        cls_inner.writestr(str_name, str_xml)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as cls_outer:
        cls_outer.writestr("PR261207.zip", buf_inner.getvalue())

    serve_downloads(monkeypatch, fn_answer=lambda _url: buf_outer.getvalue())


def test_a_file_missing_records_it_declares_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A download cut at a record boundary still parses, so the declared count must catch it."""
    _serve_edited(
        monkeypatch,
        fn_edit=lambda str_xml: re.sub(
            r"\s*<BizGrp>(?:(?!</BizGrp>).)*</BizGrp>(?=\s*</Xchg>)", "", str_xml, flags=re.S
        ),
    )

    with pytest.raises(ValueError, match="declares 10 records but holds 9"):
        PriceReportReader(_SESSION).read()


def _strip_records(str_xml: str) -> str:
    """Remove every record group and declare a count of zero.

    Parameters
    ----------
    str_xml : str
        The sample document.

    Returns
    -------
    str
        The edited document.
    """
    str_xml = re.sub(r"\s*<BizGrp>.*</BizGrp>", "", str_xml, flags=re.S)
    return re.sub(r"<(TtlNbOfMsg|NbOfMsg)>\d+<", r"<\1>0<", str_xml)


def test_a_file_with_no_record_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zero ``PricRpt`` is a bad file, not an empty session, even when it declares none."""
    _serve_edited(monkeypatch, fn_edit=_strip_records)

    with pytest.raises(ValueError, match="no PricRpt"):
        PriceReportReader(_SESSION).read()
