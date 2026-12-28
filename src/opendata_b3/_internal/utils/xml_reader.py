"""XML ingestion seam — a namespaced, nested XML into a typed, contract-validated DataFrame.

The XML counterpart of :mod:`tabular_reader`. B3's Pesquisa por Pregão instruments files arrive as
ISO-20022 (BVBG.028.02) XML: namespaced, one repeating *record* element per instrument, with
type-specific sub-blocks (an equity's ticker lives under ``EqtyInf``, a future's under
``FutrCtrctsInf``). :func:`read_xml` flattens that into rows given a **row anchor** (the repeating
element's local name) and, per output column, an ordered list of **alternative element paths** —
the first that resolves for a given record wins (the "ou" case B3's consolidated layout uses).
File-level scalars (e.g. the report date) are resolved once and broadcast to every row. An
optional **row filter** keeps only the records carrying a given block, so one heterogeneous file
can also be read as a per-type frame without giving up the record-level context around it.

Parsing goes through :mod:`defusedxml`, never bare :mod:`xml.etree`: the input is a **downloaded**
artifact — a trust boundary — and defusedxml neutralises the entity-expansion / external-entity
attacks that stdlib ElementTree does not defend against. Matching is **namespace-agnostic** (by
local name), so a B3 namespace-version bump does not silently break every path.

The document is **streamed**, not materialised: records are projected as they close and their
subtrees released immediately, so peak memory tracks the rows kept rather than the file's size
(#167). This matters because one 660 MB artifact is read up to eighteen ways — under the previous
whole-tree parse a two-row projection cost as much as the full file (~3.0 GB either way; now
~1.13 GB against ~1.86 GB). Two consequences shape the code below: a file-level scalar is resolved
from whichever element carries it **as that element closes**, and joins are applied only once the
stream is exhausted, since a stream cannot look ahead to a record it has not reached.

The contract + dtype tail is shared with :mod:`tabular_reader` (``find_contract_problems`` then
``apply_dtypes``), so an XML read and a tabular read cannot diverge in how they validate or type.
Bare ``pd.read_*`` / raw XML parsing is banned project-wide; this seam is the one exempt place for
XML, so every XML read funnels through a contract + dtype check.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path
import re
from xml.etree.ElementTree import (  # noqa: S405 - typing only; parsing uses defusedxml
    Element,
    ElementTree,
)

from defusedxml.ElementTree import iterparse, parse
import pandas as pd

from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.tabular_reader import (
    FileContract,
    require_contract,
)
from opendata_b3._internal.utils.typing import TypeChecker, type_checker


@type_checker
def _local_name(str_tag: str) -> str:
    """Return an element tag's local name, dropping any ``{namespace}`` prefix.

    Parameters
    ----------
    str_tag : str
        A tag as ElementTree exposes it (``"{urn:…}TckrSymb"`` for a namespaced document).

    Returns
    -------
    str
        The bare local name (``"TckrSymb"``).
    """
    return str_tag.rpartition("}")[2]


_ABSENT = Element("absent")
_RE_INDEXED = re.compile(r"^(?P<name>[^\[\]]+)\[(?P<index>\d+)\]$")


@type_checker
def _matching_children(cls_elem: Element, *, str_local: str) -> Iterator[Element]:
    """Iterate the direct children with the given local name.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element to search under.
    str_local : str
        The children's local name (namespace-agnostic).

    Returns
    -------
    collections.abc.Iterator of xml.etree.ElementTree.Element
        The matching children, lazily, in document order.
    """
    return (cls_child for cls_child in cls_elem if _local_name(cls_child.tag) == str_local)


@type_checker
def _nth_child(cls_elem: Element, *, str_local: str, int_index: int) -> Element | None:
    """Return the ``int_index``-th (1-based) direct child with the given local name, or ``None``.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element to search under.
    str_local : str
        The child's local name (namespace-agnostic).
    int_index : int
        1-based position among the siblings sharing that name.

    Returns
    -------
    xml.etree.ElementTree.Element or None
        The matching child, or ``None`` when there are fewer than ``int_index`` of them.
    """
    iter_numbered = enumerate(_matching_children(cls_elem, str_local=str_local), start=1)
    return next(
        (cls_child for int_seen, cls_child in iter_numbered if int_seen == int_index), None
    )


@type_checker
def _segment_child(cls_elem: Element, *, str_seg: str) -> Element | None:
    """Resolve one path segment — plain local name, or ``Name[n]`` for the n-th repeat.

    The index is 1-based: ``StrtgyLegList[2]`` is the second sibling of that name. Regulatory XML
    repeats a container instead of numbering it (a strategy's legs, a bond's coupons), so without
    it a repeated block is unreachable past its first occurrence.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element to search under.
    str_seg : str
        A single path segment, optionally carrying a 1-based ``[n]`` repeat index.

    Returns
    -------
    xml.etree.ElementTree.Element or None
        The matching child, or ``None`` when absent.
    """
    cls_match = _RE_INDEXED.match(str_seg)
    if cls_match is None:
        return _first_child(cls_elem, str_local=str_seg)
    return _nth_child(cls_elem, str_local=cls_match["name"], int_index=int(cls_match["index"]))


@type_checker
def _first_child(cls_elem: Element, *, str_local: str) -> Element | None:
    """Return the first direct child of ``cls_elem`` whose local name matches, or ``None``.

    The namespace is stripped inline rather than through :func:`_local_name`: this runs for every
    child of every record, and a type-checked call per child dominates the whole read.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element to search under.
    str_local : str
        The child's local name (namespace-agnostic).

    Returns
    -------
    xml.etree.ElementTree.Element or None
        The first matching child, or ``None`` when absent.
    """
    return next(
        (cls_child for cls_child in cls_elem if cls_child.tag.rpartition("}")[2] == str_local),
        None,
    )


@type_checker
def _segment_children(cls_elem: Element, *, str_seg: str) -> Element | tuple[Element, ...]:
    """Return the children one segment designates: all of them for ``*``, else at most one.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element to search under.
    str_seg : str
        A single path segment.

    Returns
    -------
    xml.etree.ElementTree.Element or tuple of xml.etree.ElementTree.Element
        The candidates the rest of the path is resolved under.
    """
    if str_seg == "*":
        return cls_elem
    cls_next = _segment_child(cls_elem, str_seg=str_seg)
    return () if cls_next is None else (cls_next,)


@type_checker
def _resolve_text(cls_elem: Element, *, str_path: str) -> str | None:
    """Resolve a ``/``-joined local-name path of direct children to its leaf text.

    A segment that matches nothing continues from an empty stand-in element, under which nothing
    resolves, so the hot path carries no extra type-checked call.

    A ``*`` segment is a **single-level wildcard**: it matches any direct child under which the
    remainder of the path resolves (first match wins). One ``InstrmInf/*/TckrSymb`` path therefore
    covers every instrument sub-block type without enumerating them — and a sub-block type B3 adds
    later is picked up automatically, since each record carries exactly one sub-block.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The element the path is relative to.
    str_path : str
        A path of local names joined by ``/`` (e.g. ``"InstrmInf/EqtyInf/TckrSymb"`` or
        ``"InstrmInf/*/TckrSymb"``). A final ``@name`` segment reads an **attribute** rather
        than element text (``"ExrcPric/@Ccy"``) — ISO-20022 carries an amount's currency as an
        attribute of the amount, so a money column's unit is otherwise unrecoverable.

    Returns
    -------
    str or None
        The stripped leaf text, or ``None`` when any segment is missing or the leaf is empty.
    """
    str_seg, _, str_rest = str_path.partition("/")
    if str_seg == "*" or str_seg.startswith("@"):
        return _resolve_special(cls_elem, str_seg=str_seg, str_rest=str_rest)
    cls_next = _segment_child(cls_elem, str_seg=str_seg)
    cls_node = _ABSENT if cls_next is None else cls_next
    return _resolve_text(cls_node, str_path=str_rest) if str_rest else _leaf_text(cls_node)


@type_checker
def _resolve_special(cls_elem: Element, *, str_seg: str, str_rest: str) -> str | None:
    """Resolve an ``@name`` attribute segment or a ``*`` wildcard segment.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The element the segment is relative to.
    str_seg : str
        ``@name`` or ``*``.
    str_rest : str
        What follows the segment.

    Returns
    -------
    str or None
        The attribute's text, or the first non-empty text found under any child.
    """
    if str_seg.startswith("@"):
        return (cls_elem.get(str_seg[1:]) or "").strip() or None
    iter_texts = (
        _resolve_text(cls_child, str_path=str_rest) if str_rest else _leaf_text(cls_child)
        for cls_child in cls_elem
    )
    return next((str_text for str_text in iter_texts if str_text is not None), None)


@type_checker
def _has_path(cls_elem: Element, *, str_path: str) -> bool:
    """Return whether ``str_path`` resolves to an existing element under ``cls_elem``.

    The existence counterpart of :func:`_resolve_text`: it answers "does this record carry this
    block?" rather than "what text does it hold?". A block that exists but whose leaves are all
    empty still counts as present — the record *is* of that type, it merely reports no values.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The element the path is relative to.
    str_path : str
        A ``/``-joined path of local names; ``*`` is a single-level wildcard.

    Returns
    -------
    bool
        ``True`` when the path resolves to an element.
    """
    str_seg, _, str_rest = str_path.partition("/")
    if str_seg.startswith("@"):
        return str_seg[1:] in cls_elem.attrib
    return any(
        not str_rest or _has_path(cls_child, str_path=str_rest)
        for cls_child in _segment_children(cls_elem, str_seg=str_seg)
    )


@type_checker
def _leaf_text(cls_elem: Element) -> str | None:
    """Return an element's stripped text, or ``None`` when it is empty.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The leaf element.

    Returns
    -------
    str or None
        The stripped text, or ``None`` when blank.
    """
    str_text = (cls_elem.text or "").strip()
    return str_text or None


@type_checker
def _scalar_from_candidate(cls_elem: Element, *, str_path: str) -> str | None:
    """Resolve a file-level scalar path against an element that matches its **first** segment.

    Unlike a row-relative path, a scalar's first segment need not be a direct child of the root
    (the report date sits several levels down), so the caller matches that first segment against
    **any** element in the document and this resolves the remainder as direct children from there.

    Splitting it this way is what lets scalars be resolved from a *stream*: the caller tests each
    element as it closes, rather than walking a fully materialised tree.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        An element whose local name equals ``str_path``'s first segment.
    str_path : str
        A ``/``-joined local-name path (e.g. ``"RptParams/RptDtAndTm/Dt"``).

    Returns
    -------
    str or None
        The stripped leaf text, or ``None`` when the remainder does not resolve.
    """
    _, _, str_rest = str_path.partition("/")
    str_text = (
        _resolve_text(cls_elem, str_path=str_rest) if str_rest else (cls_elem.text or "").strip()
    )
    return str_text or None


@type_checker
def _require_count_present(path_file: Path, *, str_declared: str | None) -> str:
    """Return the declared count, refusing a file that declares none at the requested path.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML that was read, named in the error.
    str_declared : str or None
        The declared count as the document spelled it.

    Returns
    -------
    str
        ``str_declared``.

    Raises
    ------
    ValueError
        When it is ``None``.
    """
    if str_declared is None:
        raise ValueError(f"{path_file.name}: no record count at the declared-count path")
    return str_declared


@type_checker
def _require_count_number(path_file: Path, *, str_declared: str) -> int:
    """Return the declared count as a number, refusing a non-integer declaration.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML that was read, named in the error.
    str_declared : str
        The declared count as the document spelled it.

    Returns
    -------
    int
        The count.

    Raises
    ------
    ValueError
        When it is not a number.
    """
    if not str_declared.isdigit():
        raise ValueError(
            f"{path_file.name}: declared record count {str_declared!r} is not a number"
        )
    return int(str_declared)


@type_checker
def _check_declared_count(path_file: Path, *, str_declared: str | None, int_seen: int) -> None:
    """Verify the record count the file declares against the records actually parsed.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML that was read, named in the error.
    str_declared : str or None
        The declared count as the document spelled it, or ``None`` when the path did not resolve.
    int_seen : int
        How many record elements the parse actually saw.

    Raises
    ------
    ValueError
        When the file declares no count at the requested path, declares a non-integer, or
        declares a number the parse did not match.
    """
    str_present = _require_count_present(path_file, str_declared=str_declared)
    if _require_count_number(path_file, str_declared=str_present) != int_seen:
        raise ValueError(
            f"{path_file.name}: declares {str_declared} records but holds {int_seen} — "
            "the download is incomplete"
        )


@dataclass(frozen=True)
class XmlLayout(metaclass=TypeChecker):
    """Which elements of an XML become rows and where each column comes from.

    Parameters
    ----------
    str_row_tag : str
        Local name of the repeating record element (one row per occurrence).
    dict_paths : mapping of {str: sequence of str}
        Output column → ordered alternative ``/``-joined local-name paths, relative to a record.
        The first alternative that resolves wins; an unresolved column is ``None`` for that row.
        A final ``@name`` segment reads an attribute (``"ExrcPric/@Ccy"``).
    dict_scalars : mapping of {str: str}, optional
        File-level columns → a single path resolved once against the root, broadcast to all rows.
    str_row_filter : str, optional
        A record-relative path that a record must **carry** to become a row; records where it
        does not resolve are skipped. This is how one heterogeneous file yields a per-type
        frame: B3's instruments file nests each record's fields under exactly one of 20
        ``InstrmInf`` sub-blocks, so ``"InstrmInf/ADRInf"`` keeps the ADR records alone while
        the row anchor stays on the full record — preserving the per-record report date and
        common attributes that live *outside* the sub-block. ``None`` (default) keeps every
        record. Filtering happens **before** contract validation, so a column required for this
        type is not judged against records of another type.
    dict_joins : mapping of {str: tuple of (str, str, str)}, optional
        **Self-join within the document**: column → ``(fk_path, pk_path, value_path)``. A record
        that references another record carries only an opaque identifier, while the useful value
        (a ticker) lives on the referenced record. Each record contributes
        ``pk_path → value_path`` to a lookup table; the column is then ``fk_path``'s value
        translated through it, or ``None`` when the reference does not resolve. The lookup spans
        **every** record in the file, not only the filtered rows, so a filtered per-type read can
        still resolve references into types it excluded. Joining happens after all rows are read
        and **before** contract validation and typing.
    str_declared_count_path : str, optional
        Path to a **record count the file declares about itself** — resolved like a scalar, but
        never becoming a column, because it is a claim about the artifact rather than data. When
        given, the parse counts record elements **before** ``str_row_filter`` and raises if the
        two disagree. This is the only cheap defence against a **truncated download**, which is
        invisible by construction: the parser reads the bytes that arrived, the XML is well-formed
        up to the cut, and a smaller frame comes back with no error at all. The seam never learns
        what the count is *called* — the caller passes the path, so a format that declares nothing
        simply omits the argument and a format that declares it elsewhere passes its own path,
        instead of this seam growing a branch per source. (B3's BVBG.028 declares
        ``BizGrpDtls/TtlNbOfMsg``.) ``None`` (default) verifies nothing.
    """

    str_row_tag: str
    dict_paths: Mapping[str, Sequence[str]]
    dict_scalars: Mapping[str, str] | None = None
    str_row_filter: str | None = None
    dict_joins: Mapping[str, tuple[str, str, str]] | None = None
    str_declared_count_path: str | None = None


@type_checker
def _project_row(cls_elem: Element, *, cls_layout: XmlLayout) -> dict[str, str | None]:
    """Read one record's columns; a joined column holds its raw foreign key.

    Each column takes the first of its alternative paths that resolves. The foreign key is
    translated by :class:`_XmlScan` once every record has been seen.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The record.
    cls_layout : XmlLayout
        Where each column comes from.

    Returns
    -------
    dict of {str: str or None}
        Column to text.
    """
    dict_row = {
        str_col: next(
            (
                str_val
                for str_path in seq_paths
                if (str_val := _resolve_text(cls_elem, str_path=str_path)) is not None
            ),
            None,
        )
        for str_col, seq_paths in cls_layout.dict_paths.items()
    }
    dict_row.update(
        {
            str_col: _resolve_text(cls_elem, str_path=str_fk)
            for str_col, (str_fk, _, _) in (cls_layout.dict_joins or {}).items()
        }
    )
    return dict_row


@type_checker
def _index_record(
    cls_elem: Element, *, tuple_paths: tuple[str, str], dict_lookup: dict[str, str]
) -> None:
    """Add one record's primary key to a self-join lookup, when both ends resolve.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The record.
    tuple_paths : tuple of (str, str)
        The primary-key path and the value path.
    dict_lookup : dict of {str: str}
        The lookup table to add to.
    """
    str_pk, str_value = tuple_paths
    str_key = _resolve_text(cls_elem, str_path=str_pk)
    str_val = _resolve_text(cls_elem, str_path=str_value)
    if str_key is not None and str_val is not None:
        dict_lookup[str_key] = str_val


class _XmlScan(metaclass=TypeChecker):
    """What one streaming pass over a document accumulates: rows, scalars, joins and counts.

    A scalar's first segment names the element it is resolved from; matching it as that element
    **closes** is what lets a scalar be read from a stream, and the first match wins. The declared
    record count is resolved the same way, yet stays out of the frame, since it describes the
    artifact rather than the rows. Scalars and joins are applied to the rows only at the end,
    because either may resolve after some rows have already been emitted.
    """

    def __init__(self, cls_layout: XmlLayout) -> None:
        """Start an empty scan.

        Parameters
        ----------
        cls_layout : XmlLayout
            Which elements become rows and where each column comes from.
        """
        self._cls_layout = cls_layout
        dict_joins = cls_layout.dict_joins or {}
        self._dict_lookups: dict[tuple[str, str], dict[str, str]] = {
            (str_pk, str_value): {} for _, str_pk, str_value in dict_joins.values()
        }
        self._dict_scalar_vals: dict[str, str | None] = dict.fromkeys(
            cls_layout.dict_scalars or {}
        )
        self._str_declared_count: str | None = None
        self._int_records_seen = 0
        self._list_rows: list[dict[str, str | None]] = []

    def _build_takers(self) -> dict[str, list[Callable[[Element], None]]]:
        """Map each element name that contributes something to what takes it, in order.

        Only those names cost a call while the document streams.

        Returns
        -------
        dict of {str: list of callable}
            Scalar takers first, then the declared count, then the record.
        """
        dict_takers: defaultdict[str, list[Callable[[Element], None]]] = defaultdict(list)
        for str_col, str_path in (self._cls_layout.dict_scalars or {}).items():
            fn_take = partial(self._take_scalar, str_col=str_col, str_path=str_path)
            dict_takers[str_path.partition("/")[0]].append(fn_take)
        self._add_count_taker(dict_takers)
        dict_takers[self._cls_layout.str_row_tag].append(self._take_record)
        return dict(dict_takers)

    def _add_count_taker(
        self, dict_takers: defaultdict[str, list[Callable[[Element], None]]]
    ) -> None:
        """Register the declared-count taker, when the layout names a count.

        Parameters
        ----------
        dict_takers : collections.defaultdict
            The takers being built.
        """
        str_path = self._cls_layout.str_declared_count_path
        if str_path is not None:
            dict_takers[str_path.partition("/")[0]].append(
                partial(self._take_count, str_path=str_path)
            )

    def feed(self, iter_events: Iterable[tuple[str, Element]]) -> None:
        """Hand every closed element to whatever takes it, one at a time, as the stream yields.

        The taker table lives only for this call: kept on the scan, its bound methods would make
        a reference cycle that holds every row until the cyclic garbage collector runs.

        Parameters
        ----------
        iter_events : collections.abc.Iterable of tuple of (str, xml.etree.ElementTree.Element)
            The parser's ``end`` events.
        """
        dict_takers = self._build_takers()
        iter_takings = (
            (fn_take, cls_elem)
            for _, cls_elem in iter_events
            for fn_take in dict_takers.get(_local_name(cls_elem.tag), ())
        )
        for fn_take, cls_elem in iter_takings:
            fn_take(cls_elem)

    def _take_scalar(self, cls_elem: Element, *, str_col: str, str_path: str) -> None:
        """Resolve a file-level scalar from its head element, unless it is already known.

        Parameters
        ----------
        cls_elem : xml.etree.ElementTree.Element
            The closed head element.
        str_col : str
            The scalar's column.
        str_path : str
            The scalar's path.
        """
        if self._dict_scalar_vals[str_col] is None:
            self._dict_scalar_vals[str_col] = _scalar_from_candidate(cls_elem, str_path=str_path)

    def _take_count(self, cls_elem: Element, *, str_path: str) -> None:
        """Resolve the declared record count from its head element, unless it is already known.

        Parameters
        ----------
        cls_elem : xml.etree.ElementTree.Element
            The closed head element.
        str_path : str
            The count's path.
        """
        if self._str_declared_count is None:
            self._str_declared_count = _scalar_from_candidate(cls_elem, str_path=str_path)

    def _take_record(self, cls_elem: Element) -> None:
        """Count, index and project a record element, then release its subtree.

        The record is counted before the row filter, because the file's declaration describes the
        whole file: a per-subtype read must compare against every record present. The joins are
        indexed from every record too, so a filtered read still resolves references into types it
        excluded. Clearing the subtree is what keeps memory flat; what stays behind is one empty
        element per record.

        Parameters
        ----------
        cls_elem : xml.etree.ElementTree.Element
            The record.
        """
        self._int_records_seen += 1
        for tuple_paths, dict_lookup in self._dict_lookups.items():
            _index_record(cls_elem, tuple_paths=tuple_paths, dict_lookup=dict_lookup)
        self._keep_row(cls_elem)
        cls_elem.clear()

    def _keep_row(self, cls_elem: Element) -> None:
        """Project a record into a row, unless the row filter excludes it.

        Parameters
        ----------
        cls_elem : xml.etree.ElementTree.Element
            The record.
        """
        str_filter = self._cls_layout.str_row_filter
        if str_filter is None or _has_path(cls_elem, str_path=str_filter):
            self._list_rows.append(_project_row(cls_elem, cls_layout=self._cls_layout))

    def check_declared_count(self, path_file: Path) -> None:
        """Verify the declared record count, when the layout names one.

        Checked before anything is validated, because a truncated file's rows are each
        individually valid: every later gate would pass on data merely missing its tail.

        Parameters
        ----------
        path_file : pathlib.Path
            The XML that was read.
        """
        if self._cls_layout.str_declared_count_path is not None:
            _check_declared_count(
                path_file, str_declared=self._str_declared_count, int_seen=self._int_records_seen
            )

    def complete_rows(self) -> list[dict[str, str | None]]:
        """Add the file-level scalars and translate the joined columns of every row.

        Returns
        -------
        list of dict
            The rows.
        """
        for dict_row in self._list_rows:
            self._complete_row(dict_row)
        return self._list_rows

    def _complete_row(self, dict_row: dict[str, str | None]) -> None:
        """Add the scalars to one row and translate its foreign keys.

        Parameters
        ----------
        dict_row : dict of {str: str or None}
            The row, updated in place.
        """
        dict_row.update(self._dict_scalar_vals)
        dict_row.update(
            {
                str_col: self._translate(dict_row[str_col], tuple_paths=(str_pk, str_value))
                for str_col, (_, str_pk, str_value) in (self._cls_layout.dict_joins or {}).items()
            }
        )

    def _translate(self, str_key: str | None, *, tuple_paths: tuple[str, str]) -> str | None:
        """Translate a foreign key through a lookup table.

        Parameters
        ----------
        str_key : str or None
            The raw key.
        tuple_paths : tuple of (str, str)
            The lookup's primary-key and value paths.

        Returns
        -------
        str or None
            The referenced value, or ``None`` when the reference does not resolve.
        """
        return None if str_key is None else self._dict_lookups[tuple_paths].get(str_key)


@type_checker
def _scan_xml(path_file: Path, *, cls_layout: XmlLayout) -> _XmlScan:
    """Stream a document once, feeding every closed element to a fresh scan.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML file.
    cls_layout : XmlLayout
        Which elements become rows and where each column comes from.

    Returns
    -------
    _XmlScan
        What the pass accumulated.
    """
    cls_scan = _XmlScan(cls_layout)
    cls_scan.feed(iterparse(str(path_file), events=("end",)))
    return cls_scan


@type_checker
def parse_xml(path_file: Path) -> ElementTree:
    """Parse a whole XML document with the hardened parser, for a reader that rewrites it.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML file.

    Returns
    -------
    xml.etree.ElementTree.ElementTree
        The parsed tree.
    """
    return parse(str(path_file))


@type_checker
def read_xml(
    path_file: Path,
    *,
    cls_layout: XmlLayout,
    dict_dtypes: dict[str, str],
    cls_contract: FileContract,
    list_date_cols: Sequence[str] | None = None,
    list_decimal_cols: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Flatten a namespaced XML into a typed, contract-validated DataFrame.

    Each element whose local name equals ``str_row_tag`` becomes one row. For each output column,
    the alternative paths in ``dict_paths`` are tried in order and the first that resolves (as a
    path relative to the record) supplies the value; file-level scalars in ``dict_scalars`` resolve
    once against the root and broadcast to every row. The frame is read entirely as text, then the
    shared tail validates it against ``cls_contract`` (raising :class:`ContractError`) and coerces
    types via :func:`utils.dtypes.apply_dtypes` — never pandas' inference.

    Parameters
    ----------
    path_file : pathlib.Path
        The XML file to read.
    cls_layout : XmlLayout
        Which elements become rows and where each column comes from.
    dict_dtypes : dict of {str: str}
        Column→dtype mapping enforced via :func:`utils.dtypes.apply_dtypes`.
    cls_contract : FileContract
        The contract the flattened frame must satisfy (required columns must be mapped).
    list_date_cols : sequence of str, optional
        Columns coerced to ``datetime.date``.
    list_decimal_cols : sequence of str, optional
        Columns coerced to exact :class:`decimal.Decimal` — money and any value whose fractional
        part carries meaning, never a binary float.

    Returns
    -------
    pd.DataFrame
        The flattened rows with the declared types applied.

    Raises
    ------
    ContractError
        When the flattened frame violates ``cls_contract``.
    ValueError
        When ``str_declared_count_path`` is given and the file declares no count there, declares a
        non-numeric one, or declares a number the parse did not match.
    """
    cls_scan = _scan_xml(path_file, cls_layout=cls_layout)
    cls_scan.check_declared_count(path_file)
    list_rows = cls_scan.complete_rows()

    list_cols = (
        list(cls_layout.dict_scalars or {})
        + list(cls_layout.dict_paths)
        + list(cls_layout.dict_joins or {})
    )
    df_raw = pd.DataFrame(list_rows, columns=list_cols, dtype="object")

    require_contract(df_raw, cls_contract=cls_contract)
    return apply_dtypes(
        df_raw,
        dict_dtypes=dict_dtypes,
        list_date_cols=list_date_cols,
        list_decimal_cols=list_decimal_cols,
    )
