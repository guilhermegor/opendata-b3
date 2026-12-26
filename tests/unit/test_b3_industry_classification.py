"""Unit tests for ``B3IndustryClassificationReader``; tree shape copied from the live response."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from opendata_b3.market_data import B3IndustryClassificationReader


_TREE = [
    {
        "sector": "Bens Industriais",
        "subSectors": [
            {
                "describle": "Comércio",
                "segment": ["Máquinas e Equipamentos", "Material de Transporte"],
            },
            {"describle": "Construção e Engenharia", "segment": ["Construção Pesada"]},
        ],
    }
]


def test_read_flattens_tree_to_one_row_per_segment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Read flattens tree to one row per segment."""

    def _fake_download(str_url: str, path_dest: Path, *args: object, **kwargs: object) -> Path:
        path_dest.write_text(json.dumps(_TREE), encoding="utf-8")
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = B3IndustryClassificationReader().read()
    assert df_out[["SECTOR", "DESCRIBLE", "SEGMENT"]].values.tolist() == [
        ["Bens Industriais", "Comércio", "Máquinas e Equipamentos"],
        ["Bens Industriais", "Comércio", "Material de Transporte"],
        ["Bens Industriais", "Construção e Engenharia", "Construção Pesada"],
    ]


@pytest.mark.parametrize(
    "payload",
    [[], [{"sector": "X", "subSectors": [{"describle": "Y", "segment": "Zed"}]}]],
)
def test_read_drifted_tree_fails_loudly(monkeypatch: pytest.MonkeyPatch, payload: list) -> None:
    """A segment sent as a string, or an empty tree, raises instead of yielding bad rows."""

    def _fake_download(str_url: str, path_dest: Path, *args: object, **kwargs: object) -> Path:
        path_dest.write_text(json.dumps(payload), encoding="utf-8")
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    with pytest.raises(ValueError, match="b3_industry_classification"):
        B3IndustryClassificationReader().read()
