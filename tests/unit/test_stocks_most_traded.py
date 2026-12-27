"""Unit tests for the reader of the BDI table ``InCash``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 6 rows of the live response of session 2026-12-01,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_most_traded import (  # noqa: E501
    BDI_STOCKS_MOST_TRADED,
)
from opendata_b3.daily_bulletin import BdiStocksMostTradedReader


_DATE = date.fromisoformat("2026-12-01")
_COLUMNS = ["TckrSymb", "Cod", "VlmTradedDay", "Participation"]
_RAW_ROWS = (
    '[["ITUB4","PN  EJ  N1",954275.162,3.160971845503926,null],'
    '["PETR4","PN      N2",2213302.964,7.331416171528092,null],'
    '["BBAS3","ON      NM",1248733.441,4.136344952400886,null],'
    '["B3SA3","ON      NM",1042065.854,3.4517725670984247,null],'
    '["VALE3","ON      NM",900934.589,2.9842848099504984,null],'
    '["BBDC4","PN      N1",865861.319,3.227668919462322,null]]'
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


def test_reader_targets_its_table_and_reads_one_page() -> None:
    """The URL names B3's table and session; the endpoint echoes page 1, so one page."""
    str_url = BdiStocksMostTradedReader(_DATE).build_url(1)

    assert "/InCash/2026-12-01/2026-12-01/" in str_url
    assert BdiStocksMostTradedReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_row_with_the_contract_columns() -> None:
    """All 6 rows survive, the fifth unnamed value dropped, tickers as text."""
    df_out = BdiStocksMostTradedReader(_DATE).read()

    assert len(df_out) == 6
    assert list(df_out.columns[:4]) == list(BDI_STOCKS_MOST_TRADED.tuple_required)
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["COD"].dtype) == "string"
    assert (df_out["source_key"] == "bdi_stocks_most_traded").all()


@pytest.mark.usefixtures("_patch_download")
def test_numbers_are_exact_decimals_from_the_source_text() -> None:
    """Both numeric columns hold Decimal values equal to the source's printed digits."""
    df_out = BdiStocksMostTradedReader(_DATE).read()

    assert df_out["VLM_TRADED_DAY"].iloc[1] == Decimal("2213302.964")
    for str_col in ("VLM_TRADED_DAY", "PARTICIPATION"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
