"""Stdlib HTML ``<table>`` extraction — no lxml, no BeautifulSoup.

B3's institutional pages (trading hours, calendars) are server-rendered static tables. A page
parser that needs a new runtime dependency for that would be a poor trade, so this reads them
with :class:`html.parser.HTMLParser`.

Two details of those tables drive the design:

- **Spanned headers.** A header of two or three levels uses ``rowspan``/``colspan``, so a row's
  cells do not line up with its position. :func:`parse_html_tables` expands every span into a
  rectangular grid, so column ``j`` of every row is the same column.
- **Footnote markers.** A cell such as ``09:00<sup>(1)</sup>`` carries a footnote marker. The
  marker is *not* part of the value, so it is split off into :attr:`HtmlCell.tuple_notes`
  instead of being left glued to the text, where it would corrupt the value.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
import re

from opendata_b3._internal.utils.typing import TypeChecker, type_checker


# A footnote marker written as plain text at the end of a cell: "18:25(2)(7)", "Contract (3)".
_TRAILING_MARKERS = re.compile(r"((?:\s*\(\d+\))+)\s*$")
_MARKER_NUMBER = re.compile(r"\d+")


@dataclass(frozen=True)
class HtmlCell(metaclass=TypeChecker):
    """One table cell: its visible text and the footnote markers attached to it.

    Attributes
    ----------
    str_text : str
        The cell text with whitespace collapsed and footnote markers removed.
    tuple_notes : tuple of str
        The footnote numbers that were attached to the cell (``("2", "7")`` for ``18:25(2)(7)``).
    """

    str_text: str
    tuple_notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class HtmlTable(metaclass=TypeChecker):
    """A table expanded to a rectangular grid, with the heading that precedes it.

    Attributes
    ----------
    str_heading : str
        Text of the last ``<h1>``/``<h2>``/``<h3>`` seen before the table (``""`` when none).
    list_rows : list of list of HtmlCell
        Every row, each spanned cell repeated in every position it covers.
    """

    str_heading: str
    list_rows: list[list[HtmlCell]]


@type_checker
def _clean(str_raw: str) -> str:
    """Collapse whitespace, including non-breaking spaces.

    Parameters
    ----------
    str_raw : str
        Raw text.

    Returns
    -------
    str
        The text with runs of whitespace reduced to one space and the ends stripped.
    """
    return " ".join(str_raw.replace("\xa0", " ").split())


@type_checker
def _build_cell(str_text: str, *, list_sup: list[str]) -> HtmlCell:
    """Split a cell's raw text into value and footnote markers.

    Parameters
    ----------
    str_text : str
        Cell text, including any ``<sup>`` content already removed by the caller.
    list_sup : list of str
        The text of the cell's ``<sup>`` elements.

    Returns
    -------
    HtmlCell
        The cleaned value and every footnote number found, ``<sup>`` ones first.
    """
    str_value = _clean(str_text)
    list_notes = [str_n for str_sup in list_sup for str_n in _MARKER_NUMBER.findall(str_sup)]
    obj_match = _TRAILING_MARKERS.search(str_value)
    if obj_match:
        list_notes.extend(_MARKER_NUMBER.findall(obj_match.group(1)))
        str_value = str_value[: obj_match.start()].strip()
    return HtmlCell(str_value, tuple(list_notes))


class _TableCollector(HTMLParser):
    """Event-driven collector of every table on a page, spans still unexpanded."""

    def __init__(self) -> None:
        """Start with no table, row, cell or heading open."""
        super().__init__(convert_charrefs=True)
        self.list_tables: list[tuple[str, list[list[tuple[HtmlCell, int, int]]]]] = []
        self._str_heading = ""
        self._bool_in_heading = False
        self._list_rows: list[list[tuple[HtmlCell, int, int]]] | None = None
        self._list_row: list[tuple[HtmlCell, int, int]] | None = None
        self._list_text: list[str] | None = None
        self._list_sup: list[str] = []
        self._int_sup_depth = 0
        self._tuple_span = (1, 1)
        self._int_depth = 0

    def handle_starttag(self, str_tag: str, list_attrs: list[tuple[str, str | None]]) -> None:  # noqa: PLR0917 -- HTMLParser's signature
        """Track headings, tables, rows and cells.

        Parameters
        ----------
        str_tag : str
            Lower-cased name of the opening tag.
        list_attrs : list of tuple
            The tag's ``(name, value)`` attribute pairs; a bare attribute has value ``None``.
        """
        dict_attrs = dict(list_attrs)
        if str_tag in {"h1", "h2", "h3"}:
            self._bool_in_heading = True
            self._str_heading = ""
        elif str_tag == "table":
            self._int_depth += 1
            if self._int_depth == 1:
                self._list_rows = []
        elif str_tag == "tr" and self._list_rows is not None:
            self._list_row = []
        elif str_tag in {"td", "th"} and self._list_row is not None:
            self._list_text = []
            self._list_sup = []
            self._int_sup_depth = 0
            self._tuple_span = (
                int(dict_attrs.get("colspan") or 1),
                int(dict_attrs.get("rowspan") or 1),
            )
        elif str_tag == "sup" and self._list_text is not None:
            self._int_sup_depth += 1
            self._list_sup.append("")
        elif str_tag == "br" and self._list_text is not None:
            self._list_text.append(" ")

    def handle_endtag(self, str_tag: str) -> None:
        """Close the cell, row, table or heading being collected.

        Parameters
        ----------
        str_tag : str
            Lower-cased name of the closing tag.
        """
        if str_tag in {"h1", "h2", "h3"}:
            self._bool_in_heading = False
        elif str_tag == "sup" and self._int_sup_depth:
            self._int_sup_depth -= 1
        elif (
            str_tag in {"td", "th"} and self._list_text is not None and self._list_row is not None
        ):
            cell = _build_cell("".join(self._list_text), list_sup=self._list_sup)
            self._list_row.append((cell, *self._tuple_span))
            self._list_text = None
        elif str_tag == "tr" and self._list_row is not None and self._list_rows is not None:
            self._list_rows.append(self._list_row)
            self._list_row = None
        elif str_tag == "table" and self._int_depth:
            self._int_depth -= 1
            if self._int_depth == 0 and self._list_rows is not None:
                self.list_tables.append((_clean(self._str_heading), self._list_rows))
                self._list_rows = None

    def handle_data(self, str_data: str) -> None:
        """Route text to the open cell (or its ``<sup>``) or to the open heading.

        Parameters
        ----------
        str_data : str
            A run of character data, with character references already converted.
        """
        if self._list_text is not None:
            if self._int_sup_depth:
                self._list_sup[-1] += str_data
            else:
                self._list_text.append(str_data)
        elif self._bool_in_heading:
            self._str_heading += str_data


@type_checker
def _expand(list_rows: list[list[tuple[HtmlCell, int, int]]]) -> list[list[HtmlCell]]:
    """Expand ``colspan``/``rowspan`` into a rectangular grid.

    Parameters
    ----------
    list_rows : list of list of tuple
        Each row as ``(cell, colspan, rowspan)`` triples in document order.

    Returns
    -------
    list of list of HtmlCell
        Rows of equal width; a spanned cell appears in every position it covers.
    """
    dict_grid: dict[tuple[int, int], HtmlCell] = {}
    for int_r, list_row in enumerate(list_rows):
        int_c = 0
        for cell, int_cs, int_rs in list_row:
            while (int_r, int_c) in dict_grid:
                int_c += 1
            for int_dr in range(int_rs):
                for int_dc in range(int_cs):
                    dict_grid[(int_r + int_dr, int_c + int_dc)] = cell
            int_c += int_cs
    int_rows = len(list_rows)
    int_cols = max((int_c for _, int_c in dict_grid), default=-1) + 1
    empty = HtmlCell("")
    return [
        [dict_grid.get((int_r, int_c), empty) for int_c in range(int_cols)]
        for int_r in range(int_rows)
    ]


@type_checker
def parse_html_tables(str_html: str) -> list[HtmlTable]:
    """Extract every top-level table of an HTML page as an expanded grid.

    Parameters
    ----------
    str_html : str
        The page source.

    Returns
    -------
    list of HtmlTable
        The tables in document order; a page without tables gives an empty list.
    """
    cls_collector = _TableCollector()
    cls_collector.feed(str_html)
    cls_collector.close()
    return [
        HtmlTable(str_heading, _expand(list_rows))
        for str_heading, list_rows in cls_collector.list_tables
    ]
