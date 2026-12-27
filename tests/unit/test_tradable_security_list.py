"""Unit tests for the tradable security list reader (``SecurityList{yymmdd}.zip``).

The rows are excerpts of the real ``SecurityList_261207-050002.csv`` (71-column FIX-tag header).
B3 serves a ZIP holding a ZIP with a CSV and a JSON; the wrapper is rebuilt here, JSON included,
to prove it is ignored.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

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

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_contract_is_the_71_column_header_with_71_rows() -> None:
    """Contract is the 71 column header with 71 rows."""
    assert len(_COLUMNS) == 71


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


def test_read_types_decimals_dates_and_keeps_all_columns_with_2_rows(df_out: pd.DataFrame) -> None:
    """Read types decimals dates and keeps all columns with 2 rows."""
    assert len(df_out) == 2


def test_read_types_decimals_dates_and_keeps_all_columns_checking_set_columns(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all columns checking set columns."""
    assert set(_COLUMNS) <= set(df_out.columns)


def test_read_types_decimals_dates_and_keeps_all_with_the_min_price_increment_values(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with the min price increment values."""
    assert df_out["MIN_PRICE_INCREMENT"].tolist() == [Decimal("0.005"), Decimal("0.01")]


def test_read_types_decimals_dates_and_keeps_all_with_strike_price_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with strike price of the second row."""
    assert df_out["STRIKE_PRICE"].iloc[1] == Decimal("5500.25")


def test_read_types_decimals_dates_and_keeps_all_columns_with_min_price_increment(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all columns with min price increment."""
    assert [d.as_tuple().exponent for d in df_out["MIN_PRICE_INCREMENT"]] == [-3, -2]


def test_read_types_decimals_dates_and_keeps_all_with_strike_price_of_the_second_row_2(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with strike price of the second row 2."""
    assert df_out["STRIKE_PRICE"].iloc[1].as_tuple().exponent == -2


def test_read_types_decimals_dates_and_keeps_all_with_the_maturity_date_values(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with the maturity date values."""
    assert df_out["MATURITY_DATE"].tolist() == [date(2029, 1, 2), date(9999, 12, 31)]


def test_read_types_decimals_dates_and_keeps_all_with_appl_id_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with appl id of the first row."""
    assert df_out["APPL_ID"].iloc[0] == "MBO003/MBP103/TOB203"


def test_read_types_decimals_dates_and_keeps_all_with_max_order_qty_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all with max order qty of the first row."""
    assert df_out["MAX_ORDER_QTY"].iloc[0] == 50000


def test_read_types_decimals_dates_and_keeps_with_opt_payout_type_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps with opt payout type of the first row."""
    assert df_out["OPT_PAYOUT_TYPE"].iloc[0] == "0"


def test_read_types_decimals_dates_and_keeps_all_columns_typing_no_legs(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all columns typing no legs."""
    assert df_out["NO_LEGS"].dtype == "Int64"


def test_read_types_decimals_dates_and_keeps_all_columns_typing_put_or_call(
    df_out: pd.DataFrame,
) -> None:
    """Read types decimals dates and keeps all columns typing put or call."""
    assert df_out["PUT_OR_CALL"].dtype == "string"


# Verbatim header and rows of the real SecurityList_261207-050002.csv (pure ASCII, no BOM, LF).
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
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        for str_name, str_text in dict_members.items():
            zip_inner.writestr(str_name, str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("SecurityList261207.zip", buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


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


def test_real_rows_read_with_lot_rules_legs_and_large_counts_with_the_symbol_values(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and large counts with the symbol values."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["SYMBOL"].tolist() == ["PETR4", "WDOF27", "UD:ICF3W810015"]


def test_real_rows_read_with_lot_rules_legs_and_with_the_no_lot_type_rules_values(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and with the no lot type rules values."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["NO_LOT_TYPE_RULES"].tolist() == [1, 1, 1]


def test_real_rows_read_with_lot_rules_legs_and_large_with_the_min_lot_size_values(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and large with the min lot size values."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["MIN_LOT_SIZE"].tolist() == [100, 1, 1]


def test_real_rows_read_with_lot_rules_legs_with_no_shares_issued_of_the_first_row(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs with no shares issued of the first row."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["NO_SHARES_ISSUED"].iloc[0] == 5446501379


def test_real_rows_read_with_lot_rules_legs_and_large_with_no_legs_of_the_third_row(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and large with no legs of the third row."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["NO_LEGS"].iloc[2] == 3


def test_real_rows_read_with_lot_rules_legs_and_with_leg_symbol_of_the_third_row(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and with leg symbol of the third row."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["LEG_SYMBOL"].iloc[2] == "ICFU27C033000/ICFU27C036000/ICFU27P028000"


def test_real_rows_read_with_lot_rules_legs_and_with_maturity_date_of_the_first_row(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and with maturity date of the first row."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["MATURITY_DATE"].iloc[0] == date(9999, 12, 31)


def test_real_rows_read_with_lot_rules_legs_and_with_isinnumber_of_the_first_row(
    df_out_real_rows_read_with_lot_rules: pd.DataFrame,
) -> None:
    """Real rows read with lot rules legs and with isinnumber of the first row."""
    df_out = df_out_real_rows_read_with_lot_rules

    assert df_out["ISINNUMBER"].iloc[0] == "BRPETRACNPR6"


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
