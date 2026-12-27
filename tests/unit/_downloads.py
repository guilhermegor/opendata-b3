"""Stand-ins for the download seam, shared by the reader tests.

A test describes what the source answers as a function of the URL; :func:`serve_downloads`
replaces the download seam at its own module boundary with one that writes that answer.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable
from functools import partial
import io
from itertools import starmap
import json
from pathlib import Path
import re
from typing import NoReturn
import zipfile

import pytest


def write_answer(
    str_url: str, *, fn_answer: Callable[[str], bytes], path_dest: Path, **_kwargs: object
) -> Path:
    """Write the answer for ``str_url`` where the download seam was asked to put it.

    Parameters
    ----------
    str_url : str
        Requested URL.
    fn_answer : Callable[[str], bytes]
        Body the source answers for a URL.
    path_dest : Path
        Destination file.
    **_kwargs : object
        Timeout, payload and content type of the real seam, not used here.

    Returns
    -------
    Path
        ``path_dest``.
    """
    path_dest.parent.mkdir(parents=True, exist_ok=True)
    path_dest.write_bytes(fn_answer(str_url))
    return path_dest


def serve_downloads(monkeypatch: pytest.MonkeyPatch, *, fn_answer: Callable[[str], bytes]) -> None:
    """Replace the download seam with one that writes ``fn_answer(url)``.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the seam.
    fn_answer : Callable[[str], bytes]
        Body the source answers for a URL.
    """
    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file",
        partial(write_answer, fn_answer=fn_answer),
    )


def _record_url(str_url: str, *, list_urls: list[str], fn_answer: Callable[[str], bytes]) -> bytes:
    """Note the requested URL, then answer it.

    Parameters
    ----------
    str_url : str
        Requested URL.
    list_urls : list of str
        Receives the URL.
    fn_answer : Callable[[str], bytes]
        Body the source answers for a URL.

    Returns
    -------
    bytes
        The answer.
    """
    list_urls.append(str_url)
    return fn_answer(str_url)


def recording(
    list_urls: list[str], *, fn_answer: Callable[[str], bytes]
) -> Callable[[str], bytes]:
    """Wrap an answer so that every requested URL is appended to ``list_urls``.

    Parameters
    ----------
    list_urls : list of str
        Receives the URLs, in request order.
    fn_answer : Callable[[str], bytes]
        Body the source answers for a URL.

    Returns
    -------
    Callable[[str], bytes]
        The recording answer.
    """
    return partial(_record_url, list_urls=list_urls, fn_answer=fn_answer)


def _raise(*_args: object, cls_error: BaseException, **_kwargs: object) -> NoReturn:
    """Raise ``cls_error`` whatever the call.

    Parameters
    ----------
    *_args : object
        Ignored.
    cls_error : BaseException
        Error to raise.
    **_kwargs : object
        Ignored.

    Raises
    ------
    BaseException
        ``cls_error``.
    """
    raise cls_error


def raising(cls_error: BaseException) -> Callable[..., NoReturn]:
    """Build a stand-in that fails every call with ``cls_error``.

    Parameters
    ----------
    cls_error : BaseException
        Error to raise.

    Returns
    -------
    Callable[..., NoReturn]
        The failing stand-in.
    """
    return partial(_raise, cls_error=cls_error)


def answer_range(
    _str_url: str, *, str_range: str, bytes_zip: bytes, list_ranges: list[str], **_kwargs: object
) -> tuple[int, dict[str, str], bytes]:
    """Answer one ``Range`` request over ``bytes_zip``, as ``remote_zip._get_range`` does.

    Parameters
    ----------
    _str_url : str
        Requested URL.
    str_range : str
        ``bytes=start-end`` or the suffix form ``bytes=-length``.
    bytes_zip : bytes
        The whole remote file.
    list_ranges : list of str
        Receives the range asked for.
    **_kwargs : object
        Timeout of the real seam.

    Returns
    -------
    tuple of (int, dict, bytes)
        Status 206, the ``content-range`` header and the slice.
    """
    list_ranges.append(str_range)
    int_size = len(bytes_zip)
    cls_match = re.fullmatch(r"bytes=(-?)(\d+)(?:-(\d+))?", str_range)
    int_start, int_end = (
        (max(int_size - int(cls_match.group(2)), 0), int_size - 1)
        if cls_match.group(1)
        else (int(cls_match.group(2)), min(int(cls_match.group(3)), int_size - 1))
    )
    dict_headers = {"content-range": f"bytes {int_start}-{int_end}/{int_size}"}
    return 206, dict_headers, bytes_zip[int_start : int_end + 1]


def page_number(str_url: str) -> int:
    """Read the page number of a daily bulletin URL (``.../{page}/{size}``).

    Parameters
    ----------
    str_url : str
        Requested URL, with or without a query string.

    Returns
    -------
    int
        The page asked for.
    """
    return int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])


def table_body(list_columns: list[str], *, list_rows: list[list[object]]) -> bytes:
    """Build the body of a daily bulletin table answer.

    Parameters
    ----------
    list_columns : list of str
        Source column names, in order.
    list_rows : list of list of object
        Positional rows.

    Returns
    -------
    bytes
        The JSON document.
    """
    dict_table = {
        "columns": [{"name": str_name} for str_name in list_columns],
        "values": list_rows,
    }
    return json.dumps({"table": dict_table}).encode("utf-8")


def raw_table_body(list_columns: list[str], *, str_rows: str) -> bytes:
    """Build a table answer around rows given as JSON text, keeping their number literals.

    Parameters
    ----------
    list_columns : list of str
        Source column names, in order.
    str_rows : str
        JSON array of positional rows, served verbatim.

    Returns
    -------
    bytes
        The JSON document.
    """
    str_columns = json.dumps([{"name": str_name} for str_name in list_columns])
    return f'{{"table": {{"columns": {str_columns}, "values": {str_rows}}}}}'.encode()


def run_all(iterable_calls: Iterable[object]) -> None:
    """Run every call of a lazy ``map``, discarding the results.

    Parameters
    ----------
    iterable_calls : Iterable[object]
        Lazy iterator whose items are calls made for their effect.
    """
    deque(iterable_calls, maxlen=0)


def zip_bytes(dict_members: dict[str, bytes | str]) -> bytes:
    """Build a ZIP archive holding ``dict_members``.

    Parameters
    ----------
    dict_members : dict of str to bytes or str
        Member name to content, in archive order.

    Returns
    -------
    bytes
        The archive.
    """
    cls_buffer = io.BytesIO()
    with zipfile.ZipFile(cls_buffer, "w") as cls_zip:
        run_all(starmap(cls_zip.writestr, dict_members.items()))
    return cls_buffer.getvalue()
