"""Test doubles that ``served_downloads`` lacks: ranges, failures and archives."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable
from functools import partial
import io
from itertools import starmap
import re
from typing import NoReturn
import zipfile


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
    dict_members : dict[str, bytes | str]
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
