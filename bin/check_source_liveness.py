#!/usr/bin/env python
"""Scheduled, non-blocking check for B3 sources that stopped publishing.

The sources come from the readers themselves: every public reader is built and read with
``OpenerDirector.open`` intercepted, so the first request it would send is captured and nothing
leaves the machine. Readers sending the same request share one probe, which replays that request
with the reader's own opener and reads only the start of the answer.

Each source is ``ok``, ``stale``, ``missing``, ``inconclusive`` or ``discontinued`` (``returned``
when a discontinued one answers again). ``stale`` and ``missing`` reach the tracking issue only
after enough conclusive runs in a row on different days. The reasons for every rule are in
``docs/maintenance.md``. The script always exits 0.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import dataclasses
from datetime import date, datetime, timedelta
import http.client
import importlib
import inspect
import json
import logging
import logging.handlers
import os
from pathlib import Path
import pkgutil
import socket
import sys
import time
from unittest import mock
from urllib import error, parse, request
from zoneinfo import ZoneInfo

import check_bdi_catalog

import opendata_b3


_ISSUE_LABEL = "source-liveness"
_ISSUE_MARKER = "<!-- source-liveness-bot -->"
_ISSUE_TITLE = "Fontes da B3 sem dados (verificacao agendada)"

_TIMEZONE = ZoneInfo("America/Sao_Paulo")
_OPENING_HOUR = 10
_CLOSING_HOUR = 18
_SATURDAY = 5
_MAX_LOOKBACK_DAYS = 10
_RUNS_TO_REPORT = 3

_TIMEOUT_S = 30
_PAUSE_S = 1.0
_CHUNK_BYTES = 65_536
_MAX_BYTES = 2_097_152
_HTTP_OK = range(200, 300)
_HTTP_GONE = (*range(300, 401), 404, 410)

_SESSION_URL = "https://cotacao.b3.com.br/mds/api/v1/DailyFluctuationHistory/PETR4"
_PRICE_REPORT_URL = "https://www.b3.com.br/pesquisapregao/download?filelist=PR{:%y%m%d}.zip"
_ZIP_MAGIC = b"PK\x03\x04"
_EMPTY_ZIP_MAGIC = b"PK\x05\x06"
_ROWS_MARKER = b'"values":[['

_DNS_STUB = [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("8.8.8.8", 0))]
_SAMPLE_ARGUMENTS: dict[str, object] = {
    "company_code": "PETR",
    "isins": ("BRPETRACNPR6",),
    "trading_names": ("PETROBRAS",),
}
_BAD_RESULTS = ("stale", "missing", "returned")

Fetch = Callable[..., tuple[int, bytes]]


@dataclasses.dataclass(frozen=True)
class Probe:
    """One source: the request its readers send first.

    Attributes
    ----------
    tuple_readers : tuple of str
        The readers that send this request.
    cls_opener : urllib.request.OpenerDirector
        The opener the readers use.
    cls_request : urllib.request.Request
        The captured request.
    bool_discontinued : bool
        Whether the reader warns before sending it.
    """

    tuple_readers: tuple[str, ...]
    cls_opener: request.OpenerDirector
    cls_request: request.Request
    bool_discontinued: bool

    @property
    def name(self) -> str:
        """Key of this source in the state file."""
        return self.tuple_readers[0]

    @property
    def host(self) -> str:
        """Host the request goes to."""
        return parse.urlsplit(self.cls_request.full_url).netloc


class _CapturedRequest(BaseException):
    """Stops a reader at its first request; no retry or ``except Exception`` swallows it."""


def _intercept(
    cls_opener: request.OpenerDirector, *tuple_args: object, **_dict_kwargs: object
) -> None:
    """Stand in for ``OpenerDirector.open`` and hand the request back.

    Parameters
    ----------
    cls_opener : urllib.request.OpenerDirector
        The opener the reader called.
    *tuple_args : object
        The positional arguments of ``open``; the first is the request.
    **_dict_kwargs : object
        Ignored.

    Raises
    ------
    _CapturedRequest
        Always.
    """
    raise _CapturedRequest(cls_opener, tuple_args[0])


def public_readers() -> dict[str, type]:
    """Return every reader the public sections export.

    Returns
    -------
    dict of {str: type}
        Reader class by name.
    """
    dict_readers: dict[str, type] = {}
    for cls_info in pkgutil.iter_modules(opendata_b3.__path__):
        if cls_info.ispkg and not cls_info.name.startswith("_"):
            cls_module = importlib.import_module(f"opendata_b3.{cls_info.name}")
            dict_readers.update(
                {str_name: getattr(cls_module, str_name) for str_name in cls_module.__all__}
            )
    return dict_readers


def sample_arguments(cls_reader: type, *, date_session: date) -> dict[str, object]:
    """Return the constructor arguments a probe of this reader needs.

    Parameters
    ----------
    cls_reader : type
        The reader class.
    date_session : datetime.date
        The session to ask for.

    Returns
    -------
    dict of {str: object}
        ``date_ref`` whenever the reader takes it, plus every other required argument.

    Raises
    ------
    KeyError
        When a required argument has no sample value.
    """
    date_month = (date_session.replace(day=1) - timedelta(days=1)).replace(day=1)
    dict_samples = _SAMPLE_ARGUMENTS | {"date_ref": date_session, "reference_month": date_month}
    return {
        cls_param.name: dict_samples[cls_param.name]
        for cls_param in inspect.signature(cls_reader).parameters.values()
        if cls_param.name == "date_ref" or cls_param.default is cls_param.empty
    }


def _capture(cls_reader: type, *, date_session: date) -> Probe | None:
    """Return the probe of one reader, or ``None`` when it sends no request.

    Parameters
    ----------
    cls_reader : type
        The reader class.
    date_session : datetime.date
        The session to ask for.

    Returns
    -------
    Probe or None
        The captured request, or ``None``.
    """
    cls_warnings = logging.handlers.BufferingHandler(capacity=sys.maxsize)
    cls_warnings.setLevel(logging.WARNING)
    cls_logger = logging.getLogger(opendata_b3.__name__)
    cls_logger.addHandler(cls_warnings)
    try:
        cls_reader(**sample_arguments(cls_reader, date_session=date_session)).read()
    except _CapturedRequest as cls_captured:
        cls_opener, cls_request = cls_captured.args
        return Probe((cls_reader.__name__,), cls_opener, cls_request, bool(cls_warnings.buffer))
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as cls_err:
        print(f"no probe for {cls_reader.__name__}: {cls_err!r}", file=sys.stderr)
    finally:
        cls_logger.removeHandler(cls_warnings)
    return None


def collect_probes(date_session: date) -> list[Probe]:
    """Capture one probe per distinct request of the public readers, without any network.

    Parameters
    ----------
    date_session : datetime.date
        The session to ask for.

    Returns
    -------
    list of Probe
        One per distinct method, URL and body.
    """
    dict_probes: dict[tuple[object, ...], Probe] = {}
    with (
        mock.patch.object(request.OpenerDirector, "open", new=_intercept),
        mock.patch.object(socket, "getaddrinfo", return_value=_DNS_STUB),
    ):
        for _, cls_reader in sorted(public_readers().items()):
            cls_probe = _capture(cls_reader, date_session=date_session)
            if cls_probe is None:
                continue
            cls_request = cls_probe.cls_request
            tuple_key = (cls_request.get_method(), cls_request.full_url, cls_request.data)
            cls_first = dict_probes.setdefault(tuple_key, cls_probe)
            if cls_first is not cls_probe:
                dict_probes[tuple_key] = dataclasses.replace(
                    cls_first, tuple_readers=cls_first.tuple_readers + cls_probe.tuple_readers
                )
    return list(dict_probes.values())


def _read_start(cls_response: http.client.HTTPResponse) -> bytes:
    """Read as little of an answer as tells whether it has data.

    Parameters
    ----------
    cls_response : http.client.HTTPResponse
        The open answer.

    Returns
    -------
    bytes
        The first chunk; a JSON answer is read on until its first row or its end.
    """
    bytes_body = cls_response.read(_CHUNK_BYTES)
    while (
        bytes_body.startswith(b"{")
        and _ROWS_MARKER not in bytes_body
        and len(bytes_body) < _MAX_BYTES
    ):
        bytes_chunk = cls_response.read(_CHUNK_BYTES)
        if not bytes_chunk:
            break
        bytes_body += bytes_chunk
    return bytes_body


def fetch(
    cls_request: request.Request | str, *, cls_opener: request.OpenerDirector | None = None
) -> tuple[int, bytes]:
    """Send one request, after a pause.

    Parameters
    ----------
    cls_request : urllib.request.Request or str
        The request or URL.
    cls_opener : urllib.request.OpenerDirector, optional
        The opener to use.

    Returns
    -------
    tuple of (int, bytes)
        Status and start of the body; status 0 when there was no answer.
    """
    time.sleep(_PAUSE_S)
    try:
        with (cls_opener or request.build_opener()).open(
            cls_request, timeout=_TIMEOUT_S
        ) as cls_response:
            return cls_response.status, _read_start(cls_response)
    except error.HTTPError as cls_err:
        cls_err.close()
        return cls_err.code, b""
    except (OSError, http.client.HTTPException):
        return 0, b""


def has_data(bytes_body: bytes) -> bool:
    """Return whether an answer carries data.

    Parameters
    ----------
    bytes_body : bytes
        The start of the body.

    Returns
    -------
    bool
        ``False`` for an empty body, an empty ZIP or a JSON answer without rows.
    """
    if not bytes_body or bytes_body.startswith(_EMPTY_ZIP_MAGIC) or b'"results":[]' in bytes_body:
        return False
    return b'"values":[]' not in bytes_body or _ROWS_MARKER in bytes_body


def judge(tuple_answer: tuple[int, bytes], *, bool_discontinued: bool, bool_seen: bool) -> str:
    """Turn one answer into a result.

    Parameters
    ----------
    tuple_answer : tuple of (int, bytes)
        Status and start of the body.
    bool_discontinued : bool
        Whether the source is known to be discontinued.
    bool_seen : bool
        Whether an earlier run saw data here.

    Returns
    -------
    str
        The result; a refused, failed or blocked request is ``inconclusive``.
    """
    int_status, bytes_body = tuple_answer
    if int_status not in (*_HTTP_OK, *_HTTP_GONE):
        return "inconclusive"
    if int_status in _HTTP_OK and has_data(bytes_body):
        return "returned" if bool_discontinued else "ok"
    if bool_discontinued:
        return "discontinued"
    return "stale" if bool_seen else "missing"


def discard_down_hosts(
    dict_results: dict[str, str], *, list_probes: list[Probe]
) -> dict[str, str]:
    """Make every result of a host inconclusive when none of its sources answers with data.

    A host with a single source is trusted: there is nothing to compare it with.

    Parameters
    ----------
    dict_results : dict of {str: str}
        Result by source name.
    list_probes : list of Probe
        The sources.

    Returns
    -------
    dict of {str: str}
        The corrected results.
    """
    dict_hosts: dict[str, list[str]] = {}
    for cls_probe in list_probes:
        if not cls_probe.bool_discontinued:
            dict_hosts.setdefault(cls_probe.host, []).append(cls_probe.name)
    dict_out = dict(dict_results)
    for list_names in dict_hosts.values():
        if len(list_names) > 1 and all(dict_results[str_name] != "ok" for str_name in list_names):
            dict_out.update(dict.fromkeys(list_names, "inconclusive"))
    return dict_out


def next_record(dict_record: dict, *, str_result: str) -> dict:
    """Count one result into the history of its source.

    ``gap`` is the longest run of bad results that ended with data again: the source's usual
    silence, which a later run must exceed to be reported.

    Parameters
    ----------
    dict_record : dict
        ``result``, ``count``, ``seen`` and ``gap``; empty for a new source.
    str_result : str
        This run's result.

    Returns
    -------
    dict
        The new history; unchanged for an inconclusive or discontinued result.
    """
    if str_result in {"inconclusive", "discontinued"}:
        return dict_record
    int_count = dict_record.get("count", 0)
    int_gap = dict_record.get("gap", 0)
    if str_result == "ok":
        int_gap = max(int_gap, int_count) if dict_record.get("seen") else int_gap
        return {"result": str_result, "count": 0, "seen": True, "gap": int_gap}
    int_count = int_count + 1 if dict_record.get("result") == str_result else 1
    return {
        "result": str_result,
        "count": int_count,
        "seen": dict_record.get("seen", False),
        "gap": int_gap,
    }


def is_reportable(dict_record: dict) -> bool:
    """Return whether a source has failed long enough to be reported.

    Parameters
    ----------
    dict_record : dict
        The history of the source.

    Returns
    -------
    bool
        Whether it reaches the tracking issue.
    """
    int_needed = max(_RUNS_TO_REPORT, dict_record.get("gap", 0) + 1)
    return dict_record.get("result") in _BAD_RESULTS and dict_record.get("count", 0) >= int_needed


def is_business_hours(dt_now: datetime) -> bool:
    """Return whether the clock is inside B3's business hours.

    Parameters
    ----------
    dt_now : datetime.datetime
        The current time, with a time zone.

    Returns
    -------
    bool
        Monday to Friday, 10:00 up to 18:00 in Sao Paulo.
    """
    dt_local = dt_now.astimezone(_TIMEZONE)
    return dt_local.weekday() < _SATURDAY and _OPENING_HOUR <= dt_local.hour < _CLOSING_HOUR


def is_session_day(date_today: date, *, fn_fetch: Fetch) -> bool:
    """Return whether B3's quotation service already shows trades of today.

    Parameters
    ----------
    date_today : datetime.date
        Today in Sao Paulo.
    fn_fetch : Fetch
        Sends the request.

    Returns
    -------
    bool
        ``False`` as well when the service does not answer.
    """
    _, bytes_body = fn_fetch(_SESSION_URL)
    try:
        return json.loads(bytes_body)["TradgFlr"]["date"] == date_today.isoformat()
    except (KeyError, TypeError, ValueError):
        return False


def previous_session(date_today: date, *, fn_fetch: Fetch) -> date | None:
    """Return the newest day before today that has a price report.

    Parameters
    ----------
    date_today : datetime.date
        Today in Sao Paulo.
    fn_fetch : Fetch
        Sends the requests.

    Returns
    -------
    datetime.date or None
        ``None`` when no day in the lookback has one.
    """
    for int_back in range(1, _MAX_LOOKBACK_DAYS + 1):
        date_day = date_today - timedelta(days=int_back)
        if date_day.weekday() >= _SATURDAY:
            continue
        if fn_fetch(_PRICE_REPORT_URL.format(date_day))[1].startswith(_ZIP_MAGIC):
            return date_day
    return None


def session_to_check(dt_now: datetime, *, fn_fetch: Fetch) -> date | None:
    """Return the session the sources must have, or ``None`` when this run cannot judge.

    Parameters
    ----------
    dt_now : datetime.datetime
        The current time, with a time zone.
    fn_fetch : Fetch
        Sends the requests.

    Returns
    -------
    datetime.date or None
        The last session before today, only on a session day in business hours.
    """
    if not is_business_hours(dt_now):
        return None
    date_today = dt_now.astimezone(_TIMEZONE).date()
    if not is_session_day(date_today, fn_fetch=fn_fetch):
        return None
    return previous_session(date_today, fn_fetch=fn_fetch)


def check_sources(list_probes: list[Probe], *, dict_records: dict, fn_fetch: Fetch) -> dict:
    """Probe every source and judge the answers.

    Parameters
    ----------
    list_probes : list of Probe
        The sources.
    dict_records : dict
        History by source name.
    fn_fetch : Fetch
        Sends the requests.

    Returns
    -------
    dict of {str: str}
        Result by source name.
    """
    dict_results = {
        cls_probe.name: judge(
            fn_fetch(cls_probe.cls_request, cls_opener=cls_probe.cls_opener),
            bool_discontinued=cls_probe.bool_discontinued,
            bool_seen=dict_records.get(cls_probe.name, {}).get("seen", False),
        )
        for cls_probe in list_probes
    }
    return discard_down_hosts(dict_results, list_probes=list_probes)


def read_state(path_state: Path | None) -> dict:
    """Read the history of earlier runs.

    Parameters
    ----------
    path_state : pathlib.Path or None
        The state file.

    Returns
    -------
    dict
        ``day`` and ``sources``; empty when the file is absent or broken, which only delays a
        report.
    """
    try:
        dict_state = json.loads(path_state.read_text(encoding="utf-8")) if path_state else {}
    except (OSError, ValueError):
        dict_state = {}
    return {"day": dict_state.get("day"), "sources": dict_state.get("sources", {})}


def build_issue_body(list_lines: list[str]) -> str:
    """Render the tracking issue's body.

    Parameters
    ----------
    list_lines : list of str
        One line per reportable source.

    Returns
    -------
    str
        Markdown with the hidden marker.
    """
    str_lines = "\n".join(f"- {str_line}" for str_line in list_lines)
    return (
        f"{_ISSUE_MARKER}\n\nFontes com o mesmo resultado em execucoes seguidas. O que fazer com "
        f"cada resultado esta em `docs/maintenance.md`.\n\n{str_lines}\n"
    )


def upsert_issue(str_api: str, *, list_lines: list[str]) -> None:
    """Open the tracking issue, or update and reopen it.

    Parameters
    ----------
    str_api : str
        The ``.../repos/{owner}/{name}`` API base.
    list_lines : list of str
        One line per reportable source.
    """
    str_body = build_issue_body(list_lines)
    list_issues = check_bdi_catalog._api(
        "GET", str_url=f"{str_api}/issues?state=all&labels={_ISSUE_LABEL}"
    )
    for dict_issue in list_issues:
        if _ISSUE_MARKER in (dict_issue.get("body") or ""):
            check_bdi_catalog._api(
                "PATCH",
                str_url=f"{str_api}/issues/{dict_issue['number']}",
                dict_body={"body": str_body, "state": "open"},
            )
            return
    check_bdi_catalog._api(
        "POST",
        str_url=f"{str_api}/issues",
        dict_body={"title": _ISSUE_TITLE, "body": str_body, "labels": [_ISSUE_LABEL]},
    )


def report(list_lines: list[str]) -> None:
    """Send the reportable sources to the tracking issue, when the job can.

    Parameters
    ----------
    list_lines : list of str
        One line per reportable source.
    """
    str_repo = os.environ.get("GITHUB_REPOSITORY")
    if not list_lines or not str_repo or not os.environ.get("GITHUB_TOKEN"):
        return
    try:
        upsert_issue(f"{check_bdi_catalog._GH_API}/repos/{str_repo}", list_lines=list_lines)
    except (OSError, ValueError) as cls_err:
        print(f"could not report to GitHub ({cls_err})", file=sys.stderr)


def print_results(list_probes: list[Probe], *, dict_results: dict[str, str]) -> None:
    """Print one line per source and the totals.

    Parameters
    ----------
    list_probes : list of Probe
        The sources.
    dict_results : dict of {str: str}
        Result by source name.
    """
    for cls_probe in list_probes:
        print(
            f"{dict_results[cls_probe.name]:<13} {', '.join(cls_probe.tuple_readers)}  "
            f"{cls_probe.cls_request.full_url}"
        )
    list_results = list(dict_results.values())
    print({str_result: list_results.count(str_result) for str_result in sorted(set(list_results))})


def run(path_state: Path | None, *, date_forced: date | None, dt_now: datetime) -> None:
    """Run one check.

    Parameters
    ----------
    path_state : pathlib.Path or None
        Where the history is kept.
    date_forced : datetime.date or None
        A past session to probe whatever the clock says; nothing is saved or reported.
    dt_now : datetime.datetime
        The current time, with a time zone.
    """
    dict_state = read_state(path_state)
    str_today = dt_now.astimezone(_TIMEZONE).date().isoformat()
    if date_forced is None and dict_state["day"] == str_today:
        print("already checked today")
        return
    date_session = date_forced or session_to_check(dt_now, fn_fetch=fetch)
    list_probes = collect_probes(date_session or dt_now.astimezone(_TIMEZONE).date())
    if date_session is None:
        print_results(
            list_probes,
            dict_results={cls_probe.name: "inconclusive" for cls_probe in list_probes},
        )
        return
    dict_records = dict_state["sources"]
    dict_results = check_sources(list_probes, dict_records=dict_records, fn_fetch=fetch)
    print_results(list_probes, dict_results=dict_results)
    if date_forced is not None or set(dict_results.values()) <= {"inconclusive"}:
        return
    for str_name, str_result in dict_results.items():
        dict_records[str_name] = next_record(dict_records.get(str_name, {}), str_result=str_result)
    if path_state:
        path_state.write_text(
            json.dumps({"day": str_today, "sources": dict_records}), encoding="utf-8"
        )
    report(
        [
            f"`{dict_records[cls_probe.name]['result']}` "
            f"({dict_records[cls_probe.name]['count']}x) "
            f"{', '.join(cls_probe.tuple_readers)}: {cls_probe.cls_request.full_url}"
            for cls_probe in list_probes
            if is_reportable(dict_records.get(cls_probe.name, {}))
        ]
    )


def main(list_argv: list[str] | None = None) -> int:
    """Parse the arguments and run the check.

    Parameters
    ----------
    list_argv : list of str, optional
        Command line, by default the process's.

    Returns
    -------
    int
        Always ``0``: a dead source is reported as an issue, never as a failed check.
    """
    cls_parser = argparse.ArgumentParser(description=main.__doc__)
    cls_parser.add_argument("--state", type=Path)
    cls_parser.add_argument("--session-date", type=date.fromisoformat)
    cls_args = cls_parser.parse_args(list_argv)
    run(cls_args.state, date_forced=cls_args.session_date, dt_now=datetime.now(_TIMEZONE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
