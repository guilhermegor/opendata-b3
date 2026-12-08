"""Unit tests for ``_internal.utils.remote_zip`` (range requests mocked, no network)."""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3._internal.utils.remote_zip import RemoteZipError, iter_member, list_members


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
        str_url: str, str_range: str, int_timeout_s: int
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


def test_list_members_reads_only_the_tail(server: list[str]) -> None:
    """List members reads only the tail."""
    list_found = list_members("https://example.com/x.zip")
    assert [m.str_name for m in list_found] == ["a.txt", "big.txt"]
    assert list_found[1].int_uncompressed_size == len(BIG)
    assert server == ["bytes=-65536"]


def test_iter_member_roundtrips_a_member(server: list[str]) -> None:
    """Iter member roundtrips a member."""
    cls_big = list_members("https://example.com/x.zip")[1]
    bytes_out = b"".join(iter_member("https://example.com/x.zip", cls_big, int_first_block=512))
    assert bytes_out == BIG
    assert len(server) > 2  # several blocks, each its own range request


def test_iter_member_early_stop_makes_no_further_request(server: list[str]) -> None:
    """Iter member early stop makes no further request."""
    cls_big = list_members("https://example.com/x.zip")[1]
    server.clear()
    gen = iter_member("https://example.com/x.zip", cls_big, int_first_block=512)
    assert next(gen).startswith(b"line 0;0\n")
    gen.close()
    assert len(server) == 1


def test_iter_member_small_member_header_split_across_blocks(server: list[str]) -> None:
    """Iter member small member header split across blocks."""
    cls_a = list_members("https://example.com/x.zip")[0]
    assert (
        b"".join(iter_member("https://example.com/x.zip", cls_a, int_first_block=1)) == b"alpha\n"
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
        remote_zip._get_range("https://example.com/x.zip", "bytes=0-9", 5)
