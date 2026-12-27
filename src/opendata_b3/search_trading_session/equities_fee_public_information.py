"""Pesquisa por Pregão public equities fees — ``TX{yymmdd}.zip`` (BVBG.072.01 and 072.02).

One row per fee group, day-trade flag, fee type, volume tier and client category. The file is
monthly: only the month's first business day has content, and any other date raises
:class:`ValueError`. Two messages are served: ``BVBG.072.01`` (``bvmf.181.01``, seen 2023-01 to
2025-07) and ``BVBG.072.02`` (``bvmf.181.02``, seen 2025-08 to 2026-12); B3's download page still
names the file 072.01. ``MSG_DEF_IDR`` says which one a row came from.

``INFERRED_FEE_GRP_MKT_NM`` and ``INFERRED_FEE_TP_NM`` are **not in the file**. They were matched
by code against B3's public *Nova Tarifação de Equities* presentation (2025-07-01), which
describes ``bvmf.181.02`` only, so they are null on 072.01 rows and on unknown codes.
``CLNT_CTGY`` has no public code list and keeps the source code. B3's layout catalogue (v2.16) is
behind a login and was not read.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement  # noqa: S405 - build only

from opendata_b3._internal.config.contracts.search_trading_session.equities_fee_public_information import (  # noqa: E501
    EQUITIES_FEE_PUBLIC_INFORMATION,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.xml_reader import parse_xml
from opendata_b3.search_trading_session._base_fee_file_reader import _BaseFeeFileReader


_MSG_WITH_NAMES = "bvmf.181.02"
_FEE_GRP_MKT_NAMES: dict[str, str] = {
    "1": "Vista, fracionário, exercício de opções, ETF de renda fixa e leilão tipos 50 e 54",
    "2": "Opções sobre ações",
    "9": "Leilão de abertura e fechamento",
    "10": "Exercício de opção de índice",
    "12": "Blocos",
}
_FEE_TP_NAMES: dict[str, str] = {
    "1": "Taxa de negociação",
    "2": "Taxa de liquidação",
    "3": "Taxa de registro",
    "7": "CCP",
    "8": "TTA",
}
_TIER_AMOUNTS: dict[str, str] = {
    "TIER_INITL_VAL": "TierInitlVal",
    "TIER_FNL_VAL": "TierFnlVal",
    "FEE_COST_VAL": "CostInf/FeeCostVal",
}

_PATHS: dict[str, tuple[str, ...]] = {
    "MSG_DEF_IDR": ("MsgDefIdr",),
    "FEE_GRP_MKT": ("FeeGrpMkt",),
    "INFERRED_FEE_GRP_MKT_NM": ("InferredFeeGrpMktNm",),
    "DAY_TRAD_IND": ("DayTradInd",),
    "FEE_TP": ("FeeTp",),
    "INFERRED_FEE_TP_NM": ("InferredFeeTpNm",),
    "CLNT_CTGY": ("ClntCtgy",),
}
for _str_col, _str_tag in _TIER_AMOUNTS.items():
    _PATHS[_str_col] = (_str_tag,)
    _PATHS[f"{_str_col}_CCY"] = (f"{_str_tag}/@Ccy",)


@type_checker
def _local_name(cls_elem: Element) -> str:
    """Return an element's tag without its namespace.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        Any element.

    Returns
    -------
    str
        The local name.
    """
    return cls_elem.tag.rpartition("}")[2]


@type_checker
def _children(cls_elem: Element, *, str_name: str) -> list[Element]:
    """Return the direct children with a local name.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element.
    str_name : str
        Local name wanted.

    Returns
    -------
    list of xml.etree.ElementTree.Element
        The matching children, in document order.
    """
    return [cls_child for cls_child in cls_elem if _local_name(cls_child) == str_name]


@type_checker
def _child_text(cls_elem: Element, *, str_name: str) -> str | None:
    """Return the text of the first direct child with a local name.

    Parameters
    ----------
    cls_elem : xml.etree.ElementTree.Element
        The parent element.
    str_name : str
        Local name wanted.

    Returns
    -------
    str or None
        The text, or ``None`` when there is no such child.
    """
    return next((cls_child.text for cls_child in _children(cls_elem, str_name=str_name)), None)


@type_checker
def _add_text(cls_row: Element, *, str_tag: str, str_text: str | None) -> None:
    """Append a text child, unless there is no text.

    Parameters
    ----------
    cls_row : xml.etree.ElementTree.Element
        The row being built.
    str_tag : str
        Tag of the new child.
    str_text : str or None
        Its text.
    """
    if str_text is not None:
        SubElement(cls_row, str_tag).text = str_text


@type_checker
def _client_categories(cls_tier: Element, *, str_grp: str | None) -> list[str | None]:
    """Return the client categories of a tier's single price, ``[None]`` when it names none.

    Parameters
    ----------
    cls_tier : xml.etree.ElementTree.Element
        A ``TierAndCost`` element.
    str_grp : str or None
        The fee group, for the message.

    Returns
    -------
    list of str or None
        The categories.

    Raises
    ------
    ValueError
        If the tier does not hold exactly one price: a second one would be lost.
    """
    list_costs = _children(cls_tier, str_name="CostInf")
    if len(list_costs) != 1:
        raise ValueError(f"fee group {str_grp} has a tier with {len(list_costs)} prices, not one")
    list_ctgy = [
        cls_ctgy.text
        for cls_dtls in _children(list_costs[0], str_name="ClntCtgyDtls")
        for cls_ctgy in _children(cls_dtls, str_name="ClntCtgy")
    ]
    return list_ctgy or [None]


@type_checker
def _add_names(cls_row: Element, *, str_grp: str | None, str_tp: str | None) -> None:
    """Add the inferred names of a fee group and fee type.

    Parameters
    ----------
    cls_row : xml.etree.ElementTree.Element
        The row.
    str_grp : str or None
        Fee group code.
    str_tp : str or None
        Fee type code.
    """
    _add_text(
        cls_row, str_tag="InferredFeeGrpMktNm", str_text=_FEE_GRP_MKT_NAMES.get(str_grp or "")
    )
    _add_text(cls_row, str_tag="InferredFeeTpNm", str_text=_FEE_TP_NAMES.get(str_tp or ""))


@type_checker
def _flatten_tier(
    cls_rows: Element,
    *,
    cls_tier: Element,
    str_msg: str,
    str_grp: str | None,
    str_day: str | None,
) -> None:
    """Append one ``Row`` per client category of a tier.

    Parameters
    ----------
    cls_rows : xml.etree.ElementTree.Element
        The flattened root.
    cls_tier : xml.etree.ElementTree.Element
        A ``TierAndCost`` element.
    str_msg : str
        The message identifier.
    str_grp : str or None
        Fee group code.
    str_day : str or None
        Day-trade flag.
    """
    for str_ctgy in _client_categories(cls_tier, str_grp=str_grp):
        cls_row = SubElement(cls_rows, "Row")
        cls_row.extend(cls_tier)
        _add_text(cls_row, str_tag="MsgDefIdr", str_text=str_msg)
        _add_text(cls_row, str_tag="FeeGrpMkt", str_text=str_grp)
        _add_text(cls_row, str_tag="DayTradInd", str_text=str_day)
        _add_text(cls_row, str_tag="ClntCtgy", str_text=str_ctgy)
        _add_inferred(cls_row, cls_tier=cls_tier, str_msg=str_msg, str_grp=str_grp)


@type_checker
def _add_inferred(
    cls_row: Element, *, cls_tier: Element, str_msg: str, str_grp: str | None
) -> None:
    """Add the inferred names to rows of the message that they describe.

    Parameters
    ----------
    cls_row : xml.etree.ElementTree.Element
        The row.
    cls_tier : xml.etree.ElementTree.Element
        The tier it came from.
    str_msg : str
        The message identifier.
    str_grp : str or None
        Fee group code.
    """
    if str_msg == _MSG_WITH_NAMES:
        _add_names(cls_row, str_grp=str_grp, str_tp=_child_text(cls_tier, str_name="FeeTp"))


@type_checker
def _flatten_fee(
    cls_rows: Element, *, cls_fee: Element, str_msg: str, str_grp: str | None
) -> None:
    """Flatten every tier of one fee element.

    Parameters
    ----------
    cls_rows : xml.etree.ElementTree.Element
        The flattened root.
    cls_fee : xml.etree.ElementTree.Element
        A ``Fee`` element.
    str_msg : str
        The message identifier.
    str_grp : str or None
        Fee group code.
    """
    str_day = _child_text(cls_fee, str_name="DayTradInd")
    for cls_tier in _children(cls_fee, str_name="TierAndCost"):
        _flatten_tier(
            cls_rows,
            cls_tier=cls_tier,
            str_msg=str_msg,
            str_grp=str_grp,
            str_day=str_day,
        )


@type_checker
def _flatten_group(cls_rows: Element, *, cls_group: Element, str_msg: str) -> None:
    """Append one ``Row`` per tier and client category of a fee group.

    Parameters
    ----------
    cls_rows : xml.etree.ElementTree.Element
        The flattened root to append to.
    cls_group : xml.etree.ElementTree.Element
        A ``FeeInstrmInf`` (072.02) or ``FeeInf`` (072.01) element.
    str_msg : str
        The message identifier, e.g. ``bvmf.181.02``.

    Raises
    ------
    ValueError
        If a tier does not hold exactly one price: a second one would be lost.
    """
    str_grp = _child_text(cls_group, str_name="FeeGrpMkt")
    for cls_fee in _children(cls_group, str_name="Fee"):
        _flatten_fee(cls_rows, cls_fee=cls_fee, str_msg=str_msg, str_grp=str_grp)


@type_checker
def _flatten_document(cls_rows: Element, *, cls_doc: Element) -> None:
    """Flatten one fee message into the rows root.

    Parameters
    ----------
    cls_rows : xml.etree.ElementTree.Element
        The flattened root.
    cls_doc : xml.etree.ElementTree.Element
        An ``EqtsFeeInf`` or ``EqtsFeePblcInf`` element.
    """
    str_msg = cls_doc.tag.partition("}")[0].removeprefix("{urn:").removesuffix(".xsd")
    cls_rows.extend(
        cls_child for cls_child in cls_doc if _local_name(cls_child) in {"RptParams", "VldtyPrd"}
    )
    for cls_group in (c for c in cls_doc.iter() if _local_name(c) in {"FeeInstrmInf", "FeeInf"}):
        _flatten_group(cls_rows, cls_group=cls_group, str_msg=str_msg)


@type_checker
def _flatten(path_xml: Path, *, path_flat: Path) -> None:
    """Rewrite the nested fee tree as one ``Row`` element per priced combination.

    ``read_xml`` reads one record element with paths below it, while this file keeps the fee group
    and day-trade flag on **ancestors** of the price, and 072.01 lists two client categories under
    one price.

    Parameters
    ----------
    path_xml : pathlib.Path
        The source XML.
    path_flat : pathlib.Path
        Where to write the flattened XML.
    """
    cls_rows = Element("Rows")
    iter_documents = (
        cls_doc
        for cls_doc in parse_xml(path_xml).iter()
        if _local_name(cls_doc) in {"EqtsFeeInf", "EqtsFeePblcInf"}
    )
    for cls_doc in iter_documents:
        _flatten_document(cls_rows, cls_doc=cls_doc)
    ElementTree(cls_rows).write(path_flat, encoding="utf-8")


class EquitiesFeePublicInformationReader(_BaseFeeFileReader):
    """Reader for B3's monthly public equities fees (BVBG.072, ``TX{yymmdd}.zip``).

    Parameters
    ----------
    date_ref : datetime.date
        Session to read; only the first business day of a month has content.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary one.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "equities_fee_public_information"
    str_file_code = "TX"
    cls_contract = EQUITIES_FEE_PUBLIC_INFORMATION
    str_row_tag = "Row"
    dict_scalars: Mapping[str, str] = {  # noqa: RUF012 - never mutated
        "FRQCY": "RptParams/Frqcy",
        "RPT_NB": "RptParams/RptNb",
        "RPT_DT": "RptParams/RptDtAndTm/Dt",
        "VLDTY_FR_DT": "VldtyPrd/FrDt",
        "VLDTY_TO_DT": "VldtyPrd/ToDt",
    }
    dict_full_paths = _PATHS
    list_date_cols = ("RPT_DT", "VLDTY_FR_DT", "VLDTY_TO_DT")
    list_decimal_cols = tuple(_TIER_AMOUNTS)
    flatten_xml = staticmethod(_flatten)
