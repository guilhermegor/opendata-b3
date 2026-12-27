"""Tests for the public equities fee reader (``TX{yymmdd}.zip``, BVBG.072.01 and 072.02).

Both fixtures are whole, unmodified B3 files: ``TX261201`` (072.02) and ``TX250701`` (072.01).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement  # noqa: S405 - build only
import zipfile

from _downloads import serve_downloads
import pandas as pd
import pytest

from opendata_b3.search_trading_session import EquitiesFeePublicInformationReader
from opendata_b3.search_trading_session.equities_fee_public_information import _flatten_group


_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _serve(monkeypatch: pytest.MonkeyPatch, *, path_zip: Path) -> None:
    """Patch the download seam to drop ``path_zip`` where the reader expects the download."""
    serve_downloads(monkeypatch, fn_answer=lambda _url: path_zip.read_bytes())


def _read(monkeypatch: pytest.MonkeyPatch, *, date_ref: date) -> pd.DataFrame:
    str_file = f"equities_fee_public_information_TX{date_ref:%y%m%d}.zip"
    _serve(monkeypatch, path_zip=_FIXTURES / str_file)
    return EquitiesFeePublicInformationReader(date_ref).read()


def test_build_url_is_date_addressed() -> None:
    """The URL carries ``TX`` and the session date."""
    str_url = EquitiesFeePublicInformationReader(date(2026, 12, 1)).build_url()

    assert str_url.endswith("filelist=TX261201.zip")


@pytest.fixture
def df_current(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Read the 072.02 message: 47 rows, tiers and category only on equity options.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    return _read(monkeypatch, date_ref=date(2026, 12, 1))


_OPTION_ONLY_COLUMNS = ["TIER_INITL_VAL", "TIER_FNL_VAL", "TIER_FNL_VAL_CCY", "CLNT_CTGY"]


def test_current_message_has_every_row(df_current: pd.DataFrame) -> None:
    """The message yields 47 rows."""
    assert len(df_current) == 47


def test_current_message_has_thirty_option_rows(df_current: pd.DataFrame) -> None:
    """Thirty rows are equity options."""
    assert int((df_current["FEE_GRP_MKT"] == "2").sum()) == 30


@pytest.mark.parametrize("str_col", _OPTION_ONLY_COLUMNS)
def test_current_message_fills_tiers_on_options(df_current: pd.DataFrame, *, str_col: str) -> None:
    """Every option row has its tier and category."""
    mask_options = df_current["FEE_GRP_MKT"] == "2"

    assert df_current.loc[mask_options, str_col].notna().all()


@pytest.mark.parametrize("str_col", _OPTION_ONLY_COLUMNS)
def test_current_message_has_no_tiers_outside_options(
    df_current: pd.DataFrame, *, str_col: str
) -> None:
    """A row that is not an option has no tier or category."""
    mask_options = df_current["FEE_GRP_MKT"] == "2"

    assert df_current.loc[~mask_options, str_col].isna().all()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("FEE_COST_VAL", Decimal("0.00005")),
        ("FEE_COST_VAL_CCY", "BRL"),
        ("INFERRED_FEE_TP_NM", "Taxa de negociação"),
        ("MSG_DEF_IDR", "bvmf.181.02"),
    ],
)
def test_current_message_first_row_is_exact(
    df_current: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """The first row carries the exact ``Decimal``, currency and names."""
    assert df_current.iloc[0][str_col] == expected


def test_current_message_is_valid_to_the_published_date(df_current: pd.DataFrame) -> None:
    """Every row is valid to 2026-12-30."""
    assert (df_current["VLDTY_TO_DT"] == date(2026, 12, 30)).all()


@pytest.mark.parametrize("str_col", ["INFERRED_FEE_GRP_MKT_NM", "INFERRED_FEE_TP_NM"])
def test_current_message_infers_every_name(df_current: pd.DataFrame, *, str_col: str) -> None:
    """No inferred name is missing."""
    assert df_current[str_col].notna().all()


def test_current_message_fills_the_contract_columns(df_current: pd.DataFrame) -> None:
    """The columns the contract requires are never null."""
    list_required = list(EquitiesFeePublicInformationReader.cls_contract.tuple_required)

    assert df_current[list_required].notna().all().all()


@pytest.fixture
def arranged_previous_message_has_one_row_per(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    072.01: a price shared by categories 1 and 2 becomes two rows; names stay null.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, df_first, as arranged.
    """
    df_out = _read(monkeypatch, date_ref=date(2025, 7, 1))
    df_first = df_out.iloc[:2]
    return df_out, df_first


def test_previous_message_has_one_row_per_category_and_no_with_80_rows(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per category and no with 80 rows."""
    df_out, _ = arranged_previous_message_has_one_row_per

    assert len(df_out) == 80


def test_previous_message_has_one_row_per_category_and_no_with_clnt_ctgy(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per category and no with clnt ctgy."""
    _, df_first = arranged_previous_message_has_one_row_per

    assert list(df_first["CLNT_CTGY"]) == ["1", "2"]


def test_previous_message_has_one_row_per_with_fee_cost_val_of_the_first_row(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per with fee cost val of the first row."""
    _, df_first = arranged_previous_message_has_one_row_per

    assert df_first["FEE_COST_VAL"].iloc[0] == df_first["FEE_COST_VAL"].iloc[1]


def test_previous_message_has_one_row_per_category_and_no_with_msg_def_idr(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per category and no with msg def idr."""
    df_out, _ = arranged_previous_message_has_one_row_per

    assert (df_out["MSG_DEF_IDR"] == "bvmf.181.01").all()


def test_previous_message_has_one_row_per_category_and_no_with_inferred_fee_grp_mkt(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per category and no with inferred fee grp mkt."""
    df_out, _ = arranged_previous_message_has_one_row_per

    assert df_out["INFERRED_FEE_GRP_MKT_NM"].isna().all()


def test_previous_message_has_one_row_per_category_and_no_with_inferred_fee_tp_nm(
    arranged_previous_message_has_one_row_per: tuple,
) -> None:
    """Previous message has one row per category and no with inferred fee tp nm."""
    df_out, _ = arranged_previous_message_has_one_row_per

    assert df_out["INFERRED_FEE_TP_NM"].isna().all()


@pytest.mark.parametrize("int_prices", [0, 2])
def test_a_tier_without_exactly_one_price_fails(int_prices: int) -> None:
    """Synthetic: every tier of the 48 real files has one price, and none may be dropped."""
    cls_group = Element("FeeInstrmInf")
    cls_tier = SubElement(SubElement(cls_group, "Fee"), "TierAndCost")
    cls_tier.extend(Element("CostInf") for _ in range(int_prices))

    with pytest.raises(ValueError, match=f"{int_prices} prices"):
        _flatten_group(Element("Rows"), cls_group=cls_group, str_msg="bvmf.181.02")


def test_an_empty_archive_is_an_explicit_error(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Off the monthly calendar B3 serves an empty ZIP; that must not read as an empty frame."""
    path_empty = tmp_path / "empty.zip"
    with zipfile.ZipFile(path_empty, "w"):
        pass
    _serve(monkeypatch, path_zip=path_empty)

    with pytest.raises(ValueError, match=r"(?i)xml"):
        EquitiesFeePublicInformationReader(date(2026, 12, 22)).read()
