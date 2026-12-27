"""Unit tests for the tradable security list reader (``SecurityList{yymmdd}.zip``).

The rows are excerpts of the real ``SecurityList_261207-050002.csv`` (71-column FIX-tag header).
B3 serves a ZIP holding a ZIP with a CSV and a JSON; the wrapper is rebuilt here, JSON included,
to prove it is ignored.

The header and rows are verbatim from the real ``SecurityList_261207-050002.csv`` (pure ASCII, no
BOM, LF).

``Decimal`` equality ignores the exponent, so the scales are pinned explicitly.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
import zipfile

from _fakes import zip_bytes
import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3._internal.config.contracts.search_trading_session import TRADABLE_SECURITY_LIST
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3.search_trading_session import TradableSecurityListReader


_COLUMNS = TRADABLE_SECURITY_LIST.tuple_required

_ROW_FUT = {
    "Symbol": "DI1F29",
    "SecurityID": "146687",
    "ApplID": "MBO003/MBP103/TOB203",
    "MaturityDate": "2029-01-02",
    "IssueDate": "2014-06-03",
    "ContractMultiplier": "1",
    "SettlDate": "2029-01-02",
    "MinPriceIncrement": "0.005",
    "MinOrderQty": "1",
    "MaxOrderQty": "50000",
    "SecurityValidityTimestamp": "2028-12-28 21:10:59.000",
    "OptPayoutType": "0",
    "ISINNumber": "BRBMEFD1I4K2",
    "ClearingHouseID": "14668",
}
_ROW_SPOT = {
    "Symbol": "CFSD",
    "SecurityID": "300011",
    "MaturityDate": "9999-12-31",
    "IssueDate": "1997-03-06",
    "StrikePrice": "5500.25",
    "ContractMultiplier": "100",
    "SettlDate": "9999-12-31",
    "MinPriceIncrement": "0.01",
    "SecurityValidityTimestamp": "2100-12-31 20:00:00.000",
}


def _csv(list_rows: list[dict[str, str]]) -> str:
    """Render ``list_rows`` as the quoted 71-column CSV B3 ships (blank for absent fields)."""
    list_tags = [str_tag.strip('"') for str_tag in _REAL_HEADER.split(",")]
    list_lines = [_REAL_HEADER]
    list_lines += [",".join(f'"{d.get(c, "")}"' for c in list_tags) for d in list_rows]
    return "\n".join(list_lines) + "\n"


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve two rows wrapped as B3 serves them: ZIP > ZIP > CSV + JSON.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("SecurityList_261207-050002.csv", _csv([_ROW_FUT, _ROW_SPOT]))
        zip_inner.writestr("SecurityList_261207-050002.json", "[]")
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("SecurityList261207.zip", buf_inner.getvalue())

    serve(monkeypatch, fn_body=lambda _url: buf_outer.getvalue())


def test_contract_is_the_71_column_header_has_71_columns() -> None:
    """Contract is the 71 column header has 71 columns."""
    int_columns_of_the_tradable_list_header = 71
    assert len(_COLUMNS) == int_columns_of_the_tradable_list_header


def test_contract_is_the_71_column_header_naming_opt_payout_type() -> None:
    """Contract is the 71 column header naming opt payout type."""
    assert "OPT_PAYOUT_TYPE" in _COLUMNS


def test_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``SecurityList`` + yymmdd + ``.zip``."""
    str_url = TradableSecurityListReader(date(2026, 12, 7)).build_url()

    assert str_url.endswith("?filelist=SecurityList261207.zip")


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    Prices are Decimal, sentinels survive as dates, ids keep text, all 71 columns arrive.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return TradableSecurityListReader(date(2026, 12, 7)).read()


def test_read_types_decimals_dates_and_keeps_all_columns_returns_2_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all columns returns 2 rows."""
    int_rows_of_the_future_and_the_spot = 2
    assert len(df_out) == int_rows_of_the_future_and_the_spot


def test_read_keeps_every_source_column(
    df_out: pd.DataFrame,
) -> None:
    """Read keeps every source column."""
    assert set(_COLUMNS) <= set(df_out.columns)


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("MIN_PRICE_INCREMENT", [Decimal("0.005"), Decimal("0.01")]),
        ("MATURITY_DATE", [date(2029, 1, 2), date(9999, 12, 31)]),
    ],
)
def test_read_types_decimals_dates_and_keeps_all_reads_each_column_as_sent(
    df_out: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Read types decimals dates and keeps all reads each column as sent."""
    assert df_out[str_col].tolist() == expected


def test_read_types_decimals_dates_and_keeps_all_strike_price_of_the_second_row_is_5500_25(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all strike price of the second row is 5500 25."""
    assert df_out["STRIKE_PRICE"].iloc[1] == Decimal("5500.25")


def test_read_min_price_increment_keeps_the_source_scale(df_out: pd.DataFrame) -> None:
    """Read min price increment keeps the source scale."""
    assert [d.as_tuple().exponent for d in df_out["MIN_PRICE_INCREMENT"]] == [-3, -2]


def test_the_strike_price_keeps_two_decimal_places(
    df_out: pd.DataFrame,
) -> None:
    """The strike price keeps two decimal places."""
    int_exponent_of_two_decimal_places = -2
    assert df_out["STRIKE_PRICE"].iloc[1].as_tuple().exponent == int_exponent_of_two_decimal_places


@pytest.mark.parametrize(
    ("str_col", "expected"), [("APPL_ID", "MBO003/MBP103/TOB203"), ("OPT_PAYOUT_TYPE", "0")]
)
def test_read_types_decimals_dates_and_keeps_all_reads_each_expected_value(
    df_out: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Read types decimals dates and keeps all reads each expected value."""
    assert df_out[str_col].iloc[0] == expected


def test_read_types_decimals_dates_and_keeps_all_max_order_qty_of_the_first_row_is_50000(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all max order qty of the first row is 50000."""
    int_first_row_max_order_quantity_in_input = 50000
    assert df_out["MAX_ORDER_QTY"].iloc[0] == int_first_row_max_order_quantity_in_input


@pytest.mark.parametrize(
    ("str_col", "expected"), [("NO_LEGS", "Int64"), ("PUT_OR_CALL", "string")]
)
def test_read_types_decimals_dates_and_keeps_all_columns_types_each_column(
    df_out: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Read types decimals dates and keeps all columns types each column."""
    assert df_out[str_col].dtype == expected


_REAL_HEADER = (
    '"Symbol","SecurityID","SecurityIDSource","SecurityExchange","NoApplIDs","ApplID","PutOrC'
    'all","Product","CFICode","SecurityGroup","SecurityType","SecuritySubType","MaturityMonth'
    'Year","MaturityDate","IssueDate","CountryOfIssue","StrikePrice","StrikeCurrency","Exerci'
    'seStyle","ContractMultiplier","SecurityDesc","ContractSettlMonth","DatedDate","SettlType'
    '","SettlDate","PriceDivisor","MinPriceIncrement","TickSizeDenominator","MinOrderQty","Ma'
    'xOrderQty","MultiLegModel","MultiLegPriceMethod","IndexPct","NoInstrAttrib","InstrAttrib'
    'Type","InstrAttribValue","StartDate","EndDate","NoUnderlyings","UnderlyingSymbol","Under'
    'lyingSecurityID","UnderlyingSecurityIDSource","UnderlyingSecurityExchange","IndexTheoret'
    'icalQty","Currency","SettlCurrency","SecurityStrategyType","Asset","NoSharesIssued","Sec'
    'urityValidityTimestamp","MarketSegmentID","GovernanceIndicator","CorporateActionEventID"'
    ',"SecurityMatchType","NoLegs","LegSymbol","LegSecurityID","LegSecurityIDSource","LegSecu'
    'rityType","LegSecurityExchange","LegRatioQty","LegSide","NoTickRules","NoLotTypeRules","'
    'LotType","MinLotSize","ImpliedMarketIndicator","MinCrossQty","OptPayoutType","ISINNumber'
    '","ClearingHouseID"'
)
_REAL_EQUITY = (
    '"PETR4","200003061028","8","BVMF","3","MBO053/MBP153/TOB253","","5","EPNNPR","2X","PS","'
    '1004","999912","9999-12-31","2026-08-24","BR","","","","1","PETROBRAS   PN      N2","999'
    '912","","D2","9999-12-31","","0.01","2","100","108930028","","","","2","34/24","1/1","",'
    '"","0","","","","","","BRL","BRL","","PETR","5446501379","9999-12-31 23:59:59.000","82",'
    '"N2","230","","0","","","","","","","","","1","2","100","0","10000","","BRPETRACNPR6",""'
)
_REAL_FUTURE = (
    '"WDOF27","100000219983","8","BVMF","3","MBO011/MBP111/TOB211","","2","FFCCSX","W3","FUT"'
    ',"130","202701","2027-01-04","2024-06-10","BR","","","","10","DOLAR MINI","202701","","D'
    '1","2027-01-04","","0.5","3","1","50000","","","","1","24","1","","","1","DOLF27","20000'
    '1360032","8","BVMF","","BRL","BRL","","WDO","","2026-12-30 22:15:00.000","78","","","","'
    '0","","","","","","","","","1","1","1","0","500","","BRBMEFWDO4W8",""'
)
_REAL_MULTILEG = (
    '"UD:ICF3W810015","810015","8","BVMF","3","MBO005/MBP105/TOB205","","16","MCMUXX","UA","M'
    'LEG","1108","202708","2027-08-13","2026-09-29","BR","","","","","CAFE ARABICA","","","",'
    '"","","0.01","2","1","500","1","3","","1","24","1","","","0","","","","","","USD","","3W'
    '","","","2027-08-13 23:00:00.000","68","","","","3","ICFU27C033000/ICFU27C036000/ICFU27P'
    '028000","400000127374/100000292971/100000292969","8/8/8","FOPT/FOPT/FOPT","BVMF/BVMF/BVM'
    'F","1/-1/-1","1/2/2","","1","1","1","0","","1","",""'
)


def _serve_members(monkeypatch: pytest.MonkeyPatch, *, dict_members: dict[str, str]) -> None:
    """Serve ``dict_members`` as the members of the inner archive (ZIP > ZIP > members).

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    dict_members : dict[str, str]
        Member name to text content.
    """
    bytes_outer = zip_bytes({"SecurityList261207.zip": zip_bytes(dict_members)})
    serve(monkeypatch, fn_body=lambda _url: bytes_outer)


def test_contract_equals_the_verbatim_real_header() -> None:
    """The contract names are the real file's header line in ``UPPER_SNAKE``, in order."""
    list_header = [str_col.strip('"') for str_col in _REAL_HEADER.split(",")]

    assert tuple(map(pascal_to_upper_snake, list_header)) == TRADABLE_SECURITY_LIST.tuple_required


@pytest.fixture
def df_out_real_rows_read_with_lot_rules(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Real equity, future and multi-leg rows parse: lots, NoLegs, a 10-digit share count.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    str_csv = "\n".join([_REAL_HEADER, _REAL_EQUITY, _REAL_FUTURE, _REAL_MULTILEG]) + "\n"
    _serve_members(monkeypatch, dict_members={"SecurityList_261207-050002.csv": str_csv})
    return TradableSecurityListReader(date(2026, 12, 7)).read()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("SYMBOL", ["PETR4", "WDOF27", "UD:ICF3W810015"]),
        ("NO_LOT_TYPE_RULES", [1, 1, 1]),
        ("MIN_LOT_SIZE", [100, 1, 1]),
    ],
)
def test_real_rows_read_with_lot_rules_legs_and_large_counts_reads_each_column_as_sent(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Real rows read with lot rules legs and large counts reads each column as sent."""
    df_out = df_out_real_rows_read_with_lot_rules
    assert df_out[str_col].tolist() == expected


@pytest.mark.parametrize(
    ("str_col", "int_row", "expected"), [("NO_SHARES_ISSUED", 0, 5446501379), ("NO_LEGS", 2, 3)]
)
def test_real_rows_read_with_lot_rules_legs_reads_each_expected_value(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
    *,
    str_col: str,
    int_row: int,
    expected: object,
) -> None:
    """Real rows read with lot rules legs reads each expected value."""
    df_out = df_out_real_rows_read_with_lot_rules
    assert df_out[str_col].iloc[int_row] == expected


@pytest.mark.parametrize(
    ("str_col", "int_row", "expected"),
    [
        ("LEG_SYMBOL", 2, "ICFU27C033000/ICFU27C036000/ICFU27P028000"),
        ("ISINNUMBER", 0, "BRPETRACNPR6"),
    ],
)
def test_real_rows_read_with_lot_rules_legs_and_reads_each_expected_value(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
    *,
    str_col: str,
    int_row: int,
    expected: object,
) -> None:
    """Real rows read with lot rules legs and reads each expected value."""
    df_out = df_out_real_rows_read_with_lot_rules
    assert df_out[str_col].iloc[int_row] == expected


def test_real_rows_read_with_lot_rules_legs_and_maturity_date_of_the_first_row_is_9999_12_31(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and maturity date of the first row is 9999 12 31."""
    df_out = df_out_real_rows_read_with_lot_rules
    assert df_out["MATURITY_DATE"].iloc[0] == date(9999, 12, 31)


@pytest.mark.parametrize(
    "dict_members",
    [
        {"SecurityList_261207-050002.json": "[]"},
        {"a.csv": "x\n", "b.csv": "x\n"},
    ],
)
def test_read_rejects_zero_or_several_csv_members(
    monkeypatch: pytest.MonkeyPatch, *, dict_members: dict[str, str]
) -> None:
    """An archive without exactly one CSV raises instead of guessing."""
    _serve_members(monkeypatch, dict_members=dict_members)

    with pytest.raises(ValueError, match="expected one CSV"):
        TradableSecurityListReader(date(2026, 12, 7)).read()


def test_build_url_requires_date_ref() -> None:
    """Without ``date_ref`` there is no URL."""
    with pytest.raises(ValueError, match="date_ref"):
        TradableSecurityListReader().build_url()
