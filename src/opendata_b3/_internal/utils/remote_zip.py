"""Read one ZIP member over HTTP byte ranges, without downloading the archive.

B3 publishes some ZIPs that are tens of gigabytes (``CenariosTipoSuperficie{yymmdd}.zip`` is
24 GB with one member per risk factor). The server answers ``Range`` requests (HTTP 206), so:

- :func:`list_members` reads only the ZIP's tail (the central directory) and lists every member
  with its offset and sizes;
- :func:`iter_member` streams **one** member: it requests the member's compressed bytes block by
  block, inflates them with :mod:`zlib`, and yields decompressed chunks. A consumer that stops
  early (it has read the rows it wanted) makes no further request, and a member is never held
  whole in memory.

Transport is stdlib ``urllib`` through the download seam's SSRF-hardened opener (no redirects,
public hosts only). A server that ignores ``Range`` and answers 200 is refused up front: retrying
that would download the whole archive.
"""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
import http.client
import io
import re
import struct
from urllib import error, request
import zipfile
import zlib

from opendata_b3._internal.utils.http_downloader import (
    _OPENER,
    _USER_AGENT,
    _assert_public_host,
)
from opendata_b3._internal.utils.retry import RetryPolicy, call_with_backoff
from opendata_b3._internal.utils.typing import TypeChecker, type_checker


_HTTP_PARTIAL: int = 206
_TIMEOUT_S: int = 60
# Sizes tried, in order, for the tail that holds the central directory.
_TAIL_SIZES: tuple[int, ...] = (64 << 10, 128 << 10, 1 << 20)
_LOCAL_HEADER_LEN: int = 30
_LOCAL_HEADER_MAGIC: bytes = b"PK\x03\x04"
# The local header is 30 bytes + file name + an extra field the central directory does not
# report; the first block budgets for an extra field of this size.
_EXTRA_SLACK: int = 256
_FIRST_BLOCK: int = 64 << 10
_MAX_BLOCK: int = 8 << 20
# Inflated bytes yielded at once, so one 8 MB block of a hostile or corrupt stream (deflate
# expands up to ~1000x) cannot allocate gigabytes.
_MAX_CHUNK: int = 1 << 20
# Client errors a CDN raises under load; worth a retry, unlike 403/404/416.
_RETRYABLE_4XX: frozenset[int] = frozenset({408, 429})
_RE_CONTENT_RANGE = re.compile(r"bytes (?P<first>\d+)-(?P<last>\d+)/(?P<size>\d+)")
_RE_FROM = re.compile(r"bytes=(?P<first>\d+)-\d+")
_DEFAULT_RETRY_POLICY = RetryPolicy(int_max_attempts=3, float_base_wait_s=2.0)


class RemoteZipError(ValueError):
    """Raised when the server or the archive cannot be read by byte range (never retried)."""


@dataclass(frozen=True)
class RemoteZipMember(metaclass=TypeChecker):
    """One member of a remote ZIP, as the central directory describes it.

    Attributes
    ----------
    str_name : str
        The member's file name inside the archive.
    int_header_offset : int
        Byte offset of the member's local header in the archive.
    int_compressed_size : int
        Size of the member's compressed data.
    int_uncompressed_size : int
        Size of the member once inflated.
    int_compress_type : int
        ZIP compression method (``0`` stored, ``8`` deflate).
    """

    str_name: str
    int_header_offset: int
    int_compressed_size: int
    int_uncompressed_size: int
    int_compress_type: int


@type_checker
def _get_range(
    str_url: str, *, str_range: str, int_timeout_s: int
) -> tuple[int, dict[str, str], bytes]:
    """Issue one ``Range`` GET and return ``(status, headers, body)``.

    Isolated as the only network call of the module so a test replaces it. The 200 check is made
    **before** the body is read, so a server that ignores ``Range`` costs one header, not the
    archive.

    Parameters
    ----------
    str_url : str
        The http/https URL.
    str_range : str
        The ``Range`` header value, e.g. ``"bytes=0-99"`` or ``"bytes=-65536"``.
    int_timeout_s : int
        Socket timeout in seconds.

    Returns
    -------
    tuple of (int, dict of {str: str}, bytes)
        Status code, lower-cased response headers, and the body (empty unless 206).

    Raises
    ------
    OSError
        On a transport failure or a 5xx answer (retryable).
    RemoteZipError
        On any other status than 206 (the server does not honour ranges, or the file is gone).
    """
    _assert_public_host(str_url)
    cls_request = request.Request(  # noqa: S310
        str_url,
        headers={
            "Range": str_range,
            "Accept-Encoding": "identity",
            "User-Agent": _USER_AGENT,
        },
    )
    try:
        with _OPENER.open(cls_request, timeout=int_timeout_s) as cls_response:  # noqa: S310
            int_status = cls_response.status
            if int_status != _HTTP_PARTIAL:
                raise RemoteZipError(f"expected HTTP 206 for {str_range}, got {int_status}")
            dict_headers = {k.lower(): v for k, v in cls_response.headers.items()}
            return int_status, dict_headers, cls_response.read()
    except error.HTTPError as cls_err:
        cls_err.close()
        if cls_err.code >= 500 or cls_err.code in _RETRYABLE_4XX:  # noqa: PLR2004
            raise OSError(f"HTTP {cls_err.code} for {str_url!r}") from cls_err
        raise RemoteZipError(f"HTTP {cls_err.code} for {str_url!r} ({str_range})") from cls_err
    except error.URLError as cls_err:
        raise OSError(f"range request failed for {str_url!r}: {cls_err}") from cls_err
    except http.client.HTTPException as cls_err:
        # IncompleteRead (connection cut mid-body) is an HTTPException, not an OSError.
        raise OSError(f"range request broke off for {str_url!r}: {cls_err!r}") from cls_err


@type_checker
def _check_span(
    str_range: str, *, dict_headers: dict[str, str], bytes_body: bytes
) -> tuple[int, int]:
    """Check a 206 answer against what was asked and return ``(first_byte, archive_size)``.

    A body shorter than the ``Content-Range`` it announces (a cut connection that did not raise)
    is a transient fault and raises :class:`OSError`, so the retry schedule runs; a missing or
    unusable ``Content-Range``, or one that starts elsewhere than requested, is a server that
    cannot be trusted and raises :class:`RemoteZipError` (never retried).

    Parameters
    ----------
    str_range : str
        The ``Range`` header value that was sent.
    dict_headers : dict[str, str]
        The answer's headers, keys lower-cased.
    bytes_body : bytes
        The answer's body.

    Returns
    -------
    tuple of (int, int)
        The first byte the answer covers and the total archive size.

    Raises
    ------
    RemoteZipError
        If ``Content-Range`` is missing, unusable, or starts elsewhere than requested.
    OSError
        If the body is shorter than the ``Content-Range`` announces.
    """
    cls_match = _RE_CONTENT_RANGE.fullmatch(dict_headers.get("content-range", ""))
    if cls_match is None:
        raise RemoteZipError(f"no usable Content-Range for {str_range}")
    int_first, int_last = int(cls_match["first"]), int(cls_match["last"])
    cls_asked = _RE_FROM.fullmatch(str_range)
    if cls_asked is not None and int(cls_asked["first"]) != int_first:
        raise RemoteZipError(f"asked {str_range}, server answered from byte {int_first}")
    if len(bytes_body) != int_last - int_first + 1:
        raise OSError(f"short read for {str_range}: {len(bytes_body)} bytes")
    return int_first, int(cls_match["size"])


@type_checker
def _fetch(
    str_url: str, *, str_range: str, cls_retry_policy: RetryPolicy | None
) -> tuple[dict[str, str], bytes]:
    """Run :func:`_get_range` + :func:`_check_span` under the retry schedule.

    Parameters
    ----------
    str_url : str
        The archive URL.
    str_range : str
        The ``Range`` header value to send.
    cls_retry_policy : RetryPolicy or None
        Retry schedule; ``None`` uses the module default.

    Returns
    -------
    tuple of (dict[str, str], bytes)
        Headers and body of an answer whose body matches its ``Content-Range``.
    """

    def _once() -> tuple[dict[str, str], bytes]:
        """Fetch and validate one range answer.

        Returns
        -------
        tuple of (dict[str, str], bytes)
            Headers and body of a validated answer.
        """
        _, dict_headers, bytes_body = _get_range(
            str_url, str_range=str_range, int_timeout_s=_TIMEOUT_S
        )
        _check_span(str_range, dict_headers=dict_headers, bytes_body=bytes_body)
        return dict_headers, bytes_body

    return call_with_backoff(
        _once, cls_policy=cls_retry_policy or _DEFAULT_RETRY_POLICY, str_label="remote_zip"
    )


class _TailFile(io.RawIOBase):
    """Seekable read-only view of a whole archive of which only the last bytes are known."""

    def __init__(self, bytes_tail: bytes, *, int_size: int) -> None:
        """Wrap the fetched tail of an archive of known total size.

        Parameters
        ----------
        bytes_tail : bytes
            The last bytes of the archive.
        int_size : int
            Total archive size in bytes.
        """
        self._bytes_tail = bytes_tail
        self._int_size = int_size
        self._int_start = int_size - len(bytes_tail)
        self._int_pos = 0

    def readable(self) -> bool:  # noqa: PLR6301 -- io.RawIOBase override
        """Report that the view can be read.

        Returns
        -------
        bool
            Always ``True``.
        """
        return True

    def seekable(self) -> bool:  # noqa: PLR6301 -- io.RawIOBase override
        """Report that the view supports seeking.

        Returns
        -------
        bool
            Always ``True``.
        """
        return True

    def tell(self) -> int:
        """Return the current position.

        Returns
        -------
        int
            Offset from the start of the whole archive.
        """
        return self._int_pos

    def seek(self, int_off: int, int_whence: int = 0) -> int:  # noqa: PLR0917 -- io.RawIOBase's signature
        """Move the position.

        Parameters
        ----------
        int_off : int
            Offset relative to the reference chosen by ``int_whence``.
        int_whence : int
            ``0`` from the start, ``1`` from the current position, ``2`` from the end.

        Returns
        -------
        int
            The new position.
        """
        self._int_pos = (int_off, self._int_pos + int_off, self._int_size + int_off)[int_whence]
        return self._int_pos

    def read(self, int_n: int = -1) -> bytes:
        """Read up to ``int_n`` bytes from the current position.

        Parameters
        ----------
        int_n : int
            Maximum bytes to read; negative reads to the end of the archive.

        Returns
        -------
        bytes
            The bytes read.

        Raises
        ------
        RemoteZipError
            If the position lies before the fetched tail.
        """
        if self._int_pos < self._int_start:
            raise RemoteZipError("central directory lies before the fetched tail")
        int_end = self._int_size if int_n < 0 else min(self._int_pos + int_n, self._int_size)
        bytes_out = self._bytes_tail[self._int_pos - self._int_start : int_end - self._int_start]
        self._int_pos = int_end
        return bytes_out


@type_checker
def list_members(
    str_url: str, *, cls_retry_policy: RetryPolicy | None = None
) -> list[RemoteZipMember]:
    """List the members of a remote ZIP by reading only its tail.

    Requests the last 64 KB (one request) and lets :mod:`zipfile` parse the central directory;
    when that is not enough (an archive with many more members) it retries with 128 KB, then
    1 MB.

    Parameters
    ----------
    str_url : str
        The archive URL.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for transient failures; ``None`` uses 3 attempts, 2 s exponential.

    Returns
    -------
    list of RemoteZipMember
        Every member in central-directory order.

    Raises
    ------
    RemoteZipError
        If the server does not honour ranges or no tail size holds the central directory.
    """
    for int_tail in _TAIL_SIZES:
        dict_headers, bytes_tail = _fetch(
            str_url, str_range=f"bytes=-{int_tail}", cls_retry_policy=cls_retry_policy
        )
        int_size = int(dict_headers["content-range"].rsplit("/", 1)[1])
        try:
            with zipfile.ZipFile(_TailFile(bytes_tail, int_size=int_size)) as cls_zip:
                return [
                    RemoteZipMember(
                        i.filename,
                        i.header_offset,
                        i.compress_size,
                        i.file_size,
                        i.compress_type,
                    )
                    for i in cls_zip.infolist()
                ]
        except (zipfile.BadZipFile, RemoteZipError):
            continue
    raise RemoteZipError(f"central directory of {str_url!r} not found in the last 1 MB")


@type_checker
def _strip_local_header(bytes_head: bytes, *, str_name: str) -> bytes | None:
    """Return the data after the member's local header, or ``None`` while it is incomplete.

    Parameters
    ----------
    bytes_head : bytes
        The bytes received so far, starting at the local header.
    str_name : str
        The member name, for the error message.

    Returns
    -------
    bytes or None
        The compressed bytes that follow the header.

    Raises
    ------
    RemoteZipError
        If the bytes do not start with a local header.
    """
    if len(bytes_head) < _LOCAL_HEADER_LEN:
        return None
    if bytes_head[:4] != _LOCAL_HEADER_MAGIC:
        raise RemoteZipError(f"{str_name}: bad local header")
    int_name, int_extra = struct.unpack("<HH", bytes_head[26:30])
    int_skip = _LOCAL_HEADER_LEN + int_name + int_extra
    return None if len(bytes_head) < int_skip else bytes_head[int_skip:]


@type_checker
def iter_member(
    str_url: str,
    *,
    cls_member: RemoteZipMember,
    int_first_block: int = _FIRST_BLOCK,
    cls_retry_policy: RetryPolicy | None = None,
) -> Generator[bytes, None, None]:
    """Stream one member's decompressed bytes, one range request per block.

    The first request covers the local header plus ``int_first_block`` bytes; each later block
    doubles up to 8 MB. The generator is lazy, so a caller that stops iterating (or closes it)
    makes no further request: reading just the head of a 100 MB member costs one small request.

    Parameters
    ----------
    str_url : str
        The archive URL.
    cls_member : RemoteZipMember
        The member to read, from :func:`list_members`.
    int_first_block : int, optional
        Compressed bytes requested first (default 64 KB).
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for transient failures.

    Yields
    ------
    bytes
        Consecutive decompressed chunks of the member.

    Raises
    ------
    RemoteZipError
        If the member is neither stored nor deflated, or its local header is malformed.
    """
    if cls_member.int_compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
        raise RemoteZipError(f"{cls_member.str_name}: unsupported compression method")
    int_pos = cls_member.int_header_offset
    int_limit = (
        int_pos
        + _LOCAL_HEADER_LEN
        + len(cls_member.str_name.encode())
        + _EXTRA_SLACK
        + cls_member.int_compressed_size
    )
    cls_inflate = zlib.decompressobj(-15)
    bool_deflated = cls_member.int_compress_type == zipfile.ZIP_DEFLATED
    bytes_head = b""
    bool_header_done = False
    int_left = cls_member.int_compressed_size
    int_emitted = 0

    def _inflate(bytes_in: bytes) -> Generator[bytes, None, None]:
        """Inflate in pieces of at most :data:`_MAX_CHUNK`; corrupt data is an error.

        Parameters
        ----------
        bytes_in : bytes
            Raw deflate bytes to feed the decompressor.

        Yields
        ------
        bytes
            Decompressed pieces, each at most :data:`_MAX_CHUNK` long.

        Raises
        ------
        RemoteZipError
            If the deflate stream is corrupt.
        """
        bytes_pending = bytes_in
        try:
            while bytes_pending:
                bytes_out = cls_inflate.decompress(bytes_pending, _MAX_CHUNK)
                bytes_pending = cls_inflate.unconsumed_tail
                if bytes_out:
                    yield bytes_out
        except zlib.error as cls_err:
            raise RemoteZipError(f"corrupt deflate stream: {cls_err}") from cls_err

    int_block = int_first_block + int_limit - int_pos - cls_member.int_compressed_size
    while int_left > 0 and int_pos < int_limit:
        int_stop = min(int_pos + int_block, int_limit)
        _, bytes_body = _fetch(
            str_url, str_range=f"bytes={int_pos}-{int_stop - 1}", cls_retry_policy=cls_retry_policy
        )
        # A server may answer less than asked (RFC 9110); continue from what it gave.
        int_pos += len(bytes_body)
        int_block = min(int_block * 2, _MAX_BLOCK)
        if not bool_header_done:
            bytes_head += bytes_body
            bytes_data = _strip_local_header(bytes_head, str_name=cls_member.str_name)
            if bytes_data is None:
                continue
            bytes_body, bytes_head, bool_header_done = bytes_data, b"", True
        bytes_take = bytes_body[:int_left]
        int_left -= len(bytes_take)
        for bytes_out in _inflate(bytes_take) if bool_deflated else [bytes_take]:
            int_emitted += len(bytes_out)
            if int_emitted > cls_member.int_uncompressed_size:
                raise RemoteZipError(f"{cls_member.str_name}: inflates past its declared size")
            yield bytes_out
    if int_left > 0:
        raise RemoteZipError(f"{cls_member.str_name}: archive ended {int_left} bytes early")
    bytes_rest = cls_inflate.flush() if bool_deflated else b""
    int_emitted += len(bytes_rest)
    if bytes_rest:
        yield bytes_rest
    if int_emitted != cls_member.int_uncompressed_size:
        raise RemoteZipError(f"{cls_member.str_name}: inflated {int_emitted} bytes, expected size")
