"""Unit tests for the variable-income trade-by-trade reader.

The fixture is the header and two whole lines of ``type=2`` of 2026-12-22, bytes untouched; the
server sends such a text file inside a ZIP, so the test zips it. The checks shared with the
derivatives reader are tested there.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import zipfile

import pytest

from opendata_b3.daily_bulletin import BdiTickByTickVariableIncomeReader


_FIXTURES = Path(__file__).parents[1] / "fixtures" / "bdi_tick_by_tick_variable_income"


def test_reads_the_type_2_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader asks for ``type=2`` and types its rows."""

    def _fake_download(str_url: str, path_dest: Path, *args: object, **kwargs: object) -> Path:
        assert str_url == "https://drp.b3.com.br/rapinegocios/tickercsv/2026-12-22?type=2"
        with zipfile.ZipFile(path_dest, "w") as cls_zip:
            cls_zip.write(_FIXTURES / "trades_2026-12-22.txt", "trades.txt")
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = BdiTickByTickVariableIncomeReader(date(2026, 12, 22)).read()
    assert df_out["CODIGO_INSTRUMENTO"].tolist() == ["BAER39", "LFTB11"]
    assert df_out["PRECO_NEGOCIO"].tolist() == [Decimal("21.080"), Decimal("130.950")]
    assert df_out["TIPO_SESSAO_PREGAO"].tolist() == ["1", "6"]
    assert df_out["source_key"].iloc[0] == "bdi_tick_by_tick_variable_income"
