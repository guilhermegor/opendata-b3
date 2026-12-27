"""Unit tests for the BDI stock (Estoque) reader.

The fixture rows are excerpts of **live** ``Stock`` responses (queried 2026-12-08), irregularities
kept: the instrument type is published as ``TckrSymb``, a hidden ``DtRef`` repeats ``RptDt``,
quantities are fractional for some types, one issued quantity and the volumes of CDAWA are null,
and the number of instruments is null for whole sessions (all of 2026-12-04).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_STOCK
from opendata_b3.daily_bulletin import BdiStockReader


_DATE = date(2026, 12, 4)
# Header exactly as the API sends it, hidden DtRef included.
_COLUMNS = [
    "RptDt",
    "DtRef",
    "TckrSymb",
    "QuantityIssued",
    "QuantityMarket",
    "QuantityDeposited",
    "VolumeMarket",
    "VolumeDeposited",
    "QuantityInstrument",
]
_D = "2026-12-04T00:00:00"
_ROWS = [
    [_D, _D, "CCB", 599533663, 599474401, 599475413, 225622566319.21, 225630035368.02, None],
    # Fractional quantity.
    [
        _D,
        _D,
        "CFF",
        84307564541.1,
        38778826364.96,
        38778826364.96,
        515336334214.92,
        515336334214.92,
        None,
    ],
    # Null issued quantity.
    [
        _D,
        _D,
        "CFA",
        None,
        1822778572047.98,
        1822778572047.98,
        5337423852142.7,
        5337423852142.7,
        None,
    ],
    # No financial value by definition (glossary note on CDAWA).
    [_D, _D, "CDAWA", 754, 754, 754, None, None, None],
    # 2026-07-01: volumes in whole reais, number of instruments present.
    [
        "2026-07-01T00:00:00",
        "2026-07-01T00:00:00",
        "CDB",
        237440369067827,
        141876188781601,
        141876188781601,
        2943174365507,
        2943174365507,
        142242010,
    ],
]


def _install_download(monkeypatch: pytest.MonkeyPatch, *, list_rows: list[list[object]]) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    list_rows : list of list of object
        Positional rows of the single page.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, list_rows=_ROWS)


@pytest.fixture
def str_url_reader_targets_the_stock_endpoint_in() -> str:
    """Arrange the case below.

    One row per instrument type: a single, unsorted page, so the URL has no ``?sort=``.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiStockReader(_DATE).build_url(1)


def test_reader_targets_the_stock_endpoint_in_one_ending_in_stock_2026_12_04_2026(
    str_url_reader_targets_the_stock_endpoint_in: str,
) -> None:
    """Reader targets the stock endpoint in one ending in stock 2026 12 04 2026."""
    str_url = str_url_reader_targets_the_stock_endpoint_in

    assert str_url.endswith("/Stock/2026-12-04/2026-12-04/1/1000")


@pytest.mark.usefixtures("str_url_reader_targets_the_stock_endpoint_in")
def test_reader_targets_the_stock_endpoint_in_one_page_with_max_pages() -> None:
    """Reader targets the stock endpoint in one page with max pages."""
    assert BdiStockReader.int_max_pages == 1


@pytest.mark.usefixtures("str_url_reader_targets_the_stock_endpoint_in")
def test_reader_targets_the_stock_endpoint_in_one_page_with_sort_unset() -> None:
    """Reader targets the stock endpoint in one page with sort unset."""
    assert BdiStockReader.str_sort is None


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: the nine source columns arrive typed as declared, in the source order.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiStockReader(_DATE).read()


def test_read_returns_all_5_rows(df_out: pd.DataFrame) -> None:
    """Read returns all 5 rows."""
    assert len(df_out) == 5


def test_read_returns_the_contract_columns_in_order(df_out: pd.DataFrame) -> None:
    """Read returns the contract columns in order."""
    assert list(df_out.columns[:9]) == list(BDI_STOCK.tuple_required)


def test_read_returns_the_typed_rpt_dt_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed rpt dt of the first row."""
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 4)


def test_read_returns_the_typed_dt_ref_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed dt ref of the first row."""
    assert df_out["DT_REF"].iloc[0] == date(2026, 12, 4)


def test_read_types_quantity_instrument(df_out: pd.DataFrame) -> None:
    """Read types quantity instrument."""
    assert str(df_out["QUANTITY_INSTRUMENT"].dtype) == "Int64"


@pytest.mark.parametrize("str_col", BdiStockReader.list_decimal_cols)
def test_read_returns_decimals_for_each_col(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Read returns decimals for each col."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


def test_instrument_type_is_not_published_as_a_ticker_without_tckr_symb(
    df_out: pd.DataFrame,
) -> None:
    """Instrument type is not published as a ticker without tckr symb."""
    assert "TCKR_SYMB" not in df_out.columns


def test_instrument_type_is_not_published_as_a_with_the_instrument_type_values(
    df_out: pd.DataFrame,
) -> None:
    """Instrument type is not published as a with the instrument type values."""
    assert df_out["INSTRUMENT_TYPE"].tolist() == ["CCB", "CFF", "CFA", "CDAWA", "CDB"]


def test_values_are_exact_not_approximate_with_volume_market_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with volume market of the first row."""
    assert df_out["VOLUME_MARKET"].iloc[0] == Decimal("225622566319.21")


def test_values_are_exact_not_approximate_with_quantity_issued_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with quantity issued of the second row."""
    assert df_out["QUANTITY_ISSUED"].iloc[1] == Decimal("84307564541.1")


def test_values_are_exact_not_approximate_with_quantity_issued_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with quantity issued of the first row."""
    assert df_out["QUANTITY_ISSUED"].iloc[0] == Decimal("599533663")


def test_values_are_exact_not_approximate_with_volume_market_of_the_fifth_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with volume market of the fifth row."""
    assert df_out["VOLUME_MARKET"].iloc[4] == Decimal("2943174365507")


@pytest.fixture
def df_out_2(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: a null quantity, null volumes and a null count stay ``NA``, never ``0``.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiStockReader(_DATE).read().set_index("INSTRUMENT_TYPE")


def test_null_values_stay_missing_and_the_rest_with_missing_quantity_issued_in_cfa(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the rest with missing quantity issued in cfa."""
    df_out = df_out_2

    assert pd.isna(df_out.loc["CFA", "QUANTITY_ISSUED"])


def test_null_values_stay_missing_and_the_rest_of_the_with_quantity_market_in_cfa(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the rest of the with quantity market in cfa."""
    df_out = df_out_2

    assert df_out.loc["CFA", "QUANTITY_MARKET"] == Decimal("1822778572047.98")


def test_null_values_stay_missing_and_the_rest_with_missing_volume_market_in_cdawa(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the rest with missing volume market in cdawa."""
    df_out = df_out_2

    assert pd.isna(df_out.loc["CDAWA", "VOLUME_MARKET"])


def test_null_values_stay_missing_and_the_with_missing_volume_deposited_in_cdawa(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the with missing volume deposited in cdawa."""
    df_out = df_out_2

    assert pd.isna(df_out.loc["CDAWA", "VOLUME_DEPOSITED"])


def test_null_values_stay_missing_and_the_rest_of_the_with_quantity_issued_in_cdawa(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the rest of the with quantity issued in cdawa."""
    df_out = df_out_2

    assert df_out.loc["CDAWA", "QUANTITY_ISSUED"] == Decimal("754")


def test_null_values_stay_missing_and_the_with_missing_quantity_instrument_in_ccb(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the with missing quantity instrument in ccb."""
    df_out = df_out_2

    assert pd.isna(df_out.loc["CCB", "QUANTITY_INSTRUMENT"])


def test_null_values_stay_missing_and_the_rest_of_with_quantity_instrument_in_cdb(
    df_out_2: pd.DataFrame,
) -> None:
    """Null values stay missing and the rest of with quantity instrument in cdb."""
    df_out = df_out_2

    assert df_out.loc["CDB", "QUANTITY_INSTRUMENT"] == 142242010


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiStockReader(_DATE).read()
    set_provenance = set(BDI_STOCK.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiStockReader.dict_dtypes)
        | set(BdiStockReader.list_date_cols)
        | set(BdiStockReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.fixture
def df_empty(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A holiday or weekend returns no rows, and the read still honours the contract.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _install_download(monkeypatch, list_rows=[])
    return BdiStockReader(date(2026, 11, 20)).read()


def test_a_session_without_data_has_no_rows(df_empty: pd.DataFrame) -> None:
    """A session without data has no rows."""
    df_out = df_empty

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(df_empty: pd.DataFrame) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_empty

    assert list(df_out.columns[:9]) == list(BDI_STOCK.tuple_required)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_stock").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith("/Stock/2026-12-04/2026-12-04/1/1000")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiStockReader is BdiStockReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiStockReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiStockReader")
