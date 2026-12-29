"""A malformed JSON answer raises the same error, with the same message, at the same place.

Every case was found by replaying each reader with the same broken payload before and after the
functions were split: a helper that checked the raw payload's type raised before the reader's own
error could.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from functools import partial
import json
from pathlib import Path

import pytest

from opendata_b3._internal.utils import http_downloader
from opendata_b3.daily_bulletin import (
    BdiBtbLoanBalanceReader,
    BdiIndexesClosingEvolutionReader,
    BdiPreviaReader,
)
from opendata_b3.market_data import B3ListedCompaniesReader, IbovTheoreticalPortfolioReader
from opendata_b3.market_files import HistoricalSigmaReader


Serve = Callable[..., None]

_DAY = date(2026, 1, 2)


def _download(str_url: str, *, list_left: list[object], path_dest: Path, **kwargs: object) -> Path:
    """Write the next payload, repeating the last one.

    Parameters
    ----------
    str_url : str
        The URL asked for.
    list_left : list of object
        Payloads still to serve.
    path_dest : pathlib.Path
        Where to write.
    **kwargs : object
        Request options.

    Returns
    -------
    pathlib.Path
        The written file.
    """
    list_left.append(list_left[-1])
    path_dest.write_text(json.dumps(list_left.pop(0)), encoding="utf-8")
    return path_dest


def _install(*payloads: object, monkeypatch: pytest.MonkeyPatch) -> None:
    """Answer the n-th download with the n-th payload.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Replaces the download seam.
    *payloads : object
        JSON documents, in download order.
    """
    monkeypatch.setattr(
        http_downloader, "download_file", partial(_download, list_left=list(payloads))
    )


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    """Return the installer of payloads for this test.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Replaces the download seam.

    Returns
    -------
    Serve
        Takes the payloads.
    """
    return partial(_install, monkeypatch=monkeypatch)


def test_bdi_values_that_are_not_a_list(serve: Serve) -> None:
    """A paginated table whose values are a number fails the row trimmer.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve({"table": {"columns": [{"name": "TckrSymb"}], "values": 1}})
    with pytest.raises(TypeError, match=r"_trim_unnamed_tail\(\) parameter list_values=1"):
        BdiBtbLoanBalanceReader(_DAY).read()


@pytest.mark.parametrize(
    "cls_reader", [BdiPreviaReader, BdiIndexesClosingEvolutionReader], ids=["tree", "indexes"]
)
def test_bdi_table_that_is_not_an_object(serve: Serve, *, cls_reader: type) -> None:
    """A tree whose table is a string fails the leaf walk.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    cls_reader : type
        A reader of a nested table.
    """
    serve({"table": "x"})
    with pytest.raises(TypeError, match=r"_list_leaves\(\) parameter dict_node='x'"):
        cls_reader(_DAY).read()


@pytest.mark.parametrize(
    ("children", "cls_error", "str_message"),
    [
        ("x", AttributeError, "'str' object has no attribute 'get'"),
        (1, TypeError, "'int' object is not iterable"),
        ([1], AttributeError, "'int' object has no attribute 'get'"),
        ([None], AttributeError, "'NoneType' object has no attribute 'get'"),
    ],
)
def test_bdi_children_of_another_shape(
    serve: Serve, *, children: object, cls_error: type[Exception], str_message: str
) -> None:
    """Children that are not a list of objects fail while their labels are read.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    children : object
        What the payload holds instead.
    cls_error : type
        The error.
    str_message : str
        Its message.
    """
    serve({"table": {"children": children}})
    with pytest.raises(cls_error, match=str_message):
        BdiPreviaReader(_DAY).read()


@pytest.mark.parametrize(
    ("payload", "str_message"),
    [
        (None, "'NoneType' object is not subscriptable"),
        (1, "'int' object is not subscriptable"),
        ([], "list indices must be integers or slices, not str"),
        ({"page": 1, "results": []}, "'int' object is not subscriptable"),
    ],
)
def test_listed_companies_answer_of_another_shape(
    serve: Serve, *, payload: object, str_message: str
) -> None:
    """An answer or page block that is not an object fails where it is indexed.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    payload : object
        The answer.
    str_message : str
        The error's message.
    """
    serve(payload)
    with pytest.raises(TypeError, match=str_message):
        B3ListedCompaniesReader().read()


def test_listed_companies_later_page_without_a_page_block(serve: Serve) -> None:
    """Every page must carry its page block, not only the first.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve(
        {"page": {"totalPages": 2, "totalRecords": 2}, "results": [{}]},
        {"results": [{}]},
    )
    with pytest.raises(KeyError, match="page"):
        B3ListedCompaniesReader().read()


def test_listed_companies_row_that_is_a_list(serve: Serve) -> None:
    """A row that is not an object fails the return check of the page walk.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve({"page": {"totalPages": 1, "totalRecords": 1}, "results": [[]]})
    with pytest.raises(TypeError, match=r"_read_pages\(\) return"):
        B3ListedCompaniesReader().read()


@pytest.mark.parametrize(
    "cls_reader", [IbovTheoreticalPortfolioReader, HistoricalSigmaReader], ids=["index", "sigma"]
)
@pytest.mark.parametrize(
    ("payload", "str_message"),
    [
        (None, "'NoneType' object is not subscriptable"),
        (1, "'int' object is not subscriptable"),
        ([], "list indices must be integers or slices, not str"),
        ("", "string indices must be integers"),
    ],
)
def test_paged_answer_that_is_not_an_object(
    serve: Serve, *, cls_reader: type, payload: object, str_message: str
) -> None:
    """A page that is not an object fails where it is indexed.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    cls_reader : type
        A paged reader.
    payload : object
        The answer.
    str_message : str
        The error's message.
    """
    serve(payload)
    with pytest.raises(TypeError, match=str_message):
        cls_reader().read()


@pytest.mark.parametrize(
    "cls_reader", [IbovTheoreticalPortfolioReader, HistoricalSigmaReader], ids=["index", "sigma"]
)
def test_paged_results_that_are_null(serve: Serve, *, cls_reader: type) -> None:
    """A null ``results`` reads as an empty page.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    cls_reader : type
        A paged reader.
    """
    serve({"header": {}, "page": {"totalPages": 1, "totalRecords": 1}, "results": None})
    with pytest.raises(ValueError, match="page 1 of 1 is empty"):
        cls_reader().read()


def test_portfolio_header_that_is_a_list(serve: Serve) -> None:
    """A header that is not an object fails the frame builder.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve({"header": [], "page": {"totalPages": 1, "totalRecords": 1}, "results": [{}]})
    with pytest.raises(TypeError, match=r"_to_frame\(\) parameter dict_header=\[\]"):
        IbovTheoreticalPortfolioReader().read()


def test_portfolio_row_that_is_a_string(serve: Serve) -> None:
    """A row that is not an object fails the frame builder.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve({"header": {}, "page": {"totalPages": 1, "totalRecords": 1}, "results": ["x"]})
    with pytest.raises(TypeError, match=r"_to_frame\(\) parameter list_rows"):
        IbovTheoreticalPortfolioReader().read()


def test_sigma_row_that_is_a_list(serve: Serve) -> None:
    """A row without keys fails when its keys are read.

    Parameters
    ----------
    serve : Serve
        Installs the payloads.
    """
    serve({"page": {"totalPages": 1, "totalRecords": 1}, "results": [[]]})
    with pytest.raises(TypeError, match=r"_to_frame\(\) parameter list_rows"):
        HistoricalSigmaReader().read()
