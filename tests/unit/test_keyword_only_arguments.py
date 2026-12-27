"""Every argument after the first is keyword-only, and keywords are still type-checked."""

from datetime import date

import pytest

from opendata_b3.daily_bulletin import BdiStocksSummaryReader
from opendata_b3.market_data import B3MonthlyTradingSummaryReader
from opendata_b3.market_files import HistoricalSigmaReader
from opendata_b3.platforms import TradingHoursStocksReader
from opendata_b3.search_trading_session import PriceReportReader
from opendata_b3.warranties import WarrantiesStocksUnitsEtfsReader


_DATE = date(2025, 1, 2)
_CASES = [
    (BdiStocksSummaryReader, _DATE, {}),
    (B3MonthlyTradingSummaryReader, "PETR", {"reference_month": _DATE}),
    (HistoricalSigmaReader, None, {}),
    (TradingHoursStocksReader, None, {}),
    (PriceReportReader, _DATE, {}),
    (WarrantiesStocksUnitsEtfsReader, None, {}),
]


@pytest.mark.parametrize(("cls_reader", "obj_first", "dict_kwargs"), _CASES)
def test_first_argument_is_positional(
    cls_reader: type, *, obj_first: object, dict_kwargs: dict[str, object]
) -> None:
    """The first argument needs no name.

    Parameters
    ----------
    cls_reader : type
        A reader of one section.
    obj_first : object
        Its first argument.
    dict_kwargs : dict[str, object]
        Its other required arguments.
    """
    assert isinstance(cls_reader(obj_first, **dict_kwargs), cls_reader)


@pytest.mark.parametrize(("cls_reader", "obj_first", "dict_kwargs"), _CASES)
def test_second_positional_argument_is_refused(
    cls_reader: type, *, obj_first: object, dict_kwargs: dict[str, object]
) -> None:
    """A second argument passed by position raises.

    Parameters
    ----------
    cls_reader : type
        A reader of one section.
    obj_first : object
        Its first argument.
    dict_kwargs : dict[str, object]
        Its other required arguments.
    """
    with pytest.raises(TypeError, match="positional argument"):
        cls_reader(obj_first, None, **dict_kwargs)


@pytest.mark.parametrize(("cls_reader", "obj_first", "dict_kwargs"), _CASES)
def test_keyword_argument_is_type_checked(
    cls_reader: type, *, obj_first: object, dict_kwargs: dict[str, object]
) -> None:
    """A keyword argument of the wrong type raises.

    Parameters
    ----------
    cls_reader : type
        A reader of one section.
    obj_first : object
        Its first argument.
    dict_kwargs : dict[str, object]
        Its other required arguments.
    """
    with pytest.raises(TypeError, match="cls_logger"):
        cls_reader(obj_first, cls_logger="not a logger", **dict_kwargs)
