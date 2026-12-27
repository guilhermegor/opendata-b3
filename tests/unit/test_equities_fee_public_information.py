"""Tests for the public equities fee reader (``TX{yymmdd}.zip``, BVBG.072.01 and 072.02).

Both fixtures are whole, unmodified B3 files: ``TX261201`` (072.02) and ``TX250701`` (072.01).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import shutil
from xml.etree.ElementTree import Element, SubElement  # noqa: S405 - build only
import zipfile

import pandas as pd
import pytest

import opendata_b3._internal.utils.http_downloader as http_downloader
from opendata_b3.search_trading_session import EquitiesFeePublicInformationReader
from opendata_b3.search_trading_session.equities_fee_public_information import _flatten_group


_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _serve(monkeypatch: pytest.MonkeyPatch, *, path_zip: Path) -> None:
    """Patch the download seam to drop ``path_zip`` where the reader expects the download."""

    def _fake_download(str_url: str, *, path_dest: Path, int_timeout_s: int = 0) -> Path:  # noqa: ARG001
        shutil.copy(path_zip, path_dest)
        return path_dest

    monkeypatch.setattr(http_downloader, "download_file", _fake_download)


def _read(monkeypatch: pytest.MonkeyPatch, *, date_ref: date) -> pd.DataFrame:
    str_file = f"equities_fee_public_information_TX{date_ref:%y%m%d}.zip"
    _serve(monkeypatch, path_zip=_FIXTURES / str_file)
    return EquitiesFeePublicInformationReader(date_ref).read()


def test_build_url_is_date_addressed() -> None:
    """The URL carries ``TX`` and the session date."""
    str_url = EquitiesFeePublicInformationReader(date(2026, 12, 1)).build_url()

    assert str_url.endswith("filelist=TX261201.zip")


def test_current_message_values_tiers_and_inferred_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """072.02: 47 rows, tiers and category only on equity options, exact ``Decimal``."""
    df_out = _read(monkeypatch, date_ref=date(2026, 12, 1))
    mask_options = df_out["FEE_GRP_MKT"] == "2"

    assert len(df_out) == 47
    assert int(mask_options.sum()) == 30
    for str_col in ("TIER_INITL_VAL", "TIER_FNL_VAL", "TIER_FNL_VAL_CCY", "CLNT_CTGY"):
        assert df_out.loc[mask_options, str_col].notna().all(), str_col
        assert df_out.loc[~mask_options, str_col].isna().all(), str_col
    cls_first = df_out.iloc[0]
    assert cls_first["FEE_COST_VAL"] == Decimal("0.00005")
    assert cls_first["FEE_COST_VAL_CCY"] == "BRL"
    assert cls_first["INFERRED_FEE_TP_NM"] == "Taxa de negociação"
    assert cls_first["MSG_DEF_IDR"] == "bvmf.181.02"
    assert (df_out["VLDTY_TO_DT"] == date(2026, 12, 30)).all()
    assert df_out["INFERRED_FEE_GRP_MKT_NM"].notna().all()
    assert df_out["INFERRED_FEE_TP_NM"].notna().all()
    for str_col in EquitiesFeePublicInformationReader.cls_contract.tuple_required:
        assert df_out[str_col].notna().all(), str_col


def test_previous_message_has_one_row_per_category_and_no_inferred_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """072.01: a price shared by categories 1 and 2 becomes two rows; names stay null."""
    df_out = _read(monkeypatch, date_ref=date(2025, 7, 1))
    df_first = df_out.iloc[:2]

    assert len(df_out) == 80
    assert list(df_first["CLNT_CTGY"]) == ["1", "2"]
    assert df_first["FEE_COST_VAL"].iloc[0] == df_first["FEE_COST_VAL"].iloc[1]
    assert (df_out["MSG_DEF_IDR"] == "bvmf.181.01").all()
    assert df_out["INFERRED_FEE_GRP_MKT_NM"].isna().all()
    assert df_out["INFERRED_FEE_TP_NM"].isna().all()


@pytest.mark.parametrize("int_prices", [0, 2])
def test_a_tier_without_exactly_one_price_fails(int_prices: int) -> None:
    """Synthetic: every tier of the 48 real files has one price, and none may be dropped."""
    cls_group = Element("FeeInstrmInf")
    cls_tier = SubElement(SubElement(cls_group, "Fee"), "TierAndCost")
    for _ in range(int_prices):
        SubElement(cls_tier, "CostInf")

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
