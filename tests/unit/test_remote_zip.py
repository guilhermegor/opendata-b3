"""Unit tests for ``_internal.utils.remote_zip`` (range requests mocked, no network).

Reading the big member takes several blocks, each its own range request.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
import contextlib
import dataclasses
from functools import partial
from http.client import IncompleteRead
import io
import re
from urllib import error
import zipfile

from _fakes import answer_range, raising
import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3._internal.utils.remote_zip import RemoteZipError, iter_member, list_members
from opendata_b3._internal.utils.retry import RetryPolicy


BIG = b"".join(f"line {i};{i * 7}\n".encode() for i in range(20000))


def _archive() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("a.txt", b"alpha\n")
        zf.writestr("big.txt", BIG)
    return buf.getvalue()


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve the archive by byte range; returns the list of Range headers requested."""
    list_ranges: list[str] = []
    monkeypatch.setattr(
        remote_zip,
        "_get_range",
        partial(answer_range, bytes_zip=_archive(), list_ranges=list_ranges),
    )
    return list_ranges


@pytest.fixture
def list_found_list_members_reads_only_the_tail(server: list[str]) -> list:
    """Arrange this case: list members reads only the tail.

    Parameters
    ----------
    server : list[str]
        Input of the arrangement.

    Returns
    -------
    list
        list_found, as arranged.
    """
    return list_members("https://example.com/x.zip")


def test_list_members_names_both_members(
    list_found_list_members_reads_only_the_tail: list,
) -> None:
    """List members names both members."""
    list_found = list_found_list_members_reads_only_the_tail

    assert [m.str_name for m in list_found] == ["a.txt", "big.txt"]


def test_list_members_reports_the_uncompressed_size(
    list_found_list_members_reads_only_the_tail: list,
) -> None:
    """List members reports the uncompressed size."""
    list_found = list_found_list_members_reads_only_the_tail

    assert list_found[1].int_uncompressed_size == len(BIG)


@pytest.mark.usefixtures("list_found_list_members_reads_only_the_tail")
def test_list_members_requests_only_the_tail(server: list[str]) -> None:
    """List members requests only the tail."""
    assert server == ["bytes=-65536"]


@pytest.fixture
def bytes_out_iter_member_roundtrips_a_member(server: list[str]) -> bytes:
    """Arrange this case: iter member roundtrips a member.

    Parameters
    ----------
    server : list[str]
        Input of the arrangement.

    Returns
    -------
    bytes
        bytes_out, as arranged.
    """
    cls_big = list_members("https://example.com/x.zip")[1]
    return b"".join(
        iter_member("https://example.com/x.zip", cls_member=cls_big, int_first_block=512)
    )


def test_iter_member_yields_the_original_bytes(
    bytes_out_iter_member_roundtrips_a_member: bytes,
) -> None:
    """Iter member yields the original bytes."""
    bytes_out = bytes_out_iter_member_roundtrips_a_member

    assert bytes_out == BIG


@pytest.mark.usefixtures("bytes_out_iter_member_roundtrips_a_member")
def test_iter_member_needs_several_range_requests(server: list[str]) -> None:
    """Iter member needs several range requests."""
    int_requests_of_the_tail_and_one_block = 2
    assert len(server) > int_requests_of_the_tail_and_one_block


@pytest.fixture
def gen_big_member(server: list[str]) -> Iterator[bytes]:
    """Open a stream over the big member, forgetting the requests made to list it.

    Parameters
    ----------
    server : list[str]
        Requested ranges.

    Returns
    -------
    Iterator[bytes]
        The member's chunks.
    """
    cls_big = list_members("https://example.com/x.zip")[1]
    server.clear()
    return iter_member("https://example.com/x.zip", cls_member=cls_big, int_first_block=512)


def test_iter_member_yields_the_first_line_first(gen_big_member: Iterator[bytes]) -> None:
    """The stream starts at the start of the member."""
    assert next(gen_big_member).startswith(b"line 0;0\n")


def test_iter_member_early_stop_makes_no_further_request(
    server: list[str], *, gen_big_member: Iterator[bytes]
) -> None:
    """A consumer that stops after one chunk cost one request."""
    next(gen_big_member)
    gen_big_member.close()

    assert len(server) == 1


def test_iter_member_small_member_header_split_across_blocks(server: list[str]) -> None:
    """Iter member small member header split across blocks."""
    cls_a = list_members("https://example.com/x.zip")[0]
    assert (
        b"".join(iter_member("https://example.com/x.zip", cls_member=cls_a, int_first_block=1))
        == b"alpha\n"
    )


class _Resp:
    """Stand-in for the opener's response."""

    headers: dict[str, str] = {}

    def __init__(self, int_status: int) -> None:
        """Answer with ``int_status``.

        Parameters
        ----------
        int_status : int
            HTTP status.
        """
        self.status = int_status

    def __enter__(self) -> _Resp:
        """Enter the response context.

        Returns
        -------
        _Resp
            Itself.
        """
        return self

    def __exit__(self, *a: object) -> None:
        """Leave the response context.

        Parameters
        ----------
        *a : object
            Exception details, ignored.
        """

    @staticmethod
    def read() -> bytes:
        """Read an empty body.

        Returns
        -------
        bytes
            Nothing.
        """
        return b""


def test_get_range_refuses_a_server_that_ignores_range(monkeypatch: pytest.MonkeyPatch) -> None:
    """Get range refuses a server that ignores range."""
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", lambda *a, **k: _Resp(200))

    with pytest.raises(RemoteZipError):
        remote_zip._get_range("https://example.com/x.zip", str_range="bytes=0-9", int_timeout_s=5)


def _record_agent(cls_request: object, *, list_seen: list[str], **_kwargs: object) -> _Resp:
    """Keep the request's user agent and answer 206.

    Parameters
    ----------
    cls_request : object
        Request the seam built.
    list_seen : list of str
        Receives the user agent.
    **_kwargs : object
        Timeout of the real opener.

    Returns
    -------
    _Resp
        A partial-content answer.
    """
    list_seen.append(cls_request.get_header("User-agent"))
    return _Resp(206)


@pytest.fixture
def list_seen_get_range_sends_a_package_user(monkeypatch: pytest.MonkeyPatch) -> list:
    """Arrange this case: get range identifies the package, never urllib's default.

    The host answers urllib's default user agent with 403.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    list
        list_seen, as arranged.
    """
    list_seen: list[str] = []
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", partial(_record_agent, list_seen=list_seen))
    remote_zip._get_range("https://example.com/x.zip", str_range="bytes=0-9", int_timeout_s=5)
    return list_seen


def test_get_range_sends_a_package_user_agent_seen_starts_with_opendata_b3(
    list_seen_get_range_sends_a_package_user: list,
) -> None:
    """Get range sends a package user agent seen starts with opendata b3."""
    list_seen = list_seen_get_range_sends_a_package_user
    assert list_seen[0].startswith("opendata-b3/")


def test_the_user_agent_is_not_the_urllib_default(
    list_seen_get_range_sends_a_package_user: list,
) -> None:
    """The user agent is not the urllib default."""
    list_seen = list_seen_get_range_sends_a_package_user

    assert not list_seen[0].startswith("Python-urllib")


_URL = "https://example.com/x.zip"
_NO_WAIT = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.0)


def _clip_answer(
    str_url: str, *, fn_real: Callable[..., tuple], str_range: str, int_timeout_s: int
) -> tuple[int, dict, bytes]:
    """Answer only the first 300 bytes of the range asked.

    Parameters
    ----------
    str_url : str
        Requested URL.
    fn_real : Callable[..., tuple]
        The complete answer.
    str_range : str
        Requested range.
    int_timeout_s : int
        Timeout.

    Returns
    -------
    tuple of (int, dict, bytes)
        The clipped answer with a matching ``content-range``.
    """
    int_status, dict_headers, bytes_body = fn_real(
        str_url, str_range=str_range, int_timeout_s=int_timeout_s
    )
    first, _, size = re.fullmatch(
        r"bytes (\d+)-(\d+)/(\d+)", dict_headers["content-range"]
    ).groups()
    bytes_body = bytes_body[:300]
    dict_headers = {"content-range": f"bytes {first}-{int(first) + len(bytes_body) - 1}/{size}"}
    return int_status, dict_headers, bytes_body


def test_iter_member_continues_after_a_server_answers_less_than_asked(
    server: list[str], *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 206 shorter than the range asked (legal) must not leave a gap in the stream."""
    cls_big = list_members(_URL)[1]
    monkeypatch.setattr(
        remote_zip, "_get_range", partial(_clip_answer, fn_real=remote_zip._get_range)
    )

    assert b"".join(iter_member(_URL, cls_member=cls_big, int_first_block=512)) == BIG


def _answer_short_once(
    _str_url: str, *, list_calls: list[int], **_kwargs: object
) -> tuple[int, dict, bytes]:
    """Cut the body of the first answer short.

    Parameters
    ----------
    _str_url : str
        Requested URL.
    list_calls : list of int
        Receives one item per request.
    **_kwargs : object
        Range and timeout.

    Returns
    -------
    tuple of (int, dict, bytes)
        The answer.
    """
    list_calls.append(1)
    int_cut = 4 if len(list_calls) == 1 else 10
    return 206, {"content-range": "bytes 0-9/100"}, b"0123456789"[:int_cut]


@pytest.fixture
def arranged_short_body_is_retried_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: a body shorter than its Content-Range is a transient fault, not data.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        list_calls, bytes_body, as arranged.
    """
    list_calls: list[int] = []
    monkeypatch.setattr(
        remote_zip, "_get_range", partial(_answer_short_once, list_calls=list_calls)
    )
    _, bytes_body = remote_zip._fetch(_URL, str_range="bytes=0-9", cls_retry_policy=_NO_WAIT)
    return list_calls, bytes_body


def test_a_short_body_is_replaced_by_the_full_one(
    arranged_short_body_is_retried_then_succeeds: tuple,
) -> None:
    """A short body is replaced by the full one."""
    _, bytes_body = arranged_short_body_is_retried_then_succeeds

    assert bytes_body == b"0123456789"


def test_short_body_is_retried_then_succeeds_calls_has_2_items(
    arranged_short_body_is_retried_then_succeeds: tuple,
) -> None:
    """Short body is retried then succeeds calls has 2 items."""
    list_calls, _ = arranged_short_body_is_retried_then_succeeds
    int_the_short_answer_and_its_retry = 2
    assert len(list_calls) == int_the_short_answer_and_its_retry


def test_answer_starting_elsewhere_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A Content-Range that does not start where asked is never accepted."""
    monkeypatch.setattr(
        remote_zip,
        "_get_range",
        lambda u, str_range, int_timeout_s: (206, {"content-range": "bytes 5-9/100"}, b"56789"),
    )
    with pytest.raises(RemoteZipError, match="from byte 5"):
        remote_zip._fetch(_URL, str_range="bytes=0-4", cls_retry_policy=_NO_WAIT)


def test_missing_content_range_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A 206 without a usable Content-Range raises RemoteZipError, not KeyError."""
    monkeypatch.setattr(
        remote_zip, "_get_range", lambda u, str_range, int_timeout_s: (206, {}, b"x")
    )
    with pytest.raises(RemoteZipError, match="Content-Range"):
        list_members(_URL, cls_retry_policy=_NO_WAIT)


@pytest.mark.parametrize("int_delta", [-5, 5])
def test_iter_member_checks_the_declared_uncompressed_size(
    server: list[str], *, int_delta: int
) -> None:
    """A member that inflates past, or short of, its declared size is an error."""
    cls_wrong = dataclasses.replace(
        list_members(_URL)[1], int_uncompressed_size=len(BIG) + int_delta
    )
    with pytest.raises(RemoteZipError):
        b"".join(iter_member(_URL, cls_member=cls_wrong, int_first_block=512))


@pytest.fixture
def list_chunks_iter_member_yields_bounded_chunks(
    server: list[str], *, monkeypatch: pytest.MonkeyPatch
) -> list:
    """Arrange the case below.

    No yielded chunk exceeds the inflate cap, however much one block expands to.

    Parameters
    ----------
    server : list[str]
        Input of the arrangement.
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    list
        list_chunks, as arranged.
    """
    monkeypatch.setattr(remote_zip, "_MAX_CHUNK", 1000)
    cls_big = list_members(_URL)[1]
    return list(iter_member(_URL, cls_member=cls_big, int_first_block=1 << 20))


def test_no_chunk_exceeds_the_inflate_cap(
    list_chunks_iter_member_yields_bounded_chunks: list,
) -> None:
    """No chunk exceeds the inflate cap."""
    list_chunks = list_chunks_iter_member_yields_bounded_chunks

    int_patched_inflate_cap = 1000
    assert max(map(len, list_chunks)) <= int_patched_inflate_cap


def test_bounded_chunks_join_to_the_original_bytes(
    list_chunks_iter_member_yields_bounded_chunks: list,
) -> None:
    """Bounded chunks join to the original bytes."""
    list_chunks = list_chunks_iter_member_yields_bounded_chunks

    assert b"".join(list_chunks) == BIG


def _http_error(int_code: int) -> error.HTTPError:
    """Build an HTTPError with a real body so Python 3.14 has no temp file to clean up."""
    cls_err = error.HTTPError(_URL, int_code, "x", {}, io.BytesIO(b""))  # type: ignore[arg-type]
    cls_err.close()
    return cls_err


@pytest.mark.parametrize("cls_fault", [IncompleteRead(b"x"), _http_error(429)])
def test_get_range_maps_cut_connection_and_throttling_to_retryable(
    monkeypatch: pytest.MonkeyPatch, *, cls_fault: Exception
) -> None:
    """IncompleteRead and HTTP 429 are retryable OSError."""
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", raising(cls_fault))

    with pytest.raises(OSError, match=r"range request broke off|HTTP 429"):
        remote_zip._get_range(_URL, str_range="bytes=0-9", int_timeout_s=5)


def test_get_range_does_not_retry_a_missing_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """A 404 is not retryable."""
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", raising(_http_error(404)))

    with pytest.raises(RemoteZipError):
        remote_zip._get_range(_URL, str_range="bytes=0-9", int_timeout_s=5)


def _zip64_archive(monkeypatch: pytest.MonkeyPatch) -> bytes:
    """Write an archive whose central directory carries ZIP64 extras and a ZIP64 end record.

    ``zipfile`` only emits those past 4 GiB, so the limit is lowered while writing; the bytes
    are the real format, with ZIP64 extra fields in the local and central headers.
    """
    monkeypatch.setattr(zipfile, "ZIP64_LIMIT", 100)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("a.txt", b"alpha\n")
        with zf.open("big.txt", "w", force_zip64=True) as cls_out:
            cls_out.write(BIG)
    monkeypatch.undo()
    return buf.getvalue()


@pytest.fixture
def bytes_zip64(monkeypatch: pytest.MonkeyPatch) -> bytes:
    """Serve a ZIP64 archive by byte range.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to write the archive and to replace the range seam.

    Returns
    -------
    bytes
        The archive.
    """
    bytes_zip = _zip64_archive(monkeypatch)
    monkeypatch.setattr(
        remote_zip, "_get_range", partial(answer_range, bytes_zip=bytes_zip, list_ranges=[])
    )
    return bytes_zip


def test_zip64_archive_has_the_zip64_end_record(bytes_zip64: bytes) -> None:
    """The fixture really is ZIP64: it has a ZIP64 end of central directory record."""
    assert b"PK\x06\x06" in bytes_zip64


@pytest.mark.usefixtures("bytes_zip64")
def test_zip64_archive_lists_its_members() -> None:
    """A ZIP64 archive is listed."""
    assert [m.str_name for m in list_members(_URL)] == ["a.txt", "big.txt"]


@pytest.mark.usefixtures("bytes_zip64")
def test_zip64_archive_reports_the_member_size() -> None:
    """The ZIP64 extra field gives the size."""
    assert list_members(_URL)[1].int_uncompressed_size == len(BIG)


@pytest.mark.usefixtures("bytes_zip64")
@pytest.mark.parametrize(("int_member", "bytes_expected"), [(1, BIG), (0, b"alpha\n")])
def test_zip64_archive_lists_and_streams(int_member: int, *, bytes_expected: bytes) -> None:
    """A member streams intact."""
    cls_member = list_members(_URL)[int_member]

    assert (
        b"".join(iter_member(_URL, cls_member=cls_member, int_first_block=512)) == bytes_expected
    )


@pytest.fixture
def cls_refused_range(monkeypatch: pytest.MonkeyPatch) -> error.HTTPError:
    """Make the opener refuse with an HTTP 404 that holds an open body.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the opener.

    Returns
    -------
    error.HTTPError
        The error the opener raises.
    """
    cls_error = error.HTTPError(_URL, 404, "x", {}, io.BytesIO(b""))  # type: ignore[arg-type]
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", raising(cls_error))
    return cls_error


@pytest.mark.usefixtures("cls_refused_range")
def test_get_range_refuses_a_refused_request() -> None:
    """A refused range request raises."""
    with pytest.raises(RemoteZipError):
        remote_zip._get_range(_URL, str_range="bytes=0-1", int_timeout_s=5)


def test_get_range_closes_the_http_error_it_wraps(cls_refused_range: error.HTTPError) -> None:
    """A refused range request leaves no response open."""
    with contextlib.suppress(RemoteZipError):
        remote_zip._get_range(_URL, str_range="bytes=0-1", int_timeout_s=5)

    assert cls_refused_range.fp.closed


@pytest.mark.usefixtures("server")
def test_iter_member_refuses_a_compressed_size_larger_than_the_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bytes declared after the end of the deflate stream are an error, never an endless loop."""
    cls_a = list_members("https://example.com/x.zip")[0]
    cls_long = dataclasses.replace(cls_a, int_compressed_size=cls_a.int_compressed_size + 10)
    monkeypatch.setattr(remote_zip, "_MAX_CHUNK", 2)
    with pytest.raises(RemoteZipError, match="a.txt: data after the end"):
        b"".join(iter_member("https://example.com/x.zip", cls_member=cls_long))
