"""Stand-ins for the download seam, shared by the reader tests.

Every reader reaches the network through ``http_downloader.download_file``; these replace it with a
function that writes a body chosen by the requested URL.
"""

from __future__ import annotations

from collections.abc import Callable
import functools
import json
from pathlib import Path

import pytest


SEAM = "opendata_b3._internal.utils.http_downloader.download_file"
ATTEMPT_SEAM = "opendata_b3._internal.utils.http_downloader._download_once"


def _write_body(
    str_url: str,
    *,
    path_dest: Path,
    fn_body: Callable[[str], bytes],
    list_urls: list[str],
    **_kwargs: object,
) -> Path:
    list_urls.append(str_url)
    path_dest.parent.mkdir(parents=True, exist_ok=True)
    path_dest.write_bytes(fn_body(str_url))
    return path_dest


def serve(monkeypatch: pytest.MonkeyPatch, *, fn_body: Callable[[str], bytes]) -> list[str]:
    """Make every download write ``fn_body(url)``.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    fn_body : Callable[[str], bytes]
        Returns the body to write for a requested URL.

    Returns
    -------
    list of str
        Every requested URL, in order, filled as the reader downloads.
    """
    list_urls: list[str] = []
    monkeypatch.setattr(SEAM, functools.partial(_write_body, fn_body=fn_body, list_urls=list_urls))
    return list_urls


def _fail(str_url: str, *, list_urls: list[str], **_kwargs: object) -> Path:
    list_urls.append(str_url)
    raise OSError("boom")


def fail_attempts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Make every transport attempt fail, below the retry loop.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace one transport attempt.

    Returns
    -------
    list of str
        One URL per attempt, filled as the reader downloads.
    """
    list_urls: list[str] = []
    monkeypatch.setattr(ATTEMPT_SEAM, functools.partial(_fail, list_urls=list_urls))
    return list_urls


def page_number(str_url: str) -> int:
    """Return the page number of a BDI table URL.

    Parameters
    ----------
    str_url : str
        A ``.../{page}/{page_size}`` URL, with or without a query string.

    Returns
    -------
    int
        The requested page.
    """
    return int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])


def bdi_body(list_columns: list[str], *, str_values: str) -> bytes:
    """Return a BDI table response, keeping the number literals of ``str_values``.

    Parameters
    ----------
    list_columns : list of str
        The header names, as the API sends them.
    str_values : str
        The ``values`` array as raw JSON text.

    Returns
    -------
    bytes
        The encoded response body.
    """
    str_columns = json.dumps([{"name": str_name} for str_name in list_columns])
    return f'{{"table": {{"columns": {str_columns}, "values": {str_values}}}}}'.encode()


def serve_bdi(
    monkeypatch: pytest.MonkeyPatch,
    *,
    list_columns: list[str],
    dict_pages: dict[int, str],
    str_other: str = "[]",
) -> list[str]:
    """Serve a BDI table page by page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    list_columns : list of str
        The header names, as the API sends them.
    dict_pages : dict
        Page number to its ``values`` array as raw JSON text.
    str_other : str, optional
        The ``values`` text of every page not in ``dict_pages``; empty by default.

    Returns
    -------
    list of str
        Every requested URL, in order.
    """
    return serve(
        monkeypatch,
        fn_body=lambda str_url: bdi_body(
            list_columns, str_values=dict_pages.get(page_number(str_url), str_other)
        ),
    )
