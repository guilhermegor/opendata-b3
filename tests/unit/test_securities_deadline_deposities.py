"""Unit tests for the BDI ``DeadlineDepositSecurities`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-03.
"""

from __future__ import annotations

from datetime import date
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.securities_deadline_deposities import (
    BDI_SECURITIES_DEADLINE_DEPOSITIES,
)
from opendata_b3.daily_bulletin import BdiSecuritiesDeadlineDepositiesReader


_DATE = date(2026, 12, 3)
_COLUMNS = [
    "UpdateDate",
    "TckrSymb",
    "Code",
    "Earnings",
]
_RAW_ROWS = (
    "["
    '["2026-12-04T00:00:00","AMETEK INC","BRA1MEBDR000 128","DIVIDENDO",null],'
    '["2026-12-04T00:00:00","FDO INV IMOB - FII RBR RENDIMENTO HIGH GRADE","BRRBRRCTF008 210","ATUALIZACAO",null],'  # noqa: E501
    '["2026-12-04T00:00:00","PATRIA CR\u00c9D IMOB \u00cdNDICE DE PRE\u00c7OS FII - RESP LIM","BRRBRRCTF008 210","ATUALIZACAO",null]'  # noqa: E501
    "]"
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows from the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    serve(monkeypatch, fn_body=lambda _url: bdi_body(_COLUMNS, str_values=_RAW_ROWS))


@pytest.fixture
def str_url_reader_targets_its_table_on_a() -> str:
    """Arrange this case: the URL names B3's table for the session, and one page is read.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiSecuritiesDeadlineDepositiesReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_naming_deadlinedepositsecurities_2026_12_03(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a naming deadlinedepositsecurities 2026 12 03."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/DeadlineDepositSecurities/2026-12-03/2026-12-03/" in str_url


def test_reader_targets_its_table_on_a_single_page_reads_at_most_one_page() -> None:
    """Reader targets its table on a single page reads at most one page."""
    assert BdiSecuritiesDeadlineDepositiesReader.int_max_pages == 1


@pytest.fixture
def arranged_read_returns_every_column_declared(_patch_download: None) -> tuple:
    """Arrange the case below.

    Each source column is typed by a declaration and the provenance key is stamped.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, set_source, set_declared, as arranged.
    """
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_SECURITIES_DEADLINE_DEPOSITIES.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiSecuritiesDeadlineDepositiesReader.dict_dtypes)
        | set(BdiSecuritiesDeadlineDepositiesReader.list_date_cols or ())
        | set(BdiSecuritiesDeadlineDepositiesReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_returns_3_rows(
    arranged_read_returns_every_column_declared: tuple,
) -> None:
    """Read returns every column declared returns 3 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_source_declared_and_contract_columns_are_the_same(
    arranged_read_returns_every_column_declared: tuple,
) -> None:
    """Source declared and contract columns are the same."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared

    assert set_source == set_declared == set(BDI_SECURITIES_DEADLINE_DEPOSITIES.tuple_required)


def test_no_ticker_code_and_earnings_row_repeats(
    arranged_read_returns_every_column_declared: tuple,
) -> None:
    """No ticker code and earnings row repeats."""
    df_out, _, _ = arranged_read_returns_every_column_declared

    assert not df_out.duplicated(["TCKR_SYMB", "CODE", "EARNINGS"]).any()


def test_read_returns_every_column_declared_stamps_the_source_key(
    arranged_read_returns_every_column_declared: tuple,
) -> None:
    """Read returns every column declared stamps the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared

    assert (df_out["source_key"] == "bdi_securities_deadline_deposities").all()


@pytest.mark.usefixtures("_patch_download")
def test_text_date_becomes_the_next_business_day() -> None:
    """``UpdateDate`` is text in the source and dated after the session."""
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()

    assert df_out["UPDATE_DATE"].iloc[0] == date(2026, 12, 4)


@pytest.fixture
def df_pair_one_code_and_event_can_carry(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: (CODE, EARNINGS) alone is not a key: two real rows share it.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_pair, as arranged.
    """
    df_out = BdiSecuritiesDeadlineDepositiesReader(_DATE).read()
    return df_out[df_out["CODE"] == "BRRBRRCTF008 210"]


def test_one_code_and_event_can_carry_two_names_earnings_is_atualizacao_atualizacao(
    df_pair_one_code_and_event_can_carry: pd.DataFrame,
) -> None:
    """One code and event can carry two names earnings is atualizacao atualizacao."""
    df_pair = df_pair_one_code_and_event_can_carry
    assert df_pair["EARNINGS"].tolist() == ["ATUALIZACAO", "ATUALIZACAO"]


def test_one_code_and_event_can_carry_two_names_tckr_symb_has_2_distinct_values(
    df_pair_one_code_and_event_can_carry: pd.DataFrame,
) -> None:
    """One code and event can carry two names tckr symb has 2 distinct values."""
    df_pair = df_pair_one_code_and_event_can_carry
    int_names_of_the_one_code_and_event = 2
    assert df_pair["TCKR_SYMB"].nunique() == int_names_of_the_one_code_and_event
