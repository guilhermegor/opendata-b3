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

``_TAIL_SIZES``: Sizes tried, in order, for the tail that holds the central directory.

``_EXTRA_SLACK``: The local header is 30 bytes + file name + an extra field the central directory
does not report; the first block budgets for an extra field of this size.

``_MAX_CHUNK``: Inflated bytes yielded at once, so one 8 MB block of a hostile or corrupt stream
(deflate expands up to ~1000x) cannot allocate gigabytes.

``_RETRYABLE_4XX``: Client errors a CDN raises under load; worth a retry, unlike 403/404/416.
"""

from __future__ import annotations

from collections.abc import Generator, Iterable, Iterator
from dataclasses import dataclass
import functools
import http.client
import io
import itertools
import operator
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
_TAIL_SIZES: tuple[int, ...] = (64 << 10, 128 << 10, 1 << 20)
_LOCAL_HEADER_LEN: int = 30
_LOCAL_HEADER_MAGIC: bytes = b"PK\x03\x04"
_EXTRA_SLACK: int = 256
_FIRST_BLOCK: int = 64 << 10
_MAX_BLOCK: int = 8 << 20
_MAX_CHUNK: int = 1 << 20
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


@functools.singledispatch
@type_checker
def _range_error(cls_err: object, *, str_url: str, str_range: str) -> Exception:
    """Translate a transport failure of a range request into the error to raise.

    Parameters
    ----------
    cls_err : object
        What the transport raised.
    str_url : str
        The archive URL.
    str_range : str
        The ``Range`` header value that was sent.

    Returns
    -------
    Exception
        ``OSError`` for what is worth retrying, :class:`RemoteZipError` for what is not.

    Raises
    ------
    TypeError
        For an exception type the transport is not expected to raise.
    """
    raise TypeError(f"unexpected {type(cls_err).__name__} for {str_url!r} ({str_range})")


@_range_error.register
@type_checker
def _http_status_error(cls_err: error.HTTPError, *, str_url: str, str_range: str) -> Exception:
    """Translate an HTTP error status, closing the response it holds open.

    Parameters
    ----------
    cls_err : urllib.error.HTTPError
        The answer.
    str_url : str
        The archive URL.
    str_range : str
        The ``Range`` header value that was sent.

    Returns
    -------
    Exception
        ``OSError`` for a 5xx or a throttling 4xx, else :class:`RemoteZipError`.
    """
    cls_err.close()
    if cls_err.code >= 500 or cls_err.code in _RETRYABLE_4XX:  # noqa: PLR2004
        return OSError(f"HTTP {cls_err.code} for {str_url!r}")
    return RemoteZipError(f"HTTP {cls_err.code} for {str_url!r} ({str_range})")


@_range_error.register
@type_checker
def _url_error(cls_err: error.URLError, *, str_url: str, str_range: str) -> Exception:
    """Translate a failure to reach the server.

    Parameters
    ----------
    cls_err : urllib.error.URLError
        The failure.
    str_url : str
        The archive URL.
    str_range : str
        The ``Range`` header value that was sent.

    Returns
    -------
    Exception
        A retryable ``OSError``.
    """
    return OSError(f"range request failed for {str_url!r}: {cls_err}")


@_range_error.register
@type_checker
def _broken_body_error(
    cls_err: http.client.HTTPException, *, str_url: str, str_range: str
) -> Exception:
    """Translate a connection cut mid-body.

    ``IncompleteRead`` is an ``HTTPException``, not an ``OSError``.

    Parameters
    ----------
    cls_err : http.client.HTTPException
        The failure.
    str_url : str
        The archive URL.
    str_range : str
        The ``Range`` header value that was sent.

    Returns
    -------
    Exception
        A retryable ``OSError``.
    """
    return OSError(f"range request broke off for {str_url!r}: {cls_err!r}")


@type_checker
def _require_partial(int_status: int, *, str_range: str) -> None:
    """Refuse a server that answered anything but 206, as it ignored the ``Range``.

    Parameters
    ----------
    int_status : int
        The answer's status.
    str_range : str
        The ``Range`` header value that was sent.

    Raises
    ------
    RemoteZipError
        If the status is not 206.
    """
    if int_status != _HTTP_PARTIAL:
        raise RemoteZipError(f"expected HTTP 206 for {str_range}, got {int_status}")


@type_checker
def _get_range(
    str_url: str, *, str_range: str, int_timeout_s: int
) -> tuple[int, dict[str, str], bytes]:
    """Request one byte range and return ``(status, headers, body)``, refusing non-206 answers.

    The status is checked before the body is read, so a server that ignores ``Range`` costs one
    header, not the archive.

    Parameters
    ----------
    str_url : str
        Archive URL.
    str_range : str
        The ``Range`` header value, e.g. ``bytes=0-99`` or ``bytes=-65536``.
    int_timeout_s : int
        Socket timeout in seconds.

    Returns
    -------
    tuple of (int, dict[str, str], bytes)
        Status (always 206), lower-cased headers and body.

    Raises
    ------
    RemoteZipError
        If the server answers anything but 206 — a 200 means it ignored ``Range``.
    OSError
        On a transport failure, which the caller retries.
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
            _require_partial(int_status, str_range=str_range)
            dict_headers = {k.lower(): v for k, v in cls_response.headers.items()}
            return int_status, dict_headers, cls_response.read()
    except (error.URLError, http.client.HTTPException) as cls_err:
        raise _range_error(cls_err, str_url=str_url, str_range=str_range) from cls_err


@type_checker
def _require_content_range(str_range: str, *, dict_headers: dict[str, str]) -> re.Match[str]:
    """Return the parsed ``Content-Range`` of an answer.

    Parameters
    ----------
    str_range : str
        The ``Range`` header value that was sent.
    dict_headers : dict of {str: str}
        Lower-cased response headers.

    Returns
    -------
    re.Match
        The match, with the ``first``, ``last`` and ``size`` groups.

    Raises
    ------
    RemoteZipError
        If there is no usable ``Content-Range``.
    """
    cls_match = _RE_CONTENT_RANGE.fullmatch(dict_headers.get("content-range", ""))
    if cls_match is None:
        raise RemoteZipError(f"no usable Content-Range for {str_range}")
    return cls_match


@type_checker
def _require_start(str_range: str, *, int_first: int) -> None:
    """Refuse an answer that does not start at the first byte asked for.

    Parameters
    ----------
    str_range : str
        The ``Range`` header value that was sent.
    int_first : int
        The first byte the server says it answered.

    Raises
    ------
    RemoteZipError
        If a ``bytes=a-b`` request was answered from another byte.
    """
    cls_asked = _RE_FROM.fullmatch(str_range)
    if cls_asked is not None and int(cls_asked["first"]) != int_first:
        raise RemoteZipError(f"asked {str_range}, server answered from byte {int_first}")


@type_checker
def _check_span(
    str_range: str, *, dict_headers: dict[str, str], bytes_body: bytes
) -> tuple[int, int]:
    """Verify that an answer's body matches its ``Content-Range`` and return (first, size).

    Parameters
    ----------
    str_range : str
        The ``Range`` header value that was sent.
    dict_headers : dict[str, str]
        Lower-cased response headers.
    bytes_body : bytes
        Response body.

    Returns
    -------
    tuple of (int, int)
        The first byte position answered and the whole archive's size.

    Raises
    ------
    RemoteZipError
        If there is no usable ``Content-Range``, or a ``bytes=a-b`` request was answered from
        another start.
    OSError
        If the body is shorter than the range claims (a truncated transfer — retried).
    """
    cls_match = _require_content_range(str_range, dict_headers=dict_headers)
    int_first, int_last = int(cls_match["first"]), int(cls_match["last"])
    _require_start(str_range, int_first=int_first)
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
def _members_in_tail(
    str_url: str, *, int_tail: int, cls_retry_policy: RetryPolicy | None
) -> list[RemoteZipMember] | None:
    """List the members if the central directory fits in the last ``int_tail`` bytes.

    Parameters
    ----------
    str_url : str
        Archive URL.
    int_tail : int
        How many bytes of the end to fetch.
    cls_retry_policy : RetryPolicy or None
        Retry schedule.

    Returns
    -------
    list of RemoteZipMember or None
        ``None`` when the tail is too short to hold the whole directory.
    """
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
        return None


@type_checker
def list_members(
    str_url: str, *, cls_retry_policy: RetryPolicy | None = None
) -> list[RemoteZipMember]:
    """List every member of a remote ZIP from its central directory alone.

    Parameters
    ----------
    str_url : str
        Archive URL (``http``/``https``, public host).
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for transient failures; ``None`` uses 3 attempts, 2 s exponential.

    Returns
    -------
    list of RemoteZipMember
        In central-directory order.

    Raises
    ------
    RemoteZipError
        If the server ignores ``Range`` or the archive has no readable central directory.
    OSError
        On a transport failure that outlasts the retry schedule.
    """
    iter_listings = (
        _members_in_tail(str_url, int_tail=int_tail, cls_retry_policy=cls_retry_policy)
        for int_tail in _TAIL_SIZES
    )
    list_found = next((list_item for list_item in iter_listings if list_item is not None), None)
    if list_found is None:
        raise RemoteZipError(f"central directory of {str_url!r} not found in the last 1 MB")
    return list_found


@type_checker
def _require_header_magic(bytes_head: bytes, *, str_name: str) -> None:
    """Refuse bytes that do not start a ZIP local header.

    Parameters
    ----------
    bytes_head : bytes
        The bytes starting at the member's header offset.
    str_name : str
        The member name, for the error message.

    Raises
    ------
    RemoteZipError
        If the signature is wrong.
    """
    if bytes_head[:4] != _LOCAL_HEADER_MAGIC:
        raise RemoteZipError(f"{str_name}: bad local header")


@type_checker
def _strip_local_header(bytes_head: bytes, *, str_name: str) -> bytes | None:
    """Return the compressed data that follows a member's local header, or ``None`` if partial.

    Parameters
    ----------
    bytes_head : bytes
        The bytes received so far, starting at the member's header offset.
    str_name : str
        The member name, for error messages.

    Returns
    -------
    bytes or None
        The data after the header, or ``None`` while the header is incomplete.

    Raises
    ------
    RemoteZipError
        If the bytes are not a local header.
    """
    if len(bytes_head) < _LOCAL_HEADER_LEN:
        return None
    _require_header_magic(bytes_head, str_name=str_name)
    int_name, int_extra = struct.unpack("<HH", bytes_head[26:30])
    int_skip = _LOCAL_HEADER_LEN + int_name + int_extra
    return None if len(bytes_head) < int_skip else bytes_head[int_skip:]


class _Codec(metaclass=TypeChecker):
    """What every codec knows: the member it reads, for its errors."""

    def __init__(self, str_name: str) -> None:
        """Remember the member's name.

        Parameters
        ----------
        str_name : str
            The member name.
        """
        self._str_name = str_name


class _StoredCodec(_Codec):
    """A stored (uncompressed) member: the bytes pass through."""

    def feed(self, bytes_in: bytes) -> Iterable[bytes]:  # noqa: PLR6301 -- codec interface
        """Return the piece unchanged.

        Parameters
        ----------
        bytes_in : bytes
            Member data.

        Returns
        -------
        collections.abc.Iterable of bytes
            The one piece.
        """
        return (bytes_in,)

    def flush(self) -> bytes:  # noqa: PLR6301 -- codec interface
        """Return what is still buffered: nothing.

        Returns
        -------
        bytes
            Empty.
        """
        return b""


class _DeflateCodec(_Codec):
    """A deflated member, inflated in pieces of at most :data:`_MAX_CHUNK`."""

    def __init__(self, str_name: str) -> None:
        """Start a raw deflate stream.

        Parameters
        ----------
        str_name : str
            The member name.
        """
        super().__init__(str_name)
        self._cls_inflate = zlib.decompressobj(-15)

    def feed(self, bytes_in: bytes) -> Iterable[bytes]:
        """Inflate one block of compressed data, lazily.

        Parameters
        ----------
        bytes_in : bytes
            Raw deflate bytes to feed the decompressor.

        Returns
        -------
        collections.abc.Iterable of bytes
            Non-empty decompressed pieces.
        """
        return filter(None, self._pieces(bytes_in))

    def flush(self) -> bytes:
        """Return what the decompressor still buffers.

        Returns
        -------
        bytes
            The last decompressed bytes, possibly empty.
        """
        return self._cls_inflate.flush()

    def _pieces(self, bytes_in: bytes) -> Generator[bytes, None, None]:
        """Drain one block through the decompressor.

        Parameters
        ----------
        bytes_in : bytes
            Raw deflate bytes.

        Yields
        ------
        bytes
            Decompressed pieces, each at most :data:`_MAX_CHUNK` long.
        """
        bytes_pending = bytes_in
        while bytes_pending:
            yield self._decompress(bytes_pending)
            self._require_nothing_after_end()
            bytes_pending = self._cls_inflate.unconsumed_tail

    def _require_nothing_after_end(self) -> None:
        """Refuse declared bytes left over once the deflate stream has ended.

        The sizes disagree, so the archive cannot be trusted. Past the end, zlib keeps the extra
        bytes in ``unconsumed_tail``, so draining them would never finish.

        Raises
        ------
        RemoteZipError
            If any byte follows the end of the stream.
        """
        bytes_extra = self._cls_inflate.unused_data or self._cls_inflate.unconsumed_tail
        if self._cls_inflate.eof and bytes_extra:
            raise RemoteZipError(f"{self._str_name}: data after the end of the deflate stream")

    def _decompress(self, bytes_pending: bytes) -> bytes:
        """Decompress one bounded piece; corrupt data is an error.

        Parameters
        ----------
        bytes_pending : bytes
            Input not yet consumed.

        Returns
        -------
        bytes
            At most :data:`_MAX_CHUNK` bytes.

        Raises
        ------
        RemoteZipError
            If the deflate stream is corrupt.
        """
        try:
            return self._cls_inflate.decompress(bytes_pending, _MAX_CHUNK)
        except zlib.error as cls_err:
            raise RemoteZipError(f"corrupt deflate stream: {cls_err}") from cls_err


_CODECS: dict[int, type[_StoredCodec] | type[_DeflateCodec]] = {
    zipfile.ZIP_STORED: _StoredCodec,
    zipfile.ZIP_DEFLATED: _DeflateCodec,
}


@type_checker
def _codec_for(cls_member: RemoteZipMember) -> _StoredCodec | _DeflateCodec:
    """Return a fresh codec for the member's compression method.

    Parameters
    ----------
    cls_member : RemoteZipMember
        The member.

    Returns
    -------
    _StoredCodec or _DeflateCodec
        The codec.

    Raises
    ------
    RemoteZipError
        If the method is neither stored nor deflate.
    """
    cls_codec = _CODECS.get(cls_member.int_compress_type)
    if cls_codec is None:
        raise RemoteZipError(f"{cls_member.str_name}: unsupported compression method")
    return cls_codec(cls_member.str_name)


@type_checker
def _iter_ranges(
    str_url: str,
    *,
    cls_member: RemoteZipMember,
    int_first_block: int,
    cls_retry_policy: RetryPolicy | None,
) -> Generator[bytes, None, None]:
    """Request a member's bytes block by block, doubling the block up to :data:`_MAX_BLOCK`.

    A server may answer less than asked (RFC 9110), so each request continues from what it gave.

    Parameters
    ----------
    str_url : str
        Archive URL.
    cls_member : RemoteZipMember
        The member.
    int_first_block : int
        Size of the first block of compressed data.
    cls_retry_policy : RetryPolicy or None
        Retry schedule.

    Yields
    ------
    bytes
        Each answer, starting at the member's local header.
    """
    int_pos = cls_member.int_header_offset
    int_overhead = _LOCAL_HEADER_LEN + len(cls_member.str_name.encode()) + _EXTRA_SLACK
    int_limit = int_pos + int_overhead + cls_member.int_compressed_size
    int_block = int_first_block + int_overhead
    while int_pos < int_limit:
        int_stop = min(int_pos + int_block, int_limit)
        _, bytes_body = _fetch(
            str_url, str_range=f"bytes={int_pos}-{int_stop - 1}", cls_retry_policy=cls_retry_policy
        )
        int_pos += len(bytes_body)
        int_block = min(int_block * 2, _MAX_BLOCK)
        yield bytes_body


@type_checker
def _skip_local_header(
    iter_blocks: Iterator[bytes], *, str_name: str
) -> Generator[bytes, None, None]:
    """Drop the member's local header from the front of the block stream.

    Parameters
    ----------
    iter_blocks : collections.abc.Iterator of bytes
        Blocks starting at the header offset.
    str_name : str
        The member name, for error messages.

    Yields
    ------
    bytes
        The compressed data.
    """
    fn_strip = functools.partial(_strip_local_header, str_name=str_name)
    yield from itertools.islice(
        filter(
            functools.partial(operator.is_not, None),
            map(fn_strip, itertools.accumulate(iter_blocks)),
        ),
        1,
    )
    yield from iter_blocks


@type_checker
def _require_complete(int_left: int, *, str_name: str) -> None:
    """Refuse an archive that ended before the member's compressed data did.

    Parameters
    ----------
    int_left : int
        Compressed bytes still missing.
    str_name : str
        The member name.

    Raises
    ------
    RemoteZipError
        If any byte is missing.
    """
    if int_left > 0:
        raise RemoteZipError(f"{str_name}: archive ended {int_left} bytes early")


@type_checker
def _take_compressed(
    iter_blocks: Iterator[bytes], *, cls_member: RemoteZipMember
) -> Generator[bytes, None, None]:
    """Cut the block stream at the member's compressed size, requesting nothing beyond it.

    Parameters
    ----------
    iter_blocks : collections.abc.Iterator of bytes
        Compressed data.
    cls_member : RemoteZipMember
        The member.

    Yields
    ------
    bytes
        Exactly the member's compressed bytes.
    """
    int_left = cls_member.int_compressed_size
    while int_left > 0 and (bytes_body := next(iter_blocks, None)) is not None:
        bytes_take = bytes_body[:int_left]
        int_left -= len(bytes_take)
        yield bytes_take
    _require_complete(int_left, str_name=cls_member.str_name)


class _SizeCount(metaclass=TypeChecker):
    """Running count of a member's inflated bytes against its declared size."""

    def __init__(self, cls_member: RemoteZipMember) -> None:
        """Start at zero.

        Parameters
        ----------
        cls_member : RemoteZipMember
            The member being inflated.
        """
        self._cls_member = cls_member
        self._int_emitted = 0

    def add(self, bytes_out: bytes) -> bytes:
        """Count one piece before it is yielded.

        Parameters
        ----------
        bytes_out : bytes
            The piece.

        Returns
        -------
        bytes
            The same piece.

        Raises
        ------
        RemoteZipError
            If the member inflates past its declared size.
        """
        self._int_emitted += len(bytes_out)
        if self._int_emitted > self._cls_member.int_uncompressed_size:
            raise RemoteZipError(f"{self._cls_member.str_name}: inflates past its declared size")
        return bytes_out

    def require_size(self, int_rest: int) -> None:
        """Refuse a member whose inflated size differs from the declared one.

        Parameters
        ----------
        int_rest : int
            Bytes the final flush added.

        Raises
        ------
        RemoteZipError
            If the sizes differ.
        """
        int_total = self._int_emitted + int_rest
        if int_total != self._cls_member.int_uncompressed_size:
            raise RemoteZipError(
                f"{self._cls_member.str_name}: inflated {int_total} bytes, expected size"
            )


@type_checker
def iter_member(
    str_url: str,
    *,
    cls_member: RemoteZipMember,
    int_first_block: int = _FIRST_BLOCK,
    cls_retry_policy: RetryPolicy | None = None,
) -> Generator[bytes, None, None]:
    """Stream one member's decompressed bytes, requesting its blocks only as they are consumed.

    A caller that stops iterating (or closes the generator) makes no further request, so reading
    just the head of a 100 MB member costs one small request.

    Parameters
    ----------
    str_url : str
        Archive URL.
    cls_member : RemoteZipMember
        A member from :func:`list_members`.
    int_first_block : int, optional
        Size of the first compressed block; blocks then double up to 8 MB.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for transient failures.

    Yields
    ------
    bytes
        Decompressed chunks of the member.

    Raises
    ------
    RemoteZipError
        If the method is neither stored nor deflate, the local header is wrong, or the stream is
        longer or shorter than the central directory says.
    OSError
        On a transport failure that outlasts the retry schedule.
    """
    cls_codec = _codec_for(cls_member)
    iter_blocks = _iter_ranges(
        str_url,
        cls_member=cls_member,
        int_first_block=int_first_block,
        cls_retry_policy=cls_retry_policy,
    )
    iter_data = _take_compressed(
        _skip_local_header(iter_blocks, str_name=cls_member.str_name), cls_member=cls_member
    )
    cls_count = _SizeCount(cls_member)
    yield from map(cls_count.add, itertools.chain.from_iterable(map(cls_codec.feed, iter_data)))
    bytes_rest = cls_codec.flush()
    yield from filter(None, (bytes_rest,))
    cls_count.require_size(len(bytes_rest))
