"""Unit tests for the HTTP download seam's request shape.

The seam issues a ``GET`` by default, and a ``POST`` when the caller hands it a body — some
published datasets are served by endpoints that answer **405** to a GET (B3's Boletim Diário
tables). These tests inspect the :class:`urllib.request.Request` the seam builds, patching the
opener, so the request shape is pinned without touching the network.
"""

from __future__ import annotations

import contextlib
from datetime import date
from functools import partial
from http.client import HTTPMessage, HTTPResponse
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.request import Request

from _downloads import raising
import pytest

from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.retry import RetryPolicy
from opendata_b3.search_trading_session.index_report import IndexReportReader
from opendata_b3.search_trading_session.instruments_file_csh import InstrumentsFileCshReader
from opendata_b3.search_trading_session.instruments_layout_meta import InstrumentsLayoutMetaReader
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader


class _FakeResponse:
    """Minimal stand-in for the object ``urlopen`` yields."""

    status = 200

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    @staticmethod
    def read() -> bytes:
        return b'{"ok": true}'


def _record_request(
    cls_request: Request, *, list_seen: list[Request], **_kwargs: object
) -> _FakeResponse:
    """Keep the request instead of sending it.

    Parameters
    ----------
    cls_request : Request
        Request the seam built.
    list_seen : list of Request
        Receives the request.
    **_kwargs : object
        Timeout of the real opener.

    Returns
    -------
    _FakeResponse
        A successful answer.
    """
    list_seen.append(cls_request)
    return _FakeResponse()


@pytest.fixture
def capture_request(monkeypatch: pytest.MonkeyPatch) -> list[Request]:
    """Capture the request the seam builds instead of sending it.

    The host check resolves DNS, which a unit test must not do; the request shape is the subject.
    """
    list_seen: list[Request] = []
    monkeypatch.setattr(http_downloader, "_assert_public_host", lambda str_url: None)  # noqa: ARG005
    monkeypatch.setattr(
        http_downloader._OPENER, "open", partial(_record_request, list_seen=list_seen)
    )
    return list_seen


@pytest.fixture
def cls_request_download_file_issues_a_get_when(
    capture_request: list[Request], *, tmp_path: Path
) -> object:
    """Arrange the case below.

    The default stays a plain GET with no body — the shape every existing caller relies on.

    Parameters
    ----------
    capture_request : list[Request]
        Input of the arrangement.
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_request, as arranged.
    """
    http_downloader.download_file("https://example.com/data", path_dest=tmp_path / "out.json")
    return capture_request[0]


def test_download_file_issues_a_get_when_no_payload_is_checking_request_get_method(
    cls_request_download_file_issues_a_get_when: object,
) -> None:
    """Download file issues a get when no payload is checking request get method."""
    cls_request = cls_request_download_file_issues_a_get_when

    assert cls_request.get_method() == "GET"


def test_download_file_issues_a_get_when_no_payload_is_given_checking_request_data(
    cls_request_download_file_issues_a_get_when: object,
) -> None:
    """Download file issues a get when no payload is given checking request data."""
    cls_request = cls_request_download_file_issues_a_get_when

    assert cls_request.data is None


@pytest.fixture
def cls_request_download_file_issues_a_post_carrying(
    capture_request: list[Request], *, tmp_path: Path
) -> object:
    """Arrange the case below.

    A payload turns the request into a POST that carries the body and its declared type.

    B3's bulletin service answers 405 to a GET: the query travels in the URL path and the body is
    an empty JSON object. Without this the whole Boletim Diário section downloads nothing.

    Parameters
    ----------
    capture_request : list[Request]
        Input of the arrangement.
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    object
        cls_request, as arranged.
    """
    http_downloader.download_file(
        "https://example.com/bdi/table/X/2026-08-07/2026-08-07/1/100",
        path_dest=tmp_path / "out.json",
        bytes_payload=b"{}",
        str_content_type="application/json",
    )
    return capture_request[0]


def test_download_file_issues_a_post_carrying_the_checking_request_get_method(
    cls_request_download_file_issues_a_post_carrying: object,
) -> None:
    """Download file issues a post carrying the checking request get method."""
    cls_request = cls_request_download_file_issues_a_post_carrying

    assert cls_request.get_method() == "POST"


def test_download_file_issues_a_post_carrying_the_payload_and_checking_request_data(
    cls_request_download_file_issues_a_post_carrying: object,
) -> None:
    """Download file issues a post carrying the payload and checking request data."""
    cls_request = cls_request_download_file_issues_a_post_carrying

    assert cls_request.data == b"{}"


def test_download_file_issues_a_post_checking_request_get_header_content_type(
    cls_request_download_file_issues_a_post_carrying: object,
) -> None:
    """Download file issues a post checking request get header content type."""
    cls_request = cls_request_download_file_issues_a_post_carrying

    assert cls_request.get_header("Content-type") == "application/json"


def test_download_file_sends_no_content_type_when_the_caller_declares_none(
    capture_request: list[Request], *, tmp_path: Path
) -> None:
    """The seam never infers what the bytes mean — an undeclared type is simply not sent.

    Guessing one encoding here would make it the silent default for every future endpoint,
    which is the caller's decision, not the seam's.
    """
    http_downloader.download_file(
        "https://example.com/x", path_dest=tmp_path / "out.bin", bytes_payload=b"raw"
    )

    assert capture_request[0].get_header("Content-type") is None


def test_download_file_sends_the_user_agent_the_caller_declares(
    capture_request: list[Request], *, tmp_path: Path
) -> None:
    """A declared User-Agent is sent; some B3 hosts refuse urllib's default."""
    http_downloader.download_file(
        "https://example.com/x", path_dest=tmp_path / "out", str_user_agent="opendata-b3/1.0"
    )

    assert capture_request[0].get_header("User-agent") == "opendata-b3/1.0"


def test_redirect_of_a_real_response_raises_an_http_error() -> None:
    """The handler gets an ``HTTPResponse``; the refusal stays an ``OSError``."""
    with pytest.raises(HTTPError, match="redirect blocked") as cls_info:
        http_downloader._NoRedirectHandler().redirect_request(
            Request("https://example.com/x"),
            Mock(spec=HTTPResponse),
            302,
            "Found",
            HTTPMessage(),
            "https://example.com/y",
        )
    cls_info.value.close()


def _download_once(path_dest: Path) -> None:
    """Download with a single attempt.

    Parameters
    ----------
    path_dest : Path
        Destination file.
    """
    http_downloader.download_file(
        "https://example.com/x",
        path_dest=path_dest,
        cls_retry_policy=RetryPolicy(int_max_attempts=1, tuple_exceptions=(OSError,)),
    )


@pytest.fixture
def cls_refusal(monkeypatch: pytest.MonkeyPatch) -> HTTPError:
    """Make the opener refuse with an HTTP 404 that holds an open body.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the opener.

    Returns
    -------
    HTTPError
        The error the opener raises.
    """
    cls_error = HTTPError("https://example.com/x", 404, "x", HTTPMessage(), BytesIO())
    monkeypatch.setattr(http_downloader, "_assert_public_host", lambda str_url: None)  # noqa: ARG005
    monkeypatch.setattr(http_downloader._OPENER, "open", raising(cls_error))
    return cls_error


@pytest.mark.usefixtures("cls_refusal")
def test_download_file_wraps_a_refused_answer(tmp_path: Path) -> None:
    """A refused answer raises the download error."""
    with pytest.raises(OSError, match="Failed to download"):
        _download_once(tmp_path / "out")


def test_download_file_closes_the_http_error_it_wraps(
    cls_refusal: HTTPError, *, tmp_path: Path
) -> None:
    """A refused answer leaves no response open."""
    with contextlib.suppress(OSError):
        _download_once(tmp_path / "out")

    assert cls_refusal.fp.closed


def test_download_file_sends_no_user_agent_by_default(
    capture_request: list[Request], *, tmp_path: Path
) -> None:
    """Other readers send the request they sent before."""
    http_downloader.download_file("https://example.com/x", path_dest=tmp_path / "out")

    assert capture_request[0].get_header("User-agent") is None


@pytest.mark.usefixtures("capture_request")
def test_download_file_writes_the_response_body(tmp_path: Path) -> None:
    """The response body reaches disk untouched, POST or GET."""
    path_out = http_downloader.download_file(
        "https://example.com/x", path_dest=tmp_path / "out.json", bytes_payload=b"{}"
    )

    assert path_out.read_bytes() == b'{"ok": true}'


def _fail_and_count(_cls_request: Request, *, list_calls: list[int], **_kwargs: object) -> None:
    """Count one attempt and fail it with a transient error.

    Parameters
    ----------
    _cls_request : Request
        Request the seam built.
    list_calls : list of int
        Receives one item per attempt.
    **_kwargs : object
        Timeout of the real opener.

    Raises
    ------
    URLError
        Always.
    """
    list_calls.append(1)
    raise URLError("boom")


@pytest.fixture
def count_failing_attempts(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Make every attempt fail with a transient error and record how many were made."""
    list_calls: list[int] = []
    monkeypatch.setattr(http_downloader, "_assert_public_host", lambda str_url: None)  # noqa: ARG005
    monkeypatch.setattr(
        http_downloader._OPENER, "open", partial(_fail_and_count, list_calls=list_calls)
    )
    monkeypatch.setattr("time.sleep", lambda float_s: None)  # noqa: ARG005
    return list_calls


def test_download_file_raises_after_the_default_schedule(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """Without a policy the last transient error still reaches the caller."""
    with pytest.raises(OSError, match="boom"):
        http_downloader.download_file("https://example.com/data", path_dest=tmp_path / "out")


def test_download_file_keeps_the_default_schedule_without_a_policy(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """Without a policy the download makes the historical 3 attempts, not 3 x 3."""
    with contextlib.suppress(OSError):
        http_downloader.download_file("https://example.com/data", path_dest=tmp_path / "out")

    assert len(count_failing_attempts) == 3


def test_download_file_raises_after_a_caller_policy(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """A caller policy still surfaces the last error."""
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with pytest.raises(OSError, match="boom"):
        http_downloader.download_file(
            "https://example.com/data", path_dest=tmp_path / "out", cls_retry_policy=cls_policy
        )


def test_download_file_honours_a_caller_policy(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """A caller policy replaces the default schedule: it alone sets the attempt count."""
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with contextlib.suppress(OSError):
        http_downloader.download_file(
            "https://example.com/data", path_dest=tmp_path / "out", cls_retry_policy=cls_policy
        )

    assert len(count_failing_attempts) == 5


def test_downloader_for_no_policy_is_the_plain_function() -> None:
    """``downloader_for(None)`` is the plain function."""
    assert http_downloader.downloader_for(None) is http_downloader.download_file


def test_downloader_for_a_policy_surfaces_the_error(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """A bound downloader still surfaces the last error."""
    cls_policy = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.0)

    with pytest.raises(OSError, match="boom"):
        http_downloader.downloader_for(cls_policy)(
            "https://example.com/data", path_dest=tmp_path / "out"
        )


def test_downloader_for_a_policy_carries_it(
    count_failing_attempts: list[int], *, tmp_path: Path
) -> None:
    """With a policy the bound downloader carries it."""
    cls_policy = RetryPolicy(int_max_attempts=2, float_base_wait_s=0.0)

    with contextlib.suppress(OSError):
        http_downloader.downloader_for(cls_policy)(
            "https://example.com/data", path_dest=tmp_path / "out"
        )

    assert len(count_failing_attempts) == 2


@pytest.mark.parametrize(
    "fn_double", [Mock(), lambda str_url, path_dest: path_dest], ids=["mock", "bare-function"]
)
def test_downloader_for_accepts_a_replaced_download_seam(
    fn_double: object, *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The ``DownloadFn`` return hint is checked at run time and must not refuse a test double."""
    monkeypatch.setattr(http_downloader, "download_file", fn_double)
    assert http_downloader.downloader_for(None) is fn_double


def _readers(cls_policy: RetryPolicy) -> list[object]:
    """One concrete reader per download site, each built with the same policy."""
    cls_date = date(2026, 12, 4)
    return [
        PrimitiveRiskFactorsReader(cls_date, cls_retry_policy=cls_policy),
        InstrumentsFileCshReader(cls_date, cls_retry_policy=cls_policy),
        IndexReportReader(cls_date, cls_retry_policy=cls_policy),
        InstrumentsLayoutMetaReader(cls_retry_policy=cls_policy),
    ]


@pytest.mark.parametrize("int_index", range(4))
def test_every_reader_download_site_surfaces_the_error(
    count_failing_attempts: list[int], *, int_index: int
) -> None:
    """Each reader lets the last download error reach the caller."""
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with pytest.raises(OSError, match="boom"):
        _readers(cls_policy)[int_index].read()  # type: ignore[attr-defined]


@pytest.mark.parametrize("int_index", range(4))
def test_every_reader_download_site_honours_the_policy(
    count_failing_attempts: list[int], *, int_index: int
) -> None:
    """Each reader hands its policy to the download: 5 attempts, not the default 3."""
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with contextlib.suppress(OSError):
        _readers(cls_policy)[int_index].read()  # type: ignore[attr-defined]

    assert len(count_failing_attempts) == 5
