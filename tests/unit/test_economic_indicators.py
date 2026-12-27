"""Unit tests for the BDI economic indicators reader.

The fixture rows are excerpts of **live** ``EconomicIndicators`` responses (queried 2026-12-08),
irregularities kept: the asset code arrives under ``TckrSymb``, a description carries a trailing
space, one asset spells its segment two ways, one indicator repeats under two descriptions, and
whole numbers arrive where decimals are usual.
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
from opendata_b3._internal.config.contracts import BDI_ECONOMIC_INDICATORS
from opendata_b3.daily_bulletin import BdiEconomicIndicatorsReader


_DATE = date(2026, 12, 4)
# Header exactly as the API sends it: the asset code is published under the field name TckrSymb.
_COLUMNS = ["RptDt", "TckrSymb", "AsstDesc", "Sgmt", "IndcSymb", "IndcDesc", "IndxVal"]
_DAY = "2026-12-04T00:00:00"
_ARB = [_DAY, "ARB", "Futuro de Peso Argentino em Reais", "Moedas"]
_BGI = [_DAY, "BGI", "Futuro de Boi Gordo", "Commodities"]
_ROWS = [
    [*_ARB, "RAR", "Paridade Reais x ARS  - Cupom Limpo", 0.0035105],
    [*_ARB, "RTARSPF", "Cotação Spot USDARS 16:00 horário local", 1621],
    [*_ARB, "RTARSMAE", "ARS X USD MAE", 1619.0835],
    # The same indicator under two descriptions, with the same value.
    [*_BGI, "BGILIQ", "BOI GORDO - Média das últimas cinco cotações R$/@", 397.92],
    [*_BGI, "BGILIQ", "BOI GORDO - Liquidação", 397.92],
    # One asset, two spellings of its segment; and a description with a trailing space.
    [_DAY, "DI1", "Futuro de DI", "Taxa de Juros", "RTDI1", "TAXA DO CDI", 13.65],
    [_DAY, "DI1", "Futuro de DI", "Taxas de Juros", "RTTJ3", "Taxas de juros - 3 meses", 13.7],
    [_DAY, "SCS", "Swap Cambial", "Swap", "RTDOLT1", "Cotação Ptax 800 de venda ", 5.6934],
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
def str_url_reader_targets_the_economic_indicators_endpoint() -> str:
    """Arrange the case below.

    A session is far under the page cap: a single, unsorted page, so no ``?sort=``.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiEconomicIndicatorsReader(_DATE).build_url(1)


def test_reader_targets_the_economic_ending_in_economicindicators_2026_12_04_2026(
    str_url_reader_targets_the_economic_indicators_endpoint: str,
) -> None:
    """Reader targets the economic ending in economicindicators 2026 12 04 2026."""
    str_url = str_url_reader_targets_the_economic_indicators_endpoint

    assert str_url.endswith("/EconomicIndicators/2026-12-04/2026-12-04/1/1000")


@pytest.mark.usefixtures("str_url_reader_targets_the_economic_indicators_endpoint")
def test_reader_targets_the_economic_indicators_endpoint_in_one_page_with_max_pages() -> None:
    """Reader targets the economic indicators endpoint in one page with max pages."""
    assert BdiEconomicIndicatorsReader.int_max_pages == 1


@pytest.mark.usefixtures("str_url_reader_targets_the_economic_indicators_endpoint")
def test_reader_targets_the_economic_indicators_endpoint_in_one_page_with_sort_unset() -> None:
    """Reader targets the economic indicators endpoint in one page with sort unset."""
    assert BdiEconomicIndicatorsReader.str_sort is None


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: the seven source columns arrive typed as declared, in the source order.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiEconomicIndicatorsReader(_DATE).read()


def test_read_returns_the_contract_columns_typed_counting_out(df_out: pd.DataFrame) -> None:
    """Read returns the contract columns typed counting out."""
    assert len(df_out) == len(_ROWS)


def test_read_returns_the_contract_columns_in_order(df_out: pd.DataFrame) -> None:
    """Read returns the contract columns in order."""
    assert list(df_out.columns[:7]) == list(BDI_ECONOMIC_INDICATORS.tuple_required)


def test_read_returns_the_typed_rpt_dt_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed rpt dt of the first row."""
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 4)


def test_read_returns_decimals_in_indx_val(df_out: pd.DataFrame) -> None:
    """Read returns decimals in indx val."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["INDX_VAL"])


def test_read_returns_the_typed_indc_symb(df_out: pd.DataFrame) -> None:
    """Read returns the typed indc symb."""
    assert all(isinstance(cls_v, str) for cls_v in df_out["INDC_SYMB"])


def test_asset_code_is_not_published_as_a_ticker_without_tckr_symb(df_out: pd.DataFrame) -> None:
    """Asset code is not published as a ticker without tckr symb."""
    assert "TCKR_SYMB" not in df_out.columns


def test_asset_code_is_not_published_as_a_ticker_with_the_asst_values(
    df_out: pd.DataFrame,
) -> None:
    """Asset code is not published as a ticker with the asst values."""
    assert df_out["ASST"].tolist()[:2] == ["ARB", "ARB"]


def test_values_are_exact_not_approximate_with_indx_val_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with indx val of the first row."""
    assert df_out["INDX_VAL"].iloc[0] == Decimal("0.0035105")


def test_values_are_exact_not_approximate_with_indx_val_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with indx val of the second row."""
    assert df_out["INDX_VAL"].iloc[1] == Decimal("1621")


def test_values_are_exact_not_approximate_with_indx_val_of_the_third_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact not approximate with indx val of the third row."""
    assert df_out["INDX_VAL"].iloc[2] == Decimal("1619.0835")


@pytest.fixture
def arranged_source_irregularities_are_kept_as_sent(_patch_download: None) -> tuple:
    """Arrange the case below.

    Repeated indicators, two segment spellings and a padded description are not normalised.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, df_bgi, as arranged.
    """
    df_out = BdiEconomicIndicatorsReader(_DATE).read()
    df_bgi = df_out[df_out["INDC_SYMB"] == "BGILIQ"]
    return df_out, df_bgi


def test_source_irregularities_are_kept_as_sent_with_2_rows(
    arranged_source_irregularities_are_kept_as_sent: tuple,
) -> None:
    """Source irregularities are kept as sent with 2 rows."""
    _, df_bgi = arranged_source_irregularities_are_kept_as_sent

    assert len(df_bgi) == 2


def test_source_irregularities_are_kept_as_sent_with_indx_val(
    arranged_source_irregularities_are_kept_as_sent: tuple,
) -> None:
    """Source irregularities are kept as sent with indx val."""
    _, df_bgi = arranged_source_irregularities_are_kept_as_sent

    assert df_bgi["INDX_VAL"].nunique() == 1


def test_source_irregularities_are_kept_as_sent_with_indc_desc(
    arranged_source_irregularities_are_kept_as_sent: tuple,
) -> None:
    """Source irregularities are kept as sent with indc desc."""
    _, df_bgi = arranged_source_irregularities_are_kept_as_sent

    assert df_bgi["INDC_DESC"].nunique() == 2


def test_source_irregularities_are_kept_as_sent_with_sgmt_asst(
    arranged_source_irregularities_are_kept_as_sent: tuple,
) -> None:
    """Source irregularities are kept as sent with sgmt asst."""
    df_out, _ = arranged_source_irregularities_are_kept_as_sent

    assert set(df_out[df_out["ASST"] == "DI1"]["SGMT"]) == {"Taxa de Juros", "Taxas de Juros"}


def test_source_irregularities_are_kept_as_sent_with_the_indc_desc_values(
    arranged_source_irregularities_are_kept_as_sent: tuple,
) -> None:
    """Source irregularities are kept as sent with the indc desc values."""
    df_out, _ = arranged_source_irregularities_are_kept_as_sent

    assert "Cotação Ptax 800 de venda " in df_out["INDC_DESC"].tolist()


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()
    set_provenance = set(BDI_ECONOMIC_INDICATORS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiEconomicIndicatorsReader.dict_dtypes)
        | set(BdiEconomicIndicatorsReader.list_date_cols)
        | set(BdiEconomicIndicatorsReader.list_decimal_cols)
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
    return BdiEconomicIndicatorsReader(date(2026, 11, 20)).read()


def test_a_session_without_data_has_no_rows(df_empty: pd.DataFrame) -> None:
    """A session without data has no rows."""
    df_out = df_empty

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(df_empty: pd.DataFrame) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_empty

    assert list(df_out.columns[:7]) == list(BDI_ECONOMIC_INDICATORS.tuple_required)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_economic_indicators").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith("/EconomicIndicators/2026-12-04/2026-12-04/1/1000")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiEconomicIndicatorsReader is BdiEconomicIndicatorsReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiEconomicIndicatorsReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiEconomicIndicatorsReader")
