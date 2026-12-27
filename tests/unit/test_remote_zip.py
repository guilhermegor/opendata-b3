"""Unit tests for ``_internal.utils.remote_zip`` (range requests mocked, no network)."""

from __future__ import annotations

from collections.abc import Callable
import dataclasses
from http.client import IncompleteRead
import io
import re
from urllib import error
import zipfile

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
    bytes_zip = _archive()
    list_ranges: list[str] = []

    def fake(
        str_url: str, *, str_range: str, int_timeout_s: int
    ) -> tuple[int, dict[str, str], bytes]:
        list_ranges.append(str_range)
        n = len(bytes_zip)
        m = re.fullmatch(r"bytes=(-?)(\d+)(?:-(\d+))?", str_range)
        if m.group(1):
            start, end = max(n - int(m.group(2)), 0), n - 1
        else:
            start, end = int(m.group(2)), min(int(m.group(3)), n - 1)
        return 206, {"content-range": f"bytes {start}-{end}/{n}"}, bytes_zip[start : end + 1]

    monkeypatch.setattr(remote_zip, "_get_range", fake)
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


def test_list_members_reads_only_the_tail_checking_m_str_name_for_m(
    list_found_list_members_reads_only_the_tail: list,
) -> None:
    """List members reads only the tail checking m str name for m."""
    list_found = list_found_list_members_reads_only_the_tail

    assert [m.str_name for m in list_found] == ["a.txt", "big.txt"]


def test_list_members_reads_only_the_tail_checking_found_1_int_uncompressed_size(
    list_found_list_members_reads_only_the_tail: list,
) -> None:
    """List members reads only the tail checking found 1 int uncompressed size."""
    list_found = list_found_list_members_reads_only_the_tail

    assert list_found[1].int_uncompressed_size == len(BIG)


@pytest.mark.usefixtures("list_found_list_members_reads_only_the_tail")
def test_list_members_reads_only_the_tail_checking_server(server: list[str]) -> None:
    """List members reads only the tail checking server."""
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


def test_iter_member_roundtrips_a_member_checking_bytes_out(
    bytes_out_iter_member_roundtrips_a_member: bytes,
) -> None:
    """Iter member roundtrips a member checking bytes out."""
    bytes_out = bytes_out_iter_member_roundtrips_a_member

    assert bytes_out == BIG


@pytest.mark.usefixtures("bytes_out_iter_member_roundtrips_a_member")
def test_iter_member_roundtrips_a_member_counting_server(server: list[str]) -> None:
    """Iter member roundtrips a member counting server."""
    assert len(server) > 2  # several blocks, each its own range request


def test_iter_member_early_stop_makes_no_further_request(server: list[str]) -> None:
    """Iter member early stop makes no further request."""
    cls_big = list_members("https://example.com/x.zip")[1]
    server.clear()
    gen = iter_member("https://example.com/x.zip", cls_member=cls_big, int_first_block=512)
    assert next(gen).startswith(b"line 0;0\n")
    gen.close()
    assert len(server) == 1


def test_iter_member_small_member_header_split_across_blocks(server: list[str]) -> None:
    """Iter member small member header split across blocks."""
    cls_a = list_members("https://example.com/x.zip")[0]
    assert (
        b"".join(iter_member("https://example.com/x.zip", cls_member=cls_a, int_first_block=1))
        == b"alpha\n"
    )


def test_get_range_refuses_a_server_that_ignores_range(monkeypatch: pytest.MonkeyPatch) -> None:
    """Get range refuses a server that ignores range."""

    class _Resp:
        status = 200
        headers: dict[str, str] = {}

        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *a: object) -> None:
            return None

    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", lambda *a, **k: _Resp())
    with pytest.raises(RemoteZipError):
        remote_zip._get_range("https://example.com/x.zip", str_range="bytes=0-9", int_timeout_s=5)


@pytest.fixture
def list_seen_get_range_sends_a_package_user(monkeypatch: pytest.MonkeyPatch) -> list:
    """Arrange the case below.

    Get range identifies the package, never urllib's default (the host answers it 403).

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

    class _Resp:
        status = 206
        headers: dict[str, str] = {}

        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *a: object) -> None:
            return None

        @staticmethod
        def read() -> bytes:
            return b""

    def fake_open(cls_request: object, **_k: object) -> _Resp:
        list_seen.append(cls_request.get_header("User-agent"))
        return _Resp()

    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", fake_open)
    remote_zip._get_range("https://example.com/x.zip", str_range="bytes=0-9", int_timeout_s=5)
    return list_seen


def test_get_range_sends_a_package_user_agent_with_list_seen_0_startswith_opendata(
    list_seen_get_range_sends_a_package_user: list,
) -> None:
    """Get range sends a package user agent with list seen 0 startswith opendata."""
    list_seen = list_seen_get_range_sends_a_package_user

    assert list_seen[0].startswith("opendata-b3/")


def test_get_range_sends_a_package_user_agent_with_not_list_seen_0_startswith(
    list_seen_get_range_sends_a_package_user: list,
) -> None:
    """Get range sends a package user agent with not list seen 0 startswith."""
    list_seen = list_seen_get_range_sends_a_package_user

    assert not list_seen[0].startswith("Python-urllib")


_URL = "https://example.com/x.zip"
_NO_WAIT = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.0)


def test_iter_member_continues_after_a_server_answers_less_than_asked(
    server: list[str], *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 206 shorter than the range asked (legal) must not leave a gap in the stream."""
    cls_big = list_members(_URL)[1]
    fn_real = remote_zip._get_range

    def clipped(str_url: str, *, str_range: str, int_timeout_s: int) -> tuple[int, dict, bytes]:
        int_status, dict_headers, bytes_body = fn_real(
            str_url, str_range=str_range, int_timeout_s=int_timeout_s
        )
        first, last, size = re.fullmatch(
            r"bytes (\d+)-(\d+)/(\d+)", dict_headers["content-range"]
        ).groups()
        bytes_body = bytes_body[:300]
        dict_headers = {
            "content-range": f"bytes {first}-{int(first) + len(bytes_body) - 1}/{size}"
        }
        return int_status, dict_headers, bytes_body

    monkeypatch.setattr(remote_zip, "_get_range", clipped)
    assert b"".join(iter_member(_URL, cls_member=cls_big, int_first_block=512)) == BIG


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

    def flaky(str_url: str, *, str_range: str, int_timeout_s: int) -> tuple[int, dict, bytes]:
        list_calls.append(1)
        bytes_body = b"0123456789"
        return (
            206,
            {"content-range": "bytes 0-9/100"},
            bytes_body[: 4 if len(list_calls) == 1 else 10],
        )

    monkeypatch.setattr(remote_zip, "_get_range", flaky)
    _, bytes_body = remote_zip._fetch(_URL, str_range="bytes=0-9", cls_retry_policy=_NO_WAIT)
    return list_calls, bytes_body


def test_short_body_is_retried_then_succeeds_checking_bytes_body(
    arranged_short_body_is_retried_then_succeeds: tuple,
) -> None:
    """Short body is retried then succeeds checking bytes body."""
    _, bytes_body = arranged_short_body_is_retried_then_succeeds

    assert bytes_body == b"0123456789"


def test_short_body_is_retried_then_succeeds_with_2_rows(
    arranged_short_body_is_retried_then_succeeds: tuple,
) -> None:
    """Short body is retried then succeeds with 2 rows."""
    list_calls, _ = arranged_short_body_is_retried_then_succeeds

    assert len(list_calls) == 2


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


def test_iter_member_yields_bounded_chunks_checking_max_map_len_list_chunks(
    list_chunks_iter_member_yields_bounded_chunks: list,
) -> None:
    """Iter member yields bounded chunks checking max map len list chunks."""
    list_chunks = list_chunks_iter_member_yields_bounded_chunks

    assert max(map(len, list_chunks)) <= 1000


def test_iter_member_yields_bounded_chunks_checking_b_join_list_chunks(
    list_chunks_iter_member_yields_bounded_chunks: list,
) -> None:
    """Iter member yields bounded chunks checking b join list chunks."""
    list_chunks = list_chunks_iter_member_yields_bounded_chunks

    assert b"".join(list_chunks) == BIG


def _http_error(int_code: int) -> error.HTTPError:
    """Build an HTTPError with a real body so Python 3.14 has no temp file to clean up."""
    cls_err = error.HTTPError(_URL, int_code, "x", {}, io.BytesIO(b""))  # type: ignore[arg-type]
    cls_err.close()
    return cls_err


def test_get_range_maps_cut_connection_and_throttling_to_retryable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """IncompleteRead and HTTP 429 are retryable OSError; 404 is not."""
    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)

    def opener(exc: Exception) -> Callable[..., None]:
        def _open(*a: object, **k: object) -> None:
            raise exc

        return _open

    for exc in (IncompleteRead(b"x"), _http_error(429)):
        monkeypatch.setattr(remote_zip._OPENER, "open", opener(exc))
        with pytest.raises(OSError, match=r"range request broke off|HTTP 429"):
            remote_zip._get_range(_URL, str_range="bytes=0-9", int_timeout_s=5)
    monkeypatch.setattr(remote_zip._OPENER, "open", opener(_http_error(404)))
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


def test_zip64_archive_lists_and_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ZIP64 archive (ZIP64 extras and end record) is listed and a member streams intact."""
    bytes_zip = _zip64_archive(monkeypatch)
    assert b"PK\x06\x06" in bytes_zip  # ZIP64 end of central directory record

    def fake(str_url: str, *, str_range: str, int_timeout_s: int) -> tuple[int, dict, bytes]:
        n = len(bytes_zip)
        m = re.fullmatch(r"bytes=(-?)(\d+)(?:-(\d+))?", str_range)
        if m.group(1):
            start, end = max(n - int(m.group(2)), 0), n - 1
        else:
            start, end = int(m.group(2)), min(int(m.group(3)), n - 1)
        return 206, {"content-range": f"bytes {start}-{end}/{n}"}, bytes_zip[start : end + 1]

    monkeypatch.setattr(remote_zip, "_get_range", fake)
    list_found = list_members(_URL)
    assert [m.str_name for m in list_found] == ["a.txt", "big.txt"]
    assert list_found[1].int_uncompressed_size == len(BIG)
    assert b"".join(iter_member(_URL, cls_member=list_found[1], int_first_block=512)) == BIG
    assert b"".join(iter_member(_URL, cls_member=list_found[0], int_first_block=512)) == b"alpha\n"


def test_get_range_closes_the_http_error_it_wraps(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused range request leaves no response open."""
    cls_error = error.HTTPError(_URL, 404, "x", {}, io.BytesIO(b""))  # type: ignore[arg-type]

    def _open(*args: object, **kwargs: object) -> None:
        raise cls_error

    monkeypatch.setattr(remote_zip, "_assert_public_host", lambda _u: None)
    monkeypatch.setattr(remote_zip._OPENER, "open", _open)
    with pytest.raises(RemoteZipError):
        remote_zip._get_range(_URL, str_range="bytes=0-1", int_timeout_s=5)

    assert cls_error.fp.closed
