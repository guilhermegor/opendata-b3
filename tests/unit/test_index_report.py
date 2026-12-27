"""Tests for the index report reader (BVBG.087.01, ``IR{yymmdd}.zip``).

``tests/fixtures/index_report_IR_sample.zip`` is a 7-record slice of a genuine ``IR261204.zip``
with its real shape (a ZIP holding a ZIP holding the XML): three ``IndxInf`` (the first lacks
``SttlmVal``, the second ``TradAvrgPric``, the third carries negative rising/falling/stable
counts, as the live file does), two ``IOPVInf`` and two ``BDRInf``.

Identity resolves for every row whichever way the block nests it.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import re
import zipfile

from _downloads import serve_downloads, zip_bytes
import pandas as pd
import pytest

from opendata_b3._internal.config.contracts import INDEX_REPORT
from opendata_b3.search_trading_session import IndexReportReader


_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "index_report_IR_sample.zip"
_SESSION = date(2026, 12, 4)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the download seam to drop the real sample ``IR.zip`` where the reader expects it."""
    serve_downloads(monkeypatch, fn_answer=lambda _url: _FIXTURE.read_bytes())


def test_build_url_is_date_addressed() -> None:
    """The download URL carries the session date as ``IR{yymmdd}.zip``."""
    assert IndexReportReader(_SESSION).build_url().endswith("filelist=IR261204.zip")


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    Each block occurrence is one row, labelled with its block, dated and stamped.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return IndexReportReader(_SESSION).read()


def test_read_stacks_the_three_blocks_and_stamps_provenance_with_blk_nm(
    df_out: pd.DataFrame,
) -> None:
    """Read stacks the three blocks and stamps provenance with blk nm."""
    assert df_out["BLK_NM"].value_counts().to_dict() == {"IndxInf": 3, "IOPVInf": 2, "BDRInf": 2}


def test_read_stacks_the_three_blocks_and_stamps_provenance_with_trad_dt(
    df_out: pd.DataFrame,
) -> None:
    """Read stacks the three blocks and stamps provenance with trad dt."""
    assert (df_out["TRAD_DT"] == _SESSION).all()


def test_read_stacks_the_three_blocks_and_stamps_provenance_with_the_source_key(
    df_out: pd.DataFrame,
) -> None:
    """Read stacks the three blocks and stamps provenance with the source key."""
    assert (df_out["source_key"] == "index_report").all()


@pytest.mark.parametrize("str_col", INDEX_REPORT.PROVENANCE_COLUMNS)
def test_read_stacks_the_three_blocks_and_stamps_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read stacks the three blocks and stamps checking col for each col."""
    assert str_col in df_out.columns


@pytest.mark.parametrize("str_col", INDEX_REPORT.tuple_required)
def test_read_stacks_the_three_blocks_and_stamps_with_df_out_notna_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read stacks the three blocks and stamps with df out notna for each col."""
    assert df_out[str_col].notna().all(), str_col


@pytest.fixture
def arranged_each_block_fills_only_the_columns(_patch_download: None) -> tuple:
    """Arrange this case: a column outside a block's catalog table stays null on that block's rows.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_idx, df_iopv, df_bdr, as arranged.
    """
    df_out = IndexReportReader(_SESSION).read()
    df_idx, df_iopv, df_bdr = (
        df_out[df_out["BLK_NM"] == str_blk] for str_blk in ("IndxInf", "IOPVInf", "BDRInf")
    )
    return df_idx, df_iopv, df_bdr


def test_each_block_fills_only_the_columns_it_declares_with_asst_desc(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with asst desc."""
    df_idx, _, _ = arranged_each_block_fills_only_the_columns

    assert df_idx["ASST_DESC"].notna().all()


def test_each_block_fills_only_the_columns_it_declares_with_oscn_val(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with oscn val."""
    df_idx, _, _ = arranged_each_block_fills_only_the_columns

    assert df_idx["OSCN_VAL"].notna().all()


def test_each_block_fills_only_the_columns_it_declares_with_asst_desc_2(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with asst desc 2."""
    _, df_iopv, _ = arranged_each_block_fills_only_the_columns

    assert df_iopv["ASST_DESC"].isna().all()


def test_each_block_fills_only_the_columns_it_declares_with_clsg_pric(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with clsg pric."""
    _, df_iopv, _ = arranged_each_block_fills_only_the_columns

    assert df_iopv["CLSG_PRIC"].notna().all()


def test_each_block_fills_only_the_columns_it_declares_with_ref_pric(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with ref pric."""
    _, _, df_bdr = arranged_each_block_fills_only_the_columns

    assert df_bdr["REF_PRIC"].notna().all()


def test_each_block_fills_only_the_columns_it_declares_with_clsg_pric_2(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with clsg pric 2."""
    _, _, df_bdr = arranged_each_block_fills_only_the_columns

    assert df_bdr["CLSG_PRIC"].isna().all()


def test_each_block_fills_only_the_columns_it_declares_with_ref_pric_2(
    arranged_each_block_fills_only_the_columns: tuple,
) -> None:
    """Each block fills only the columns it declares with ref pric 2."""
    df_idx, _, _ = arranged_each_block_fills_only_the_columns

    assert df_idx["REF_PRIC"].isna().all()


@pytest.fixture
def df_amounts(_patch_download: None) -> pd.DataFrame:
    """Read the sample file.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    return IndexReportReader(_SESSION).read()


@pytest.mark.parametrize("str_col", ["INDX_VAL", "REF_PRIC"])
def test_amounts_are_exact_decimals(df_amounts: pd.DataFrame, *, str_col: str) -> None:
    """Amounts are ``Decimal``."""
    assert all(isinstance(v, Decimal) for v in df_amounts[str_col].dropna())


def test_the_sample_has_amounts_with_a_currency(df_amounts: pd.DataFrame) -> None:
    """Every currency column has a sample value beside it (guards against fixture drift)."""
    list_values = [c.removesuffix("_CCY") for c in df_amounts.columns if c.endswith("_CCY")]

    assert df_amounts[list_values].notna().any().all()


def test_the_currency_beside_an_amount_is_the_code_not_the_text(
    df_amounts: pd.DataFrame,
) -> None:
    """The attribute path must not resolve to the element's text (a price)."""
    list_ccy = [c for c in df_amounts.columns if c.endswith("_CCY")]
    mask_present = df_amounts[[c.removesuffix("_CCY") for c in list_ccy]].notna().to_numpy()

    assert (df_amounts[list_ccy].to_numpy()[mask_present] == "BRL").all()


def test_an_absent_amount_has_no_currency(df_amounts: pd.DataFrame) -> None:
    """A currency is null wherever its amount is."""
    list_ccy = [c for c in df_amounts.columns if c.endswith("_CCY")]
    mask_absent = df_amounts[[c.removesuffix("_CCY") for c in list_ccy]].isna().to_numpy()

    assert pd.isna(df_amounts[list_ccy].to_numpy()[mask_absent]).all()


@pytest.fixture
def df_idx_optional_amounts_missing_in_the_file(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    ``SttlmVal`` and ``TradAvrgPric`` are ``[0..1]``: records without them keep a null.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_idx, as arranged.
    """
    return IndexReportReader(_SESSION).read().query("BLK_NM == 'IndxInf'")


def test_optional_amounts_missing_in_the_file_read_as_null_with_sttlm_val(
    df_idx_optional_amounts_missing_in_the_file: pd.DataFrame,
) -> None:
    """Optional amounts missing in the file read as null with sttlm val."""
    df_idx = df_idx_optional_amounts_missing_in_the_file

    assert df_idx["STTLM_VAL"].isna().sum() == 1


def test_optional_amounts_missing_in_the_file_read_as_null_with_trad_avrg_pric(
    df_idx_optional_amounts_missing_in_the_file: pd.DataFrame,
) -> None:
    """Optional amounts missing in the file read as null with trad avrg pric."""
    df_idx = df_idx_optional_amounts_missing_in_the_file

    assert df_idx["TRAD_AVRG_PRIC"].isna().sum() == 1


@pytest.mark.usefixtures("_patch_download")
def test_negative_share_counts_are_kept_as_sent() -> None:
    """The live file sends negative constituent counts; they are not clamped or dropped."""
    df_idx = IndexReportReader(_SESSION).read().query("BLK_NM == 'IndxInf'")

    assert (df_idx[["RSNG_SHRS_NB", "FLNG_SHRS_NB", "STBL_SHRS_NB"]].dropna() < 0).any().any()


def _fixture_without(monkeypatch: pytest.MonkeyPatch, *, tuple_blocks: tuple[str, ...]) -> None:
    """Serve the sample archive with the given blocks stripped from its XML."""
    with zipfile.ZipFile(_FIXTURE) as cls_outer:
        bytes_inner = cls_outer.read("IR261204.zip")
    with zipfile.ZipFile(io.BytesIO(bytes_inner)) as cls_inner:
        str_name = cls_inner.namelist()[0]
        str_xml = cls_inner.read(str_name).decode()
    str_blocks = "|".join(tuple_blocks) or "(?!)"
    str_xml = re.sub(rf"[ \t]*<({str_blocks})>.*?</\1>\n?", "", str_xml, flags=re.S)
    bytes_outer = zip_bytes({"IR261204.zip": zip_bytes({str_name: str_xml})})
    serve_downloads(monkeypatch, fn_answer=lambda _url: bytes_outer)


_TUPLE_ABSENT = [(), ("BDRInf",), ("IndxInf",), ("IndxInf", "IOPVInf"), ("IOPVInf", "BDRInf")]


@pytest.fixture(params=_TUPLE_ABSENT)
def df_without_blocks(
    request: pytest.FixtureRequest, *, monkeypatch: pytest.MonkeyPatch
) -> pd.DataFrame:
    """Read the sample with some blocks removed.

    Parameters
    ----------
    request : pytest.FixtureRequest
        Carries the blocks to remove.
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    _fixture_without(monkeypatch, tuple_blocks=request.param)
    return IndexReportReader(_SESSION).read()


def test_decimal_columns_keep_the_object_dtype(df_without_blocks: pd.DataFrame) -> None:
    """Whatever blocks the file holds, Decimal columns stay object columns."""
    assert (df_without_blocks[list(IndexReportReader.list_decimal_cols)].dtypes.eq(object)).all()


def test_decimal_columns_hold_only_decimals_and_one_null_marker(
    df_without_blocks: pd.DataFrame,
) -> None:
    """Nulls in Decimal columns are ``pd.NA``, never NaN."""
    arr_values = df_without_blocks[list(IndexReportReader.list_decimal_cols)].to_numpy().ravel()

    assert all(val is pd.NA or isinstance(val, Decimal) for val in arr_values)


@pytest.mark.parametrize("str_col", ["ASST_DESC", "BLK_NM"])
def test_text_columns_survive_missing_blocks(
    df_without_blocks: pd.DataFrame, *, str_col: str
) -> None:
    """Text columns stay strings."""
    assert df_without_blocks[str_col].dtype == "string"


def test_trade_dates_survive_missing_blocks(df_without_blocks: pd.DataFrame) -> None:
    """The trade date stays a date."""
    assert all(isinstance(val, date) for val in df_without_blocks["TRAD_DT"])


def test_a_file_with_no_block_at_all_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each block is ``[1..*]``: zero records overall is a bad file, not an empty session."""
    _fixture_without(monkeypatch, tuple_blocks=("IndxInf", "IOPVInf", "BDRInf"))

    with pytest.raises(ValueError, match="no IndxInf, IOPVInf or BDRInf"):
        IndexReportReader(_SESSION).read()
