"""Unit tests for the reader of the BDI table ``IbovespaStockBiggestHighs``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 10 rows of the live response of session 2026-12-01,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ibov_greatest_upsides import (  # noqa: E501
    BDI_INDEXES_IBOV_GREATEST_UPSIDES,
)
from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestUpsidesReader


_DATE = date.fromisoformat("2026-12-01")
_COLUMNS = ["TckrSymb", "Cod", "Price", "Oscillation"]
_RAW_ROWS = (
    '[["CSMG3","ON      NM",63.88,-0.63,null],'
    '["CMIN3","ON      N2",5.27,-0.37,null],'
    '["EMBJ3","ON      NM",106.69,-0.3,null],'
    '["PETR4","PN      N2",41.79,-0.09,null],'
    '["GGBR4","PN      N1",26.27,-0.07,null],'
    '["PETR3","ON      N2",47.18,0.42,null],'
    '["SANB11","UNT",27.7,0.72,null],'
    '["BRAV3","ON      NM",13.25,1.14,null],'
    '["PRIO3","ON      NM",63.99,1.49,null],'
    '["BBAS3","ON      NM",17.15,2.81,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows at the download seam.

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
def str_url_reader_targets_its_table_and_reads() -> str:
    """Arrange the case below.

    The URL names B3's table and session; the endpoint echoes page 1, so one page.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiIndexesIbovGreatestUpsidesReader(_DATE).build_url(1)


def test_reader_targets_its_table_and_naming_ibovespastockbiggesthighs_2026_12_01(
    str_url_reader_targets_its_table_and_reads: str,
) -> None:
    """Reader targets its table and naming ibovespastockbiggesthighs 2026 12 01."""
    str_url = str_url_reader_targets_its_table_and_reads

    assert "/IbovespaStockBiggestHighs/2026-12-01/2026-12-01/" in str_url


@pytest.mark.usefixtures("str_url_reader_targets_its_table_and_reads")
def test_reader_targets_its_table_and_reads_one_page_with_max_pages() -> None:
    """Reader targets its table and reads one page with max pages."""
    assert BdiIndexesIbovGreatestUpsidesReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: all 10 rows survive, the fifth unnamed value dropped, tickers as text.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiIndexesIbovGreatestUpsidesReader(_DATE).read()


def test_read_returns_every_row_with_the_contract_columns_with_10_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns with 10 rows."""
    assert len(df_out) == 10


def test_read_returns_every_row_with_the_contract_columns_with_the_columns_in_order(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns with the columns in order."""
    assert list(df_out.columns[:4]) == list(BDI_INDEXES_IBOV_GREATEST_UPSIDES.tuple_required)


def test_read_returns_every_row_with_the_contract_columns_typing_tckr_symb(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns typing tckr symb."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_returns_every_row_with_the_contract_columns_typing_cod(df_out: pd.DataFrame) -> None:
    """Read returns every row with the contract columns typing cod."""
    assert str(df_out["COD"].dtype) == "string"


def test_read_returns_every_row_with_the_contract_columns_with_the_source_key(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns with the source key."""
    assert (df_out["source_key"] == "bdi_indexes_ibov_greatest_upsides").all()


def test_numbers_are_exact_decimals_from_the_with_oscillation_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Numbers are exact decimals from the with oscillation of the first row."""
    assert df_out["OSCILLATION"].iloc[0] == Decimal("-0.63")


@pytest.mark.parametrize("str_col", ["PRICE", "OSCILLATION"])
def test_numbers_are_exact_decimals_from_the_source_with_decimal_values_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Numbers are exact decimals from the source with decimal values for each col."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
