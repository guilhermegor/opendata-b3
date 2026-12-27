"""HTTP file-download seam (stdlib, SSRF-hardened).

One reusable place for "download a file from a URL". The transport uses the standard
library (``urllib.request``) so the skeleton stays dependency-free for peripheral I/O —
the same choice as ``webhook`` adapters. This is the **only** place network downloads
should happen (the "library coupling" seam rule in AGENTS.md): callers depend on
``download_file``, not on a vendor API, so a transport change is confined here and tests
mock at this boundary.

**SSRF hardening.** When a URL can originate from untrusted input, a tampered value could
point the server at an internal host. Before fetching, the host is resolved and rejected
if it maps to a private / loopback / link-local / reserved address, and HTTP redirects are
NOT followed (a redirect could hop to an internal target that bypasses the up-front check).
"""

from __future__ import annotations

from functools import partial
from http.client import HTTPMessage, HTTPResponse
import ipaddress
from pathlib import Path
import re
import socket
from typing import IO, TYPE_CHECKING, Protocol, runtime_checkable
from urllib import error, request
from urllib.parse import parse_qs, urlsplit

from opendata_b3._internal.utils.provenance import resolve_package_version
from opendata_b3._internal.utils.retry import RetryPolicy, call_with_backoff


# Runtime type-checking engine — layout-agnostic (utils.typing in MVC, chassis.typing in
# DDD; always injected, just at different paths). mypy reads the single TYPE_CHECKING
# import (no redefinition); at runtime the try/except picks whichever layout shipped.
if TYPE_CHECKING:
    from opendata_b3._internal.utils.typing import (
        ProtocolTypeCheckerMeta,
        TypeChecker,
        type_checker,
    )
else:
    try:
        from opendata_b3._internal.utils.typing import (
            ProtocolTypeCheckerMeta,
            TypeChecker,
            type_checker,
        )
    except ModuleNotFoundError:  # DDD ships the engine as chassis.typing
        from opendata_b3._internal.utils.typing import (
            ProtocolTypeCheckerMeta,
            TypeChecker,
            type_checker,
        )


# Some B3 hosts answer 403 to urllib's default ``Python-urllib/x.y``; an honest package
# identification is accepted.
_USER_AGENT: str = f"opendata-b3/{resolve_package_version('opendata-b3')}"
_TIMEOUT_SECONDS: int = 30
_HTTP_OK_MIN: int = 200
_HTTP_OK_MAX: int = 299
_ALLOWED_SCHEMES: frozenset[str] = frozenset({"http", "https"})
# Download retry/backoff: a transient network failure (timeout, dropped connection, 5xx)
# is retried with an exponentially growing wait; a deterministic ValueError (bad URL /
# SSRF-blocked host) is NOT retried, so a permanent error still fails fast.
_DOWNLOAD_MAX_ATTEMPTS: int = 3
_DOWNLOAD_BASE_WAIT_S: float = 2.0


@runtime_checkable
class DownloadFn(Protocol, metaclass=ProtocolTypeCheckerMeta):
    """The call shape of :func:`download_file`, for readers that receive the download seam."""

    def __call__(
        self,
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = ...,
        bytes_payload: bytes | None = ...,
        str_content_type: str | None = ...,
        cls_retry_policy: RetryPolicy | None = ...,
        str_user_agent: str | None = ...,
    ) -> Path:
        """Fetch ``str_url`` into ``path_dest``.

        Parameters
        ----------
        str_url : str
            The URL.
        path_dest : pathlib.Path
            Where to write the content.
        int_timeout_s : int
            Socket timeout in seconds.
        bytes_payload : bytes or None
            Request body.
        str_content_type : str or None
            Content type of the body.
        cls_retry_policy : RetryPolicy or None
            Retry schedule.
        str_user_agent : str or None
            User-Agent header.

        Returns
        -------
        pathlib.Path
            The written path.
        """
        ...


_DEFAULT_RETRY_POLICY = RetryPolicy(
    int_max_attempts=_DOWNLOAD_MAX_ATTEMPTS,
    float_base_wait_s=_DOWNLOAD_BASE_WAIT_S,
    tuple_exceptions=(OSError,),
)


class _NoRedirectHandler(request.HTTPRedirectHandler, metaclass=TypeChecker):
    """Redirect handler that refuses to follow any redirect (SSRF guard).

    ``urllib`` follows 3xx automatically through the default opener and fetches the
    redirect target **without** re-validating its host — a classic SSRF bypass. Raising
    here turns any redirect into an error the caller treats as a failed (broken) download.
    """

    def redirect_request(  # noqa: PLR0917, PLR6301 -- urllib's signature
        self,
        req: request.Request,
        fp: IO[bytes] | HTTPResponse,
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> None:
        """Reject the redirect instead of following it.

        Parameters
        ----------
        req : urllib.request.Request
            The original request.
        fp : IO[bytes] or http.client.HTTPResponse
            The response file object; beartype does not accept the latter as ``IO``.
        code : int
            The 3xx status code.
        msg : str
            The status message.
        headers : HTTPMessage
            The response headers.
        newurl : str
            The redirect target.

        Raises
        ------
        urllib.error.HTTPError
            Always — redirects are not followed.
        """
        del msg
        raise error.HTTPError(req.full_url, code, f"redirect blocked to {newurl!r}", headers, fp)


# A dedicated opener whose redirect handler refuses 3xx, so a download never silently
# hops to a different (possibly internal) host than the one validated below.
_OPENER: request.OpenerDirector = request.build_opener(_NoRedirectHandler)


@type_checker
def url_filename(str_url: str) -> str:
    """Return a filesystem-safe download filename derived from a URL.

    Lives beside the downloader rather than in any one reader: every ingestion section needs
    the same derivation, and a copy per section is a DRY violation waiting to diverge.

    Parameters
    ----------
    str_url : str
        The source URL.

    Returns
    -------
    str
        ``download_<filelist>`` when the query carries ``filelist`` (B3's
        ``pesquisapregao/download?filelist=IN250102.zip``), else the last path segment
        (e.g. ``IN250102.zip``), or ``"download"`` when there is none.
    """
    cls_url = urlsplit(str_url)
    list_filelist = parse_qs(cls_url.query).get("filelist")
    if list_filelist:
        # The prefix is required: B3's archive holds a member with the filelist name, which
        # would be extracted over the download. The value is untrusted: no separator or "..".
        str_safe = re.sub(r"[^A-Za-z0-9._-]|\.{2,}", "_", list_filelist[0])
        return f"download_{str_safe}"
    str_name = Path(cls_url.path).name
    return str_name if str_name else "download"


@type_checker
def download_file(
    str_url: str,
    *,
    path_dest: Path,
    int_timeout_s: int = _TIMEOUT_SECONDS,
    bytes_payload: bytes | None = None,
    str_content_type: str | None = None,
    cls_retry_policy: RetryPolicy | None = None,
    str_user_agent: str | None = None,
) -> Path:
    """Download ``str_url`` to ``path_dest`` and return the written path.

    Validates the URL (scheme + non-internal host), fetches it **without following
    redirects**, and writes the body to disk (the destination directory is created when
    absent). Any failure — bad URL, internal host, non-2xx status, redirect, network
    error, timeout — raises, so the caller can treat a failed download as a broken input.

    Parameters
    ----------
    str_url : str
        The (http/https) URL to download.
    path_dest : pathlib.Path
        Destination file path; its parent is created if missing.
    int_timeout_s : int, optional
        Socket timeout in seconds, by default :data:`_TIMEOUT_SECONDS`.
    bytes_payload : bytes, optional
        A request body. ``None`` (default) issues a ``GET``; anything else issues a ``POST``
        carrying these bytes. Some published datasets are served by an endpoint that answers
        **405 to a GET** and only responds to a POST — B3's Boletim Diário tables want a
        ``POST`` with ``{}``, an empty JSON object, since the query itself travels in the path.
    str_content_type : str, optional
        ``Content-Type`` for the payload (e.g. ``"application/json"``). The seam does not infer
        it: what the bytes *mean* is the caller's knowledge, and guessing here would make one
        encoding the silent default for every future endpoint.
    cls_retry_policy : RetryPolicy, optional
        The retry schedule for transient failures; it **replaces** the default (3 attempts,
        2 s exponential base wait, ``OSError`` only) rather than nesting inside it. ``None``
        (default) keeps the default schedule.
    str_user_agent : str, optional
        ``User-Agent`` to send. ``bvmf.bmfbovespa.com.br`` answered 403 to urllib's default
        (measured 2026-12-26).

    Returns
    -------
    pathlib.Path
        The path the content was written to (``path_dest``).

    Raises
    ------
    ValueError
        If the URL is empty, its scheme is not http/https, or its host resolves to a
        non-public (private / loopback / link-local / reserved) address.
    OSError
        If the download fails (network error, non-2xx status, redirect, timeout, write) on
        the last attempt.
    """
    return call_with_backoff(
        lambda: _download_once(
            str_url,
            path_dest=path_dest,
            int_timeout_s=int_timeout_s,
            bytes_payload=bytes_payload,
            str_content_type=str_content_type,
            str_user_agent=str_user_agent,
        ),
        cls_policy=cls_retry_policy or _DEFAULT_RETRY_POLICY,
        str_label="download_file",
    )


@type_checker
def downloader_for(cls_retry_policy: RetryPolicy | None) -> DownloadFn:
    """Return :func:`download_file`, bound to ``cls_retry_policy`` only when one is given.

    Without a policy the plain function is returned, so callers (and test doubles of
    ``download_file`` with the original signature) see the call exactly as before.

    Parameters
    ----------
    cls_retry_policy : RetryPolicy or None
        The caller's retry schedule, if any.

    Returns
    -------
    DownloadFn
        The download callable to use.
    """
    if cls_retry_policy is None:
        return download_file
    return partial(download_file, cls_retry_policy=cls_retry_policy)


@type_checker
def _require_url(str_url: str) -> None:
    """Refuse a blank URL.

    Parameters
    ----------
    str_url : str
        The URL.

    Raises
    ------
    ValueError
        If it is blank.
    """
    if not str_url.strip():
        raise ValueError("empty download URL")


@type_checker
def _require_http_scheme(str_url: str) -> None:
    """Refuse a URL that is not ``http``/``https``.

    Parameters
    ----------
    str_url : str
        The URL.

    Raises
    ------
    ValueError
        For any other scheme, or none.
    """
    str_scheme = str_url.split("://", 1)[0].lower() if "://" in str_url else ""
    if str_scheme not in _ALLOWED_SCHEMES:
        raise ValueError(f"unsupported URL scheme (expected http/https): {str_url!r}")


@type_checker
def _build_request(
    str_url: str,
    *,
    bytes_payload: bytes | None,
    str_content_type: str | None,
    str_user_agent: str | None,
) -> request.Request:
    """Build the request: a ``GET``, or a ``POST`` when there is a payload.

    The scheme is validated before and redirects are blocked by :data:`_OPENER`, so ruff's
    arbitrary-scheme concern (S310) does not apply.

    Parameters
    ----------
    str_url : str
        The URL.
    bytes_payload : bytes or None
        Request body.
    str_content_type : str or None
        ``Content-Type`` for the payload.
    str_user_agent : str or None
        ``User-Agent``; ``None`` keeps urllib's.

    Returns
    -------
    urllib.request.Request
        The request.
    """
    tuple_headers = (("Content-Type", str_content_type), ("User-Agent", str_user_agent))
    return request.Request(  # noqa: S310
        str_url,
        data=bytes_payload,
        headers={name: value for name, value in tuple_headers if value is not None},
        method="GET" if bytes_payload is None else "POST",
    )


@type_checker
def _require_success(int_status: int, *, str_url: str) -> None:
    """Refuse a non-2xx answer.

    Parameters
    ----------
    int_status : int
        The answer's status.
    str_url : str
        The URL.

    Raises
    ------
    OSError
        If the status is not 2xx.
    """
    if not _HTTP_OK_MIN <= int_status <= _HTTP_OK_MAX:
        raise OSError(f"Download returned status {int_status} for {str_url!r}")


@type_checker
def _release(cls_err: error.URLError) -> None:
    """Close the response an HTTP error holds open; its headers stay readable.

    Parameters
    ----------
    cls_err : urllib.error.URLError
        The failure.
    """
    if isinstance(cls_err, error.HTTPError):
        cls_err.close()


@type_checker
def _read_body(cls_request: request.Request, *, str_url: str, int_timeout_s: int) -> bytes:
    """Open the request and read the whole body.

    Parameters
    ----------
    cls_request : urllib.request.Request
        The request.
    str_url : str
        The URL, for error messages.
    int_timeout_s : int
        Socket timeout in seconds.

    Returns
    -------
    bytes
        The body.

    Raises
    ------
    OSError
        On any transport failure or non-2xx answer.
    """
    try:
        with _OPENER.open(cls_request, timeout=int_timeout_s) as cls_response:  # noqa: S310
            _require_success(cls_response.status, str_url=str_url)
            return cls_response.read()
    except error.URLError as cls_err:
        _release(cls_err)
        raise OSError(f"Failed to download {str_url!r}: {cls_err}") from cls_err


@type_checker
def _download_once(
    str_url: str,
    *,
    path_dest: Path,
    int_timeout_s: int,
    bytes_payload: bytes | None,
    str_content_type: str | None,
    str_user_agent: str | None,
) -> Path:
    """Run one download attempt; :func:`download_file` wraps it in the retry schedule.

    Parameters
    ----------
    str_url : str
        The (http/https) URL to download.
    path_dest : pathlib.Path
        Destination file path.
    int_timeout_s : int
        Socket timeout in seconds.
    bytes_payload : bytes or None
        Request body; ``None`` issues a ``GET``.
    str_content_type : str or None
        ``Content-Type`` for the payload.
    str_user_agent : str or None
        ``User-Agent``; ``None`` keeps urllib's.

    Returns
    -------
    pathlib.Path
        ``path_dest``.

    Raises
    ------
    ValueError
        On a bad URL or non-public host (never retried).
    OSError
        On any transport failure.
    """
    _require_url(str_url)
    _require_http_scheme(str_url)
    _assert_public_host(str_url)
    path_dest.parent.mkdir(parents=True, exist_ok=True)
    cls_request = _build_request(
        str_url,
        bytes_payload=bytes_payload,
        str_content_type=str_content_type,
        str_user_agent=str_user_agent,
    )
    path_dest.write_bytes(_read_body(cls_request, str_url=str_url, int_timeout_s=int_timeout_s))
    return path_dest


@type_checker
def _url_host(str_url: str) -> str:
    """Return the URL's host, lower-cased and without a trailing dot.

    Parameters
    ----------
    str_url : str
        The URL.

    Returns
    -------
    str
        The host.

    Raises
    ------
    ValueError
        If there is none.
    """
    str_host = (urlsplit(str_url).hostname or "").rstrip(".").lower()
    if not str_host:
        raise ValueError(f"URL without host: {str_url!r}")
    return str_host


@type_checker
def _resolve_addresses(str_host: str) -> list[str]:
    """Return every address the host maps to.

    Parameters
    ----------
    str_host : str
        The host.

    Returns
    -------
    list of str
        The addresses.

    Raises
    ------
    OSError
        If the host cannot be resolved.
    """
    try:
        list_info = socket.getaddrinfo(str_host, None)
    except socket.gaierror as cls_err:
        raise OSError(f"Host not resolved ({str_host!r}): {cls_err}") from cls_err
    return [str(tuple_info[4][0]) for tuple_info in list_info]


@type_checker
def _require_public_address(str_address: str, *, str_host: str) -> None:
    """Refuse an address in a range an SSRF probe would target.

    Parameters
    ----------
    str_address : str
        The address.
    str_host : str
        The host it came from, for the error message.

    Raises
    ------
    ValueError
        If it is private, loopback, link-local, reserved, unspecified or multicast.
    """
    cls_ip = ipaddress.ip_address(str_address)
    if any(
        (
            cls_ip.is_private,
            cls_ip.is_loopback,
            cls_ip.is_link_local,
            cls_ip.is_reserved,
            cls_ip.is_unspecified,
            cls_ip.is_multicast,
        )
    ):
        raise ValueError(f"Host {str_host!r} resolves to a non-public address ({cls_ip})")


@type_checker
def _assert_public_host(str_url: str) -> None:
    """Reject a URL whose host resolves to a non-public address (SSRF guard).

    Resolves every address the host maps to and rejects the request if any is private,
    loopback, link-local, reserved, unspecified or multicast — the ranges an SSRF probe
    would target (e.g. ``127.0.0.1``, ``169.254.169.254``, ``10.x``, ``::1``, ``fc00::/7``).

    Parameters
    ----------
    str_url : str
        The URL whose host is validated.

    Raises
    ------
    ValueError
        If the host is empty or resolves to a non-public address.
    OSError
        If the host cannot be resolved.
    """
    str_host = _url_host(str_url)
    for str_address in _resolve_addresses(str_host):
        _require_public_address(str_address, str_host=str_host)
