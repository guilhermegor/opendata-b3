"""Every Python block of ``README.md`` and ``docs/usage.md`` runs as published, offline.

Each block runs on its own, so it must carry its own imports. The download seam serves one BDI row
and the price report fixture, and the bronze directory the pages name is moved under ``tmp_path``.
"""

from __future__ import annotations

from itertools import chain
import json
from pathlib import Path
import re
import runpy

import pytest


_PATH_ROOT = Path(__file__).resolve().parents[2]
_TUPLE_PAGES = ("README.md", "docs/usage.md")
_PATH_PRICE_REPORT = _PATH_ROOT / "tests" / "fixtures" / "price_report_PR_sample.zip"
_TUPLE_BTB_COLUMNS = (
    "RptDt",
    "DtRef",
    "TckrSymb",
    "ISIN",
    "Company",
    "Type",
    "Market",
    "StockBalance",
    "AvgPric",
    "Balance",
)
_TUPLE_BTB_ROW = (
    "2025-01-02T00:00:00",
    "2025-01-02T00:00:00",
    "PETR4",
    "BRPETRACNPR6",
    "PETROBRAS",
    "PN",
    "Registro",
    1_250_000,
    38.4712,
    48_089_000.55,
)


def _blocks_of(str_page: str) -> list[str]:
    """Return the Python blocks of one published page.

    Parameters
    ----------
    str_page : str
        Path of the page, relative to the repository root.

    Returns
    -------
    list of str
        The source of each fenced ``python`` block.
    """
    str_text = (_PATH_ROOT / str_page).read_text(encoding="utf-8")
    return re.findall(r"^```python\n(.*?)^```", str_text, flags=re.MULTILINE | re.DOTALL)


def _btb_page(list_rows: list[tuple[object, ...]]) -> bytes:
    """Return one BDI table page holding the given rows.

    Parameters
    ----------
    list_rows : list of tuple
        Positional rows of the page.

    Returns
    -------
    bytes
        The JSON body, as the API sends it.
    """
    list_columns = [{"name": str_name} for str_name in _TUPLE_BTB_COLUMNS]
    return json.dumps({"table": {"columns": list_columns, "values": list_rows}}).encode("utf-8")


@pytest.fixture
def _offline_source(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the download seam with the two sources the examples read.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the seam at its own module boundary.
    """
    dict_bodies = {"1": _btb_page([_TUPLE_BTB_ROW])}

    def _fake_download(str_url: str, *, path_dest: Path, **dict_options: object) -> Path:
        """Write the body the URL asks for.

        Parameters
        ----------
        str_url : str
            Requested URL.
        path_dest : pathlib.Path
            File to write.
        **dict_options : object
            Transport options, unused offline.

        Returns
        -------
        pathlib.Path
            The written file.
        """
        str_page = str_url.split("?", maxsplit=1)[0].split("/")[-2]
        dict_archives = {"filelist=PR261204.zip": _PATH_PRICE_REPORT.read_bytes()}
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(
            dict_archives.get(
                str_url.rsplit("?", maxsplit=1)[-1], dict_bodies.get(str_page, _btb_page([]))
            )
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.mark.usefixtures("_offline_source")
@pytest.mark.parametrize("str_block", list(chain.from_iterable(map(_blocks_of, _TUPLE_PAGES))))
def test_published_example_reads_rows(str_block: str, *, tmp_path: Path) -> None:
    """A published example runs as written and leaves a non-empty frame in ``df``.

    Parameters
    ----------
    str_block : str
        Source of the example.
    tmp_path : pathlib.Path
        Scratch directory for the script and the bronze files.
    """
    path_script = tmp_path / "example.py"
    path_script.write_text(
        str_block.replace("/data/bronze/b3", (tmp_path / "bronze").as_posix()), encoding="utf-8"
    )

    assert len(runpy.run_path(str(path_script))["df"]) > 0
