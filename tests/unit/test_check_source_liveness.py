"""Unit tests for the source liveness check (``bin/check_source_liveness.py``).

The clock is fixed, every request is answered by a stub, and ``tests/conftest.py`` blocks the
network.
"""

from __future__ import annotations

from datetime import date, datetime
import json
import pathlib
import sys
from urllib import request
from zoneinfo import ZoneInfo

import pytest


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "bin"))

import check_source_liveness as liveness  # noqa: E402


_SAO_PAULO = ZoneInfo("America/Sao_Paulo")
_SESSION = date(2026, 12, 23)
_EMPTY_ZIP = b"PK\x05\x06" + b"\x00" * 18
_FULL_ZIP = b"PK\x03\x04data"
_ROWS = b'{"values":[["2026-12-23",1]]}'
_NO_ROWS = b'{"values":[],"pageCount":0}'


def _stub_fetch(dict_answers: dict[str, tuple[int, bytes]]) -> liveness.Fetch:
    """Return a fetch that answers by URL, and with an empty ZIP otherwise."""
    return lambda cls_request, **_: dict_answers.get(
        getattr(cls_request, "full_url", cls_request), (200, _EMPTY_ZIP)
    )


def _probe(
    str_name: str, *, str_url: str = "https://host/a", bool_discontinued: bool = False
) -> liveness.Probe:
    """Return a probe of one reader."""
    cls_request = request.Request("https://host/a")
    cls_request.full_url = str_url
    return liveness.Probe((str_name,), request.build_opener(), cls_request, bool_discontinued)


@pytest.fixture(scope="module")
def list_probes() -> list[liveness.Probe]:
    """Return the probes captured from the public readers."""
    return liveness.collect_probes(_SESSION)


def test_every_public_reader_has_a_probe(list_probes: list[liveness.Probe]) -> None:
    """A new reader without a probe fails here."""
    set_probed = {str_name for cls_probe in list_probes for str_name in cls_probe.tuple_readers}
    assert set_probed == set(liveness.public_readers())


def test_only_the_gl_reader_is_discontinued(list_probes: list[liveness.Probe]) -> None:
    """The discontinued sources come from the warning of the reader."""
    list_found = [c.tuple_readers for c in list_probes if c.bool_discontinued]
    assert list_found == [("DerivativesMarketConsiderationFactorsReader",)]


@pytest.mark.parametrize(
    ("dt_now", "bool_expected"),
    [
        (datetime(2026, 12, 23, 10, 0, tzinfo=_SAO_PAULO), True),
        (datetime(2026, 12, 23, 9, 59, tzinfo=_SAO_PAULO), False),
        (datetime(2026, 12, 23, 18, 0, tzinfo=_SAO_PAULO), False),
        (datetime(2026, 12, 27, 12, 0, tzinfo=_SAO_PAULO), False),
    ],
)
def test_business_hours(*, dt_now: datetime, bool_expected: bool) -> None:
    """Weekdays from 10:00 up to 18:00 count."""
    assert liveness.is_business_hours(dt_now) is bool_expected


def test_a_holiday_has_no_session() -> None:
    """The quotation service still shows the day before."""
    fn_fetch = _stub_fetch({liveness._SESSION_URL: (200, b'{"TradgFlr":{"date":"2026-12-24"}}')})
    dt_noon = datetime(2026, 12, 25, 12, 0, tzinfo=_SAO_PAULO)
    assert liveness.session_to_check(dt_noon, fn_fetch=fn_fetch) is None


def test_the_session_checked_is_the_last_one_with_a_price_report() -> None:
    """A holiday before today is skipped."""
    fn_fetch = _stub_fetch(
        {
            liveness._SESSION_URL: (200, b'{"TradgFlr":{"date":"2026-12-28"}}'),
            liveness._PRICE_REPORT_URL.format(_SESSION): (200, _FULL_ZIP),
        }
    )
    dt_noon = datetime(2026, 12, 28, 12, 0, tzinfo=_SAO_PAULO)
    assert liveness.session_to_check(dt_noon, fn_fetch=fn_fetch) == _SESSION


@pytest.mark.parametrize(
    ("tuple_answer", "bool_discontinued", "bool_seen", "str_expected"),
    [
        ((200, _EMPTY_ZIP), False, False, "missing"),
        ((200, _EMPTY_ZIP), False, True, "stale"),
        ((200, _NO_ROWS), False, False, "missing"),
        ((404, b""), False, False, "missing"),
        ((200, _FULL_ZIP), False, False, "ok"),
        ((200, _EMPTY_ZIP), True, False, "discontinued"),
        ((200, _FULL_ZIP), True, False, "returned"),
        ((403, b""), False, True, "inconclusive"),
        ((0, b""), False, True, "inconclusive"),
    ],
)
def test_judge(
    *, tuple_answer: tuple[int, bytes], bool_discontinued: bool, bool_seen: bool, str_expected: str
) -> None:
    """An empty archive with status 200 is no data, as the discontinued GL file answers."""
    str_result = liveness.judge(
        tuple_answer, bool_discontinued=bool_discontinued, bool_seen=bool_seen
    )
    assert str_result == str_expected


def test_a_host_without_any_answer_is_inconclusive() -> None:
    """A whole host down is not a dead link."""
    list_two = [_probe("A"), _probe("B", str_url="https://host/b")]
    dict_results = liveness.discard_down_hosts(
        {"A": "missing", "B": "stale"}, list_probes=list_two
    )
    assert dict_results == {"A": "inconclusive", "B": "inconclusive"}


def test_three_bad_results_in_a_row_are_reported() -> None:
    """Two are not enough."""
    dict_first = liveness.next_record({}, str_result="missing")
    dict_second = liveness.next_record(dict_first, str_result="missing")
    dict_third = liveness.next_record(dict_second, str_result="missing")
    tuple_flags = (liveness.is_reportable(dict_second), liveness.is_reportable(dict_third))
    assert tuple_flags == (False, True)


def test_data_again_resets_the_count() -> None:
    """A source that answers starts from zero."""
    dict_record = liveness.next_record({"result": "stale", "count": 2}, str_result="ok")
    assert dict_record == {"result": "ok", "count": 1, "seen": True}


def test_an_inconclusive_result_keeps_the_history() -> None:
    """It neither counts nor resets."""
    dict_record = {"result": "missing", "count": 2, "seen": False}
    assert liveness.next_record(dict_record, str_result="inconclusive") == dict_record


def test_an_older_date_with_data_answers_for_the_source() -> None:
    """A monthly file is empty on most sessions."""
    fn_fetch = _stub_fetch({"https://host/month": (200, _FULL_ZIP)})
    tuple_answer = liveness.fetch_newest(
        _probe("A"),
        list_older=[_probe("A", str_url="https://host/month")],
        fn_fetch=fn_fetch,
    )
    assert tuple_answer == (200, _FULL_ZIP)


def test_the_range_request_starts_a_month_earlier() -> None:
    """Only the start date of the path moves."""
    cls_request = request.Request("https://host/t/2026-12-23/2026-12-23/1/1", data=b"{}")
    cls_range = liveness.range_request(cls_request, date_session=_SESSION)
    assert cls_range.full_url == "https://host/t/2026-11-22/2026-12-23/1/1"


@pytest.mark.parametrize(
    ("bytes_body", "bool_expected"),
    [(_ROWS, True), (_NO_ROWS, False), (b'{"results":[]}', False), (b"", False)],
)
def test_has_data(*, bytes_body: bytes, bool_expected: bool) -> None:
    """A JSON answer needs a row."""
    assert liveness.has_data(bytes_body) is bool_expected


def test_outside_the_window_nothing_is_requested_or_saved(tmp_path: pathlib.Path) -> None:
    """A Sunday run is inconclusive."""
    path_state = tmp_path / "state.json"
    list_asked: list[object] = []
    liveness.run(
        path_state,
        date_forced=None,
        dt_now=datetime(2026, 12, 27, 12, 0, tzinfo=_SAO_PAULO),
        fn_fetch=list_asked.append,
    )
    assert (list_asked, path_state.exists()) == ([], False)


def test_a_finished_month_sends_no_request(tmp_path: pathlib.Path) -> None:
    """The other runs of the month exit at once."""
    path_state = tmp_path / "state.json"
    path_state.write_text(json.dumps({"done": "2026-12"}), encoding="utf-8")
    list_asked: list[object] = []
    liveness.run(
        path_state,
        date_forced=None,
        dt_now=datetime(2026, 12, 23, 12, 0, tzinfo=_SAO_PAULO),
        fn_fetch=list_asked.append,
    )
    assert list_asked == []


@pytest.mark.parametrize(
    ("str_result", "str_done"), [("ok", "2026-12"), ("missing", None), ("inconclusive", None)]
)
def test_the_month_ends_only_when_every_source_is_fine(
    *,
    str_result: str,
    str_done: str | None,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An inconclusive run saves nothing."""
    path_state = tmp_path / "state.json"
    monkeypatch.setattr(liveness, "session_to_check", lambda *_, **__: _SESSION)
    monkeypatch.setattr(
        liveness, "check_sources", lambda *_, **__: ([_probe("A")], {"A": str_result})
    )
    liveness.run(
        path_state, date_forced=None, dt_now=datetime(2026, 12, 24, 12, 0, tzinfo=_SAO_PAULO)
    )
    assert liveness.read_state(path_state)["done"] == str_done


def test_the_third_day_reports_the_source(
    *, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The count is kept between runs."""
    list_sent: list[list[str]] = []
    monkeypatch.setattr(liveness, "report", list_sent.append)
    monkeypatch.setattr(liveness, "session_to_check", lambda *_, **__: _SESSION)
    monkeypatch.setattr(
        liveness, "check_sources", lambda *_, **__: ([_probe("A")], {"A": "missing"})
    )
    path_state = tmp_path / "state.json"
    liveness.run(path_state, date_forced=None, dt_now=datetime(2026, 12, 2, 12, tzinfo=_SAO_PAULO))
    liveness.run(path_state, date_forced=None, dt_now=datetime(2026, 12, 3, 12, tzinfo=_SAO_PAULO))
    liveness.run(path_state, date_forced=None, dt_now=datetime(2026, 12, 4, 12, tzinfo=_SAO_PAULO))
    assert list_sent == [[], [], ["`missing` (3x) A: https://host/a"]]


def test_the_issue_body_carries_the_marker() -> None:
    """The tracker is found again by it."""
    assert liveness._ISSUE_MARKER in liveness.build_issue_body(["x"])
