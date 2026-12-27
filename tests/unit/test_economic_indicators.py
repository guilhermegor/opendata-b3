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

import pytest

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


def test_reader_targets_the_economic_indicators_endpoint_in_one_page() -> None:
    """A session is far under the page cap: a single, unsorted page, so no ``?sort=``."""
    str_url = BdiEconomicIndicatorsReader(_DATE).build_url(1)

    assert str_url.endswith("/EconomicIndicators/2026-12-04/2026-12-04/1/1000")
    assert BdiEconomicIndicatorsReader.int_max_pages == 1
    assert BdiEconomicIndicatorsReader.str_sort is None


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The seven source columns arrive typed as declared, in the source order."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()

    assert len(df_out) == len(_ROWS)
    assert list(df_out.columns[:7]) == list(BDI_ECONOMIC_INDICATORS.tuple_required)
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 4)
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["INDX_VAL"])
    assert all(isinstance(cls_v, str) for cls_v in df_out["INDC_SYMB"])


@pytest.mark.usefixtures("_patch_download")
def test_asset_code_is_not_published_as_a_ticker() -> None:
    """The API's ``TckrSymb`` holds the asset code and is renamed ``ASST``."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()

    assert "TCKR_SYMB" not in df_out.columns
    assert df_out["ASST"].tolist()[:2] == ["ARB", "ARB"]


@pytest.mark.usefixtures("_patch_download")
def test_values_are_exact_not_approximate() -> None:
    """Decimals equal the source text; a whole number stays whole."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()

    assert df_out["INDX_VAL"].iloc[0] == Decimal("0.0035105")
    assert df_out["INDX_VAL"].iloc[1] == Decimal("1621")
    assert df_out["INDX_VAL"].iloc[2] == Decimal("1619.0835")


@pytest.mark.usefixtures("_patch_download")
def test_source_irregularities_are_kept_as_sent() -> None:
    """Repeated indicators, two segment spellings and a padded description are not normalised."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()

    df_bgi = df_out[df_out["INDC_SYMB"] == "BGILIQ"]
    assert len(df_bgi) == 2
    assert df_bgi["INDX_VAL"].nunique() == 1
    assert df_bgi["INDC_DESC"].nunique() == 2
    assert set(df_out[df_out["ASST"] == "DI1"]["SGMT"]) == {"Taxa de Juros", "Taxas de Juros"}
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


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])

    df_out = BdiEconomicIndicatorsReader(date(2026, 11, 20)).read()

    assert df_out.empty
    assert list(df_out.columns[:7]) == list(BDI_ECONOMIC_INDICATORS.tuple_required)


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the page URL."""
    df_out = BdiEconomicIndicatorsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_economic_indicators").all()
    assert df_out["url"].iloc[0].endswith("/EconomicIndicators/2026-12-04/2026-12-04/1/1000")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiEconomicIndicatorsReader is BdiEconomicIndicatorsReader
    assert "BdiEconomicIndicatorsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiEconomicIndicatorsReader")
