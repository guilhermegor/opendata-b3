"""Unit tests for the BDI exchange-rate history reader (Resolução BCB nº 120).

The lifecycle itself is covered by ``test_base_bdi_reader``; what matters here is that this
reader **declares** the right things — endpoint, contract, renames, dtypes — and that those
declarations produce a correct frame end to end, offline.

The payload fixture is copied from a live ``HistoricalExchange`` response, **including its two
quirks**: the API publishes the asset under ``TckrSymb`` and the instrument under ``Symb`` (the
reverse of the glossary), and it pads two of the field names with a trailing space. Both are
real, both are per-table, and a fixture that tidied them would test a source B3 does not serve.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts import BDI_HISTORICAL_EXCHANGE
from opendata_b3.daily_bulletin import BdiHistoricalExchangeReader


_DATE = date(2026, 8, 7)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve one page shaped exactly like B3's HistoricalExchange payload.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    dict_payload = {
        "table": {
            "columns": [
                {"name": "RptDt"},
                {"name": "TckrSymb"},  # holds the ASSET, per the live response
                {"name": "Symb "},  # padded by the source, and holds the INSTRUMENT
                {"name": "EcncIndDesc"},
                {"name": "PricVal "},  # padded by the source
            ],
            "values": [
                ["2026-08-07T00:00:00", "DOL", "RTDOLD2", "Indicadores gerais", 5.0819],
                ["2026-08-07T00:00:00", "DOL", "RTDOLD1", "Indicador Econômico", 5.0808],
            ],
        }
    }

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps(dict_payload).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    The asset lands in ``ASST`` and the instrument in ``TCKR_SYMB`` — the glossary's meaning.

    The endpoint names these two fields the other way round. Publishing its naming would make
    ``TCKR_SYMB`` hold an *asset* here while it holds an *instrument* in every
    ``search_trading_session`` reader, so joining the two on that column would match ``DOL``
    against instrument tickers and return silence rather than an error (#165).

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiHistoricalExchangeReader(_DATE).read()


def test_read_publishes_the_glossary_semantics_not_the_api_with_the_asst_values(
    df_out: pd.DataFrame,
) -> None:
    """Read publishes the glossary semantics not the api with the asst values."""
    assert df_out["ASST"].tolist() == ["DOL", "DOL"]


def test_read_publishes_the_glossary_semantics_not_the_api_with_the_tckr_symb_values(
    df_out: pd.DataFrame,
) -> None:
    """Read publishes the glossary semantics not the api with the tckr symb values."""
    assert df_out["TCKR_SYMB"].tolist() == ["RTDOLD2", "RTDOLD1"]


def test_read_strips_the_padding_the_source_puts_on_checking_str_col_for_str_col(
    df_out: pd.DataFrame,
) -> None:
    """Read strips the padding the source puts on checking str col for str col."""
    assert [str_col for str_col in df_out.columns if str_col != str_col.strip()] == []


def test_read_strips_the_padding_the_source_puts_on_field_names_with_pric_val(
    df_out: pd.DataFrame,
) -> None:
    """Read strips the padding the source puts on field names with pric val."""
    assert "PRIC_VAL" in df_out.columns


def test_rates_keep_their_exact_source_scale_with_decimal_values_in_pric_val(
    df_out: pd.DataFrame,
) -> None:
    """Rates keep their exact source scale with decimal values in pric val."""
    assert all(isinstance(obj_val, Decimal) for obj_val in df_out["PRIC_VAL"])


def test_rates_keep_their_exact_source_scale_with_pric_val_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Rates keep their exact source scale with pric val of the first row."""
    assert str(df_out["PRIC_VAL"].iloc[0]) == "5.0819"


def test_read_types_the_session_date_and_stamps_provenance_with_the_rpt_dt_values(
    df_out: pd.DataFrame,
) -> None:
    """Read types the session date and stamps provenance with the rpt dt values."""
    assert df_out["RPT_DT"].tolist() == [_DATE, _DATE]


def test_read_types_the_session_date_and_stamps_provenance_with_the_source_key(
    df_out: pd.DataFrame,
) -> None:
    """Read types the session date and stamps provenance with the source key."""
    assert (df_out["source_key"] == BDI_HISTORICAL_EXCHANGE.str_source_key).all()


def test_read_types_the_session_date_and_stamps_provenance_with_the_url(
    df_out: pd.DataFrame,
) -> None:
    """Read types the session date and stamps provenance with the url."""
    assert df_out["url"].str.contains("HistoricalExchange").all()


def test_reader_declares_the_resolution_120_endpoint_with_endpoint() -> None:
    """Reader declares the resolution 120 endpoint with endpoint."""
    assert BdiHistoricalExchangeReader.str_endpoint == "HistoricalExchange"


def test_reader_declares_the_resolution_120_endpoint_with_max_pages() -> None:
    """Reader declares the resolution 120 endpoint with max pages."""
    assert BdiHistoricalExchangeReader.int_max_pages == 1
