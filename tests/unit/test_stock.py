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


def test_reader_targets_the_stock_endpoint_in_one_page() -> None:
    """One row per instrument type: a single, unsorted page, so the URL has no ``?sort=``."""
    str_url = BdiStockReader(_DATE).build_url(1)

    assert str_url.endswith("/Stock/2026-12-04/2026-12-04/1/1000")
    assert BdiStockReader.int_max_pages == 1
    assert BdiStockReader.str_sort is None


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The nine source columns arrive typed as declared, in the source order."""
    df_out = BdiStockReader(_DATE).read()

    assert len(df_out) == 5
    assert list(df_out.columns[:9]) == list(BDI_STOCK.tuple_required)
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 4)
    assert df_out["DT_REF"].iloc[0] == date(2026, 12, 4)
    assert str(df_out["QUANTITY_INSTRUMENT"].dtype) == "Int64"
    for str_col in BdiStockReader.list_decimal_cols:
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("_patch_download")
def test_instrument_type_is_not_published_as_a_ticker() -> None:
    """The API's ``TckrSymb`` holds an instrument type and is renamed ``INSTRUMENT_TYPE``."""
    df_out = BdiStockReader(_DATE).read()

    assert "TCKR_SYMB" not in df_out.columns
    assert df_out["INSTRUMENT_TYPE"].tolist() == ["CCB", "CFF", "CFA", "CDAWA", "CDB"]


@pytest.mark.usefixtures("_patch_download")
def test_values_are_exact_not_approximate() -> None:
    """Decimals equal the source text: cents, fractional quantities and whole reais."""
    df_out = BdiStockReader(_DATE).read()

    assert df_out["VOLUME_MARKET"].iloc[0] == Decimal("225622566319.21")
    assert df_out["QUANTITY_ISSUED"].iloc[1] == Decimal("84307564541.1")
    assert df_out["QUANTITY_ISSUED"].iloc[0] == Decimal("599533663")
    assert df_out["VOLUME_MARKET"].iloc[4] == Decimal("2943174365507")


@pytest.mark.usefixtures("_patch_download")
def test_null_values_stay_missing_and_the_rest_of_the_row_survives() -> None:
    """A null quantity, null volumes and a null count stay ``NA``, never ``0``."""
    df_out = BdiStockReader(_DATE).read().set_index("INSTRUMENT_TYPE")

    assert pd.isna(df_out.loc["CFA", "QUANTITY_ISSUED"])
    assert df_out.loc["CFA", "QUANTITY_MARKET"] == Decimal("1822778572047.98")
    assert pd.isna(df_out.loc["CDAWA", "VOLUME_MARKET"])
    assert pd.isna(df_out.loc["CDAWA", "VOLUME_DEPOSITED"])
    assert df_out.loc["CDAWA", "QUANTITY_ISSUED"] == Decimal("754")
    assert pd.isna(df_out.loc["CCB", "QUANTITY_INSTRUMENT"])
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


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])

    df_out = BdiStockReader(date(2026, 11, 20)).read()

    assert df_out.empty
    assert list(df_out.columns[:9]) == list(BDI_STOCK.tuple_required)


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the page URL."""
    df_out = BdiStockReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_stock").all()
    assert df_out["url"].iloc[0].endswith("/Stock/2026-12-04/2026-12-04/1/1000")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiStockReader is BdiStockReader
    assert "BdiStockReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiStockReader")
