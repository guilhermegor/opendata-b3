"""Unit tests for the reader of the BDI table ``SharesInvesVolum``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's declarations and value
shapes are checked offline against verbatim rows of live responses (sessions named below).

``_RAW_ROWS`` are verbatim rows of the session 2026-12-22; ``_WHOLE_SHARE_ROW`` is a verbatim row
of 2026-12-02 with a whole-number share.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from functools import partial
import json

import pandas as pd
import pytest
from served_downloads import serve as serve_downloads

from opendata_b3._internal.config.contracts.daily_bulletin.shares_inves_volum import (  # noqa: E501
    BDI_SHARES_INVES_VOLUM,
)
from opendata_b3.daily_bulletin import BdiSharesInvesVolumReader


_COLUMNS = [
    "TckrSymb",
    "Purchase",
    "Sales",
    "Partmil",
    "PartPer",
]
_RAW_ROWS = (
    '[["Institucionais",130686266,13.69,121412612,12.72,null],'
    '["Institui\u00e7\u00f5es Financeiras",14826816,1.55,15772264,1.65,null],'
    '["Investidor Estrangeiro",278097229,29.13,294243107,30.83,null],'
    '["Investidores Individuais",49531590,5.19,43974240,4.61,null],'
    '["Outros",4130380,0.43,1870059,0.2,null]]'
)
_WHOLE_SHARE_ROW = '[["Investidor Estrangeiro",510422358,31,519353494,31.54,null]]'


def _serve_table(
    str_rows: str,
    *,
    monkeypatch: pytest.MonkeyPatch,
    str_text: str = (
        "Contribuição de diferentes perfis de investidores no volume total de negociações"
        " realizadas na B3.\r\nDados acumulados do início do mês até o dia 18/12/2026."
    ),
) -> None:
    """Serve one response body at the download seam.

    Parameters
    ----------
    str_rows : str
        Raw rows, as JSON text.
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    str_text : str
        Text the table carries.
    """
    str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
    str_texts = json.dumps([{"textPt": str_text}])
    str_body = (
        f'{{"table": {{"columns": {str_columns}, "texts": {str_texts}, "values": {str_rows}}}}}'
    )
    serve_downloads(monkeypatch, fn_body=lambda _url: str_body.encode("utf-8"))


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Serve one response body at the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.

    Returns
    -------
    Callable
        Installs the fake for the given raw rows and table text.
    """
    return partial(_serve_table, monkeypatch=monkeypatch)


@pytest.fixture
def df_out_read_names_columns_after_b3_labels(serve: Callable[..., None]) -> pd.DataFrame:
    """Arrange this case: ``Sales`` is the purchase share and ``Partmil`` the sales volume.

    Parameters
    ----------
    serve : Callable[..., None]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    serve(_RAW_ROWS)
    return BdiSharesInvesVolumReader(date(2026, 12, 22)).read()


def test_read_names_columns_after_b3_labels_keeps_the_column_order(
    df_out_read_names_columns_after_b3_labels: pd.DataFrame,
) -> None:
    """Read names columns after b3 labels keeps the column order."""
    df_out = df_out_read_names_columns_after_b3_labels

    assert list(df_out.columns[:6]) == list(BDI_SHARES_INVES_VOLUM.tuple_required)


def test_read_names_columns_after_b3_labels_with_purchase_vlm_of_the_first_row(
    df_out_read_names_columns_after_b3_labels: pd.DataFrame,
) -> None:
    """Read names columns after b3 labels with purchase vlm of the first row."""
    df_out = df_out_read_names_columns_after_b3_labels

    assert df_out["PURCHASE_VLM"].iloc[0] == Decimal("130686266")


def test_read_names_columns_after_b3_with_purchase_participation_of_the_first_row(
    df_out_read_names_columns_after_b3_labels: pd.DataFrame,
) -> None:
    """Read names columns after b3 with purchase participation of the first row."""
    df_out = df_out_read_names_columns_after_b3_labels

    assert df_out["PURCHASE_PARTICIPATION"].iloc[0] == Decimal("13.69")


def test_read_names_columns_after_b3_labels_with_sales_vlm_of_the_first_row(
    df_out_read_names_columns_after_b3_labels: pd.DataFrame,
) -> None:
    """Read names columns after b3 labels with sales vlm of the first row."""
    df_out = df_out_read_names_columns_after_b3_labels

    assert df_out["SALES_VLM"].iloc[0] == Decimal("121412612")


def test_read_names_columns_after_b3_with_sales_participation_of_the_first_row(
    df_out_read_names_columns_after_b3_labels: pd.DataFrame,
) -> None:
    """Read names columns after b3 with sales participation of the first row."""
    df_out = df_out_read_names_columns_after_b3_labels

    assert df_out["SALES_PARTICIPATION"].iloc[0] == Decimal("12.72")


def test_reference_date_comes_from_the_text(serve: Callable[..., None]) -> None:
    """The figures run up to 2026-12-18 although the session asked for is 2026-12-22."""
    serve(_RAW_ROWS)
    df_out = BdiSharesInvesVolumReader(date(2026, 12, 22)).read()

    assert (df_out["REFERENCE_DATE"] == date(2026, 12, 18)).all()


@pytest.mark.parametrize(
    ("str_volume", "str_share"),
    [("PURCHASE_VLM", "PURCHASE_PARTICIPATION"), ("SALES_VLM", "SALES_PARTICIPATION")],
)
def test_shares_are_over_purchases_plus_sales(
    serve: Callable[..., None], *, str_volume: str, str_share: str
) -> None:
    """Each share is the volume over the sum of all purchases and all sales."""
    serve(_RAW_ROWS)
    df_out = BdiSharesInvesVolumReader(date(2026, 12, 22)).read()
    decimal_total = sum(df_out["PURCHASE_VLM"]) + sum(df_out["SALES_VLM"])
    series_gap = df_out[str_share] - df_out[str_volume] * 100 / decimal_total

    assert series_gap.abs().max() <= Decimal("0.01")


@pytest.fixture
def df_out_a_whole_number_share_is_still(serve: Callable[..., None]) -> pd.DataFrame:
    """Arrange this case: the source sends ``31`` without a fractional part.

    Parameters
    ----------
    serve : Callable[..., None]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    serve(_WHOLE_SHARE_ROW)
    return BdiSharesInvesVolumReader(date(2026, 12, 2)).read()


def test_a_whole_number_share_is_still_with_purchase_participation_of_the_first_row(
    df_out_a_whole_number_share_is_still: pd.DataFrame,
) -> None:
    """A whole number share is still with purchase participation of the first row."""
    df_out = df_out_a_whole_number_share_is_still

    assert df_out["PURCHASE_PARTICIPATION"].iloc[0] == Decimal("31")


def test_a_whole_number_share_is_still_with_decimal_purchase_participation_of_the(
    df_out_a_whole_number_share_is_still: pd.DataFrame,
) -> None:
    """A whole number share is still with decimal purchase participation of the."""
    df_out = df_out_a_whole_number_share_is_still

    assert isinstance(df_out["PURCHASE_PARTICIPATION"].iloc[0], Decimal)


def test_text_of_another_shape_fails(serve: Callable[..., None]) -> None:
    """A synthetic text without the date is an error, never a guessed date."""
    serve(_RAW_ROWS, str_text="Dados acumulados do mês.")

    with pytest.raises(ValueError, match="no reference date"):
        BdiSharesInvesVolumReader(date(2026, 12, 22)).read()
