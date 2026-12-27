"""Tests for the per-sub-block instruments readers and the base they share.

B3's ``IN{yymmdd}.zip`` is one download read eighteen ways: the consolidated reader spans every
instrument type on B3's published 52-column UP2DATA layout, and seventeen per-type readers each
project one ``InstrmInf`` sub-block with that block's complete field list. These tests pin the
family's invariants — every reader is a distinct projection of the same file, every mapped column
is explicitly typed, and the consolidated reader's drift-gated column set stays exactly as
published — without touching the network.

The readers' actual column mappings are reconciled against a **real** IN file (issue #143's
fixture); that reconciliation is recorded in the branch ledger, not repeated here, because a
660 MB fixture cannot live in the test suite.

``_SUB_BLOCK_READERS`` lists the seventeen per-type readers and the sub-block each projects. The
sub-block names are BVBG.028 tags confirmed present in a real IN file.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts import INSTRUMENTS_FILE
from opendata_b3.search_trading_session import (
    InstrumentsFileAdrReader,
    InstrumentsFileBtcReader,
    InstrumentsFileCshReader,
    InstrumentsFileDrvsOptnExrcReader,
    InstrumentsFileEqtyFwdReader,
    InstrumentsFileEqtyReader,
    InstrumentsFileExrcEqtsReader,
    InstrumentsFileFicReader,
    InstrumentsFileFutrCtrctsReader,
    InstrumentsFileFxdIncmNonTrdblReader,
    InstrumentsFileFxdIncmReader,
    InstrumentsFileIntlBdReader,
    InstrumentsFileNtlBdReader,
    InstrumentsFileOptnOnEqtsReader,
    InstrumentsFileOptnOnSpotAndFuturesReader,
    InstrumentsFileOtcReader,
    InstrumentsFileReader,
    InstrumentsFileStrtgyReader,
)
from opendata_b3.search_trading_session._base_instruments_file_reader import (
    _COMMON_PATHS,
    _BaseInstrumentsFileReader,
)


_DATE_REF = date(2026, 7, 29)

_SUB_BLOCK_READERS: tuple[tuple[type[_BaseInstrumentsFileReader], str, str], ...] = (
    (InstrumentsFileAdrReader, "ADRInf", "instruments_file_adr"),
    (InstrumentsFileBtcReader, "BTCInf", "instruments_file_btc"),
    (InstrumentsFileCshReader, "CshInf", "instruments_file_csh"),
    (InstrumentsFileDrvsOptnExrcReader, "DrvsOptnExrcInf", "instruments_file_drvs_optn_exrc"),
    (InstrumentsFileEqtyReader, "EqtyInf", "instruments_file_eqty"),
    (InstrumentsFileEqtyFwdReader, "EqtyFwdInf", "instruments_file_eqty_fwd"),
    (InstrumentsFileExrcEqtsReader, "ExrcEqtsInf", "instruments_file_exrc_eqts"),
    (InstrumentsFileFicReader, "FICInf", "instruments_file_fic"),
    (InstrumentsFileFutrCtrctsReader, "FutrCtrctsInf", "instruments_file_futr_ctrcts"),
    (InstrumentsFileFxdIncmReader, "FxdIncmInf", "instruments_file_fxd_incm"),
    (
        InstrumentsFileFxdIncmNonTrdblReader,
        "FxdIncmNonTrdblInf",
        "instruments_file_fxd_incm_non_trdbl",
    ),
    (InstrumentsFileIntlBdReader, "IntlBdInf", "instruments_file_intl_bd"),
    (InstrumentsFileNtlBdReader, "NtlBdInf", "instruments_file_ntl_bd"),
    (InstrumentsFileOptnOnEqtsReader, "OptnOnEqtsInf", "instruments_file_optn_on_eqts"),
    (
        InstrumentsFileOptnOnSpotAndFuturesReader,
        "OptnOnSpotAndFutrsInf",
        "instruments_file_optn_on_spot_and_futures",
    ),
    (InstrumentsFileOtcReader, "OTCInf", "instruments_file_otc"),
    (InstrumentsFileStrtgyReader, "StrtgyInf", "instruments_file_strtgy"),
)

_IDS = [cls_reader.__name__ for cls_reader, _, _ in _SUB_BLOCK_READERS]


@pytest.fixture
def cls_r_every_reader_declares_its_own_sub(
    cls_reader: type[_BaseInstrumentsFileReader],
) -> object:
    """Arrange the case below.

    Each per-type reader names the sub-block it projects and its own provenance source key.

    Parameters
    ----------
    cls_reader : type[_BaseInstrumentsFileReader]
        Input of the arrangement.

    Returns
    -------
    object
        cls_r, as arranged.
    """
    return cls_reader(_DATE_REF)


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_reader_declares_its_own_sub_block_and_source_checking_r_str_sub_block(
    cls_r_every_reader_declares_its_own_sub: object,
    *,
    str_block: str,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
) -> None:
    """Every reader declares its own sub block and source checking r str sub block."""
    cls_r = cls_r_every_reader_declares_its_own_sub

    assert cls_r.str_sub_block == str_block


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_reader_declares_its_own_sub_block_and_checking_r_str_source_key(
    cls_r_every_reader_declares_its_own_sub: object,
    *,
    str_key: str,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_block: str,
) -> None:
    """Every reader declares its own sub block and checking r str source key."""
    cls_r = cls_r_every_reader_declares_its_own_sub

    assert cls_r.str_source_key == str_key


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_reader_declares_its_own_sub_block_checking_r_cls_contract_str_source(
    cls_r_every_reader_declares_its_own_sub: object,
    *,
    str_key: str,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_block: str,
) -> None:
    """Every reader declares its own sub block checking r cls contract str source."""
    cls_r = cls_r_every_reader_declares_its_own_sub

    assert cls_r.cls_contract.str_source_key == str_key


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_reader_shares_the_one_instruments_checking_reader_date_ref_build_url(
    cls_reader: type[_BaseInstrumentsFileReader], *, str_block: str, str_key: str
) -> None:
    """Every reader shares the one instruments checking reader date ref build url."""
    assert cls_reader(_DATE_REF).build_url() == InstrumentsFileReader(_DATE_REF).build_url()


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_reader_shares_the_one_instruments_file_url_checking_in260729_zip(
    cls_reader: type[_BaseInstrumentsFileReader], *, str_block: str, str_key: str
) -> None:
    """Every reader shares the one instruments file url checking in260729 zip."""
    assert "IN260729.zip" in cls_reader(_DATE_REF).build_url()


def _only_path(cls_reader_obj: _BaseInstrumentsFileReader, *, str_col: str) -> str:
    """Return the single source path of ``str_col``; fail when it has none or several.

    Parameters
    ----------
    cls_reader_obj : _BaseInstrumentsFileReader
        Reader instance.
    str_col : str
        Column name.

    Returns
    -------
    str
        The path.
    """
    (str_path,) = cls_reader_obj.dict_paths[str_col]
    return str_path


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_common_columns_are_inherited(
    cls_reader: type[_BaseInstrumentsFileReader], *, str_block: str, str_key: str
) -> None:
    """The record-level common columns come free.

    The common block is what makes a per-type frame joinable: the report date and instrument
    identification live *outside* ``InstrmInf``, so a reader anchored on the sub-block alone
    could never reach them.
    """
    assert set(_COMMON_PATHS) <= set(cls_reader(_DATE_REF).dict_paths)


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_sub_block_paths_are_prefixed(
    cls_reader: type[_BaseInstrumentsFileReader], *, str_block: str, str_key: str
) -> None:
    """Own fields resolve beneath the sub-block, each through one path."""
    cls_r = cls_reader(_DATE_REF)
    list_paths = [_only_path(cls_r, str_col=str_col) for str_col in cls_r.dict_own_paths]

    assert all(str_path.startswith(f"InstrmInf/{str_block}/") for str_path in list_paths)


@pytest.fixture
def arranged_every_mapped_column_is_explicitly_typed(
    cls_reader: type[_BaseInstrumentsFileReader],
) -> tuple:
    """Arrange the case below.

    No column reaches a datalake on pandas' inference — dates, decimals, then text.

    The three sets must partition the mapped columns exactly: a column missing from all of them
    would be inferred, and one in two of them would be coerced twice. A self-joined column is
    mapped too — it lands in the frame like any other and must be typed like any other.

    Parameters
    ----------
    cls_reader : type[_BaseInstrumentsFileReader]
        Input of the arrangement.

    Returns
    -------
    tuple
        set_cols, set_dates, set_decimals, set_text, as arranged.
    """
    cls_r = cls_reader(_DATE_REF)
    set_cols = set(cls_r.dict_paths) | set(cls_r.dict_joins)
    set_dates = set(cls_r.list_all_date_cols)
    set_decimals = set(cls_r.list_decimal_cols)
    set_text = set(cls_r.dict_dtypes)
    return set_cols, set_dates, set_decimals, set_text


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_mapped_column_is_explicitly_typed_checking_dates(
    arranged_every_mapped_column_is_explicitly_typed: tuple,
    *,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
    str_block: str,
) -> None:
    """Every mapped column is explicitly typed checking dates."""
    set_cols, set_dates, _, _ = arranged_every_mapped_column_is_explicitly_typed

    assert set_dates <= set_cols


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_mapped_column_is_explicitly_typed_checking_decimals(
    arranged_every_mapped_column_is_explicitly_typed: tuple,
    *,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
    str_block: str,
) -> None:
    """Every mapped column is explicitly typed checking decimals."""
    set_cols, _, set_decimals, _ = arranged_every_mapped_column_is_explicitly_typed

    assert set_decimals <= set_cols


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_mapped_column_is_explicitly_typed_with_not_set_dates_set_decimals(
    arranged_every_mapped_column_is_explicitly_typed: tuple,
    *,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
    str_block: str,
) -> None:
    """Every mapped column is explicitly typed with not set dates set decimals."""
    _, set_dates, set_decimals, _ = arranged_every_mapped_column_is_explicitly_typed

    assert not (set_dates & set_decimals)


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_mapped_column_is_explicitly_typed_with_not_set_text_set_dates(
    arranged_every_mapped_column_is_explicitly_typed: tuple,
    *,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
    str_block: str,
) -> None:
    """Every mapped column is explicitly typed with not set text set dates."""
    _, set_dates, set_decimals, set_text = arranged_every_mapped_column_is_explicitly_typed

    assert not (set_text & (set_dates | set_decimals))


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_every_mapped_column_is_explicitly_checking_text_set_dates_set_decimals(
    arranged_every_mapped_column_is_explicitly_typed: tuple,
    *,
    cls_reader: type[_BaseInstrumentsFileReader],
    str_key: str,
    str_block: str,
) -> None:
    """Every mapped column is explicitly checking text set dates set decimals."""
    set_cols, set_dates, set_decimals, set_text = arranged_every_mapped_column_is_explicitly_typed

    assert set_text | set_dates | set_decimals == set_cols


@pytest.mark.parametrize(("cls_reader", "str_block", "str_key"), _SUB_BLOCK_READERS, ids=_IDS)
def test_contract_required_columns_are_all_mapped(
    cls_reader: type[_BaseInstrumentsFileReader], *, str_block: str, str_key: str
) -> None:
    """A contract cannot require a column the reader never maps — that would fail every read."""
    cls_r = cls_reader(_DATE_REF)

    set_unmapped = (
        set(cls_r.cls_contract.tuple_required) - set(cls_r.dict_paths) - set(cls_r.dict_joins)
    )

    assert not set_unmapped, f"{cls_reader.__name__} requires unmapped {sorted(set_unmapped)}"


def test_each_reader_projects_a_distinct_sub_block() -> None:
    """Two readers claiming one sub-block would be the same dataset published twice."""
    list_blocks = [str_block for _, str_block, _ in _SUB_BLOCK_READERS]

    assert len(set(list_blocks)) == len(list_blocks)


def _own_paths_of_the_family() -> pd.DataFrame:
    """Tabulate every (column, source path) pair the sub-block readers declare.

    Returns
    -------
    pd.DataFrame
        Distinct pairs, columns ``col`` and ``path``.
    """
    list_pairs = [
        pair
        for cls_reader, _, _ in _SUB_BLOCK_READERS
        for pair in cls_reader(_DATE_REF).dict_own_paths.items()
    ]
    return pd.DataFrame(list_pairs, columns=["col", "path"]).drop_duplicates()


def test_one_source_path_carries_exactly_one_column_name_across_the_family() -> None:
    """A field must not wear two names across readers of the **same** file.

    Regression for #165: ``UndrlygInstrmId/OthrId/Tp/Prtry`` shipped as ``UNDRLYG_INSTRM_ID_TP`` in
    four readers and as bare ``TP`` in a fifth, from 0.1.5 to 0.2.1. No per-reader test could see
    it — each reader is internally consistent, so the whole suite stayed green while a consumer's
    ``UNION ALL`` over the family split one field into two columns, one of them almost always null.
    The convention was written down; only an executable gate keeps it true.
    """
    df_pairs = _own_paths_of_the_family()
    df_clashes = df_pairs[df_pairs.duplicated("path", keep=False)]

    assert df_clashes.empty, f"one path, several column names:\n{df_clashes}"


def test_one_column_name_resolves_to_exactly_one_source_path() -> None:
    """The converse of #165: two different fields must not share one column name.

    ``TP`` was the worse half of that bug — it named ``UndrlygInstrmId/OthrId/Tp/Prtry`` in one
    reader, ``OptnExrcInstrmId/OthrId/Tp/Prtry`` in another and the genuine ``Tp`` leaf of
    ``IntlBdInf`` in a third. Stacking those frames silently merges three unrelated fields.

    A name is allowed to repeat across readers only when it means the *same* source path — which is
    exactly what makes the family joinable.
    """
    df_pairs = _own_paths_of_the_family()
    df_clashes = df_pairs[df_pairs.duplicated("col", keep=False)]

    assert df_clashes.empty, f"one column name, several paths:\n{df_clashes}"


@pytest.fixture
def cls_r_currency_attribute_columns_accompany_their_amount() -> object:
    """Arrange the case below.

    A monetary column mapped from an ISO-20022 amount carries its ``Ccy`` attribute.

    B3 puts the currency in an attribute of the amount element, so without the companion column
    the unit of every price is lost — the frame would say ``2.5`` with no way back to ``USD``.

    Returns
    -------
    object
        cls_r, as arranged.
    """
    return InstrumentsFileAdrReader(_DATE_REF)


def test_currency_attribute_columns_accompany_their_amount_with_ppsn_ccy(
    cls_r_currency_attribute_columns_accompany_their_amount: object,
) -> None:
    """Currency attribute columns accompany their amount with ppsn ccy."""
    cls_r = cls_r_currency_attribute_columns_accompany_their_amount

    assert cls_r.dict_own_paths["PPSN_CCY"] == "Ppsn/@Ccy"


def test_currency_attribute_columns_accompany_their_amount_naming_ppsn(
    cls_r_currency_attribute_columns_accompany_their_amount: object,
) -> None:
    """Currency attribute columns accompany their amount naming ppsn."""
    cls_r = cls_r_currency_attribute_columns_accompany_their_amount

    assert "PPSN" in cls_r.list_decimal_cols


def test_currency_attribute_columns_accompany_their_amount_with_ppsn_ccy_2(
    cls_r_currency_attribute_columns_accompany_their_amount: object,
) -> None:
    """Currency attribute columns accompany their amount with ppsn ccy 2."""
    cls_r = cls_r_currency_attribute_columns_accompany_their_amount

    assert cls_r.dict_dtypes["PPSN_CCY"] == "str"


@pytest.fixture
def cls_consolidated() -> InstrumentsFileReader:
    """Build the consolidated reader.

    Returns
    -------
    InstrumentsFileReader
        The reader.
    """
    return InstrumentsFileReader(_DATE_REF)


@pytest.fixture
def set_attr_derived(cls_consolidated: InstrumentsFileReader) -> set:
    """Collect the columns read from an XML attribute.

    Parameters
    ----------
    cls_consolidated : InstrumentsFileReader
        The reader.

    Returns
    -------
    set
        Column names.
    """
    return {
        str_col
        for str_col, tuple_paths in cls_consolidated.dict_paths.items()
        if any("/@" in str_path for str_path in tuple_paths)
    }


def test_consolidated_reader_reads_the_whole_record(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """It reads no sub-block."""
    assert cls_consolidated.str_sub_block is None


def test_consolidated_reader_takes_no_common_block_columns(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """It takes none of the base's common-block columns: an extra column would read as drift."""
    assert cls_consolidated.dict_common_paths == {}


def test_consolidated_reader_keeps_its_drift_gated_layout(
    cls_consolidated: InstrumentsFileReader, *, set_attr_derived: set
) -> None:
    """The consolidated reader stays pinned to B3's published 52-column UP2DATA layout.

    The contract-drift oracle compares this reader's mapped set against B3's declared layout.
    The pin is on the **layout-comparable** set, not on the raw column count. Columns derived from
    an XML *attribute* (``EXRC_PRIC_CCY`` from ``ExrcPric/@Ccy``) are read by the reader but
    excluded from the comparison, because a flat field layout can never declare an attribute
    (#147), so the frame legitimately carries more columns than the layout has fields. Two of the
    52 are self-joins.
    """
    int_resolved = len(cls_consolidated.dict_paths) + len(cls_consolidated.dict_joins)

    assert int_resolved - len(set_attr_derived) == 52


def test_consolidated_reader_has_currency_companions(set_attr_derived: set) -> None:
    """The attribute-derived columns exist."""
    assert set_attr_derived, "the currency companions are gone: #147 regressed"


def test_consolidated_reader_uses_its_contract(cls_consolidated: InstrumentsFileReader) -> None:
    """It validates against its own contract."""
    assert cls_consolidated.cls_contract is INSTRUMENTS_FILE


def test_consolidated_reader_has_no_instrument_description(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """``INSTRM_DESC`` is not part of the layout."""
    assert "INSTRM_DESC" not in cls_consolidated.dict_paths


@pytest.fixture
def tuple_leg_paths(cls_consolidated: InstrumentsFileReader) -> tuple:
    """Take the single side-code path of each strategy leg.

    Parameters
    ----------
    cls_consolidated : InstrumentsFileReader
        The reader.

    Returns
    -------
    tuple
        Path of leg 1, path of leg 2.
    """
    return (
        _only_path(cls_consolidated, str_col="SD_TP_CD1"),
        _only_path(cls_consolidated, str_col="SD_TP_CD2"),
    )


def test_consolidated_reader_resolves_both_strategy_legs_distinctly(
    tuple_leg_paths: tuple,
) -> None:
    """The two strategy legs must resolve independently, each to its own leg.

    Regression for the released bug (#149): both legs shared one path, which never resolved at all
    (``SdTpCd`` is a *sibling* of ``LegId``, not a child), so all four leg columns were null on
    100% of strategy records. Even corrected, a shared path would have duplicated leg 1.
    """
    str_leg1, str_leg2 = tuple_leg_paths

    assert str_leg1 != str_leg2, "both legs share a path: leg 2 would duplicate leg 1"


@pytest.mark.parametrize(("int_leg", "str_segment"), [(0, "[1]"), (1, "[2]")])
def test_consolidated_strategy_leg_is_indexed(
    tuple_leg_paths: tuple, *, int_leg: int, str_segment: str
) -> None:
    """Each leg reads its own list position."""
    assert f"StrtgyLegList{str_segment}" in tuple_leg_paths[int_leg]


def test_consolidated_strategy_side_is_not_under_the_leg_id(tuple_leg_paths: tuple) -> None:
    """``LegId`` is a sibling of the value, never its parent: that shape caused null columns."""
    assert "LegId/" not in tuple_leg_paths[0]


def test_consolidated_strategy_legs_join_on_different_ids(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """Each leg resolves its own underlying id."""
    str_fk1 = cls_consolidated.dict_joins["UNDRLYG_TCKR_SYMB1"][0]

    assert str_fk1 != cls_consolidated.dict_joins["UNDRLYG_TCKR_SYMB2"][0]


def test_consolidated_strategy_join_returns_a_ticker(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """The join brings back a ticker, not the opaque id the leg actually references."""
    assert cls_consolidated.dict_joins["UNDRLYG_TCKR_SYMB1"][2].endswith("TckrSymb")


def test_consolidated_strategy_join_matches_on_the_instrument_id(
    cls_consolidated: InstrumentsFileReader,
) -> None:
    """The join key is the record's instrument id."""
    assert cls_consolidated.dict_joins["UNDRLYG_TCKR_SYMB1"][1] == "FinInstrmId/OthrId/Id"


@pytest.fixture
def cls_strategy() -> InstrumentsFileStrtgyReader:
    """Build the per-type strategy reader.

    ``StrtgyLegList`` is ``[1..*]``: in the reconciled session 1,012 of 1,065 strategy records
    carry two legs and 53 carry one. A single un-indexed path would silently keep leg 1 and drop
    leg 2, the sibling of the #149 defect, where the leg columns were null on every row because
    ``SdTpCd`` was mapped as a *child* of ``LegId`` rather than its sibling.

    Returns
    -------
    InstrumentsFileStrtgyReader
        The reader.
    """
    return InstrumentsFileStrtgyReader(_DATE_REF)


_LEG_FIELDS = ["LEG_ID", "SD_TP_CD", "UNDRLYG_INSTRM_ID"]


@pytest.mark.parametrize("str_field", _LEG_FIELDS)
def test_per_type_strategy_reader_publishes_both_legs_independently(
    cls_strategy: InstrumentsFileStrtgyReader, *, str_field: str
) -> None:
    """``StrtgyInf`` legs repeat, so each leg gets its own columns: leg 2 must not be dropped."""
    dict_own = cls_strategy.dict_own_paths

    assert dict_own[f"{str_field}1"] != dict_own[f"{str_field}2"], (
        f"{str_field}: legs share a path, leg 2 duplicates leg 1"
    )


@pytest.mark.parametrize("str_field", _LEG_FIELDS)
@pytest.mark.parametrize("int_leg", [1, 2])
def test_per_type_strategy_leg_reads_its_list_position(
    cls_strategy: InstrumentsFileStrtgyReader, *, str_field: str, int_leg: int
) -> None:
    """Leg N reads position N of the list."""
    str_path = cls_strategy.dict_own_paths[f"{str_field}{int_leg}"]

    assert str_path.startswith(f"StrtgyLegList[{int_leg}]/")


def test_per_type_strategy_side_is_not_under_the_leg_id(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """``LegId`` is a sibling of the values, never their parent: that shape caused #149."""
    assert "LegId/" not in cls_strategy.dict_own_paths["SD_TP_CD1"]


def test_per_type_strategy_legs_join_on_different_ids(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """Each leg publishes the raw id and that id resolved to a ticker, as the consolidated does."""
    str_fk1 = cls_strategy.dict_joins["UNDRLYG_TCKR_SYMB1"][0]

    assert str_fk1 != cls_strategy.dict_joins["UNDRLYG_TCKR_SYMB2"][0]


def test_per_type_strategy_join_returns_a_ticker(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """The join brings back a ticker."""
    assert cls_strategy.dict_joins["UNDRLYG_TCKR_SYMB1"][2].endswith("TckrSymb")


def test_per_type_strategy_join_matches_on_the_instrument_id(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """The join key is the record's instrument id."""
    assert cls_strategy.dict_joins["UNDRLYG_TCKR_SYMB1"][1] == "FinInstrmId/OthrId/Id"


def test_per_type_strategy_join_path_is_record_relative(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """The join reaches outside this sub-block by design."""
    str_fk1 = cls_strategy.dict_joins["UNDRLYG_TCKR_SYMB1"][0]

    assert str_fk1.startswith("InstrmInf/StrtgyInf/StrtgyLegList[1]/")


def test_per_type_strategy_requires_leg_one(cls_strategy: InstrumentsFileStrtgyReader) -> None:
    """Only leg 1 is guaranteed, since a one-legged strategy is valid."""
    assert "SD_TP_CD1" in cls_strategy.cls_contract.tuple_required


def test_per_type_strategy_does_not_require_leg_two(
    cls_strategy: InstrumentsFileStrtgyReader,
) -> None:
    """Requiring leg 2 would reject the 53 records that legitimately have a single leg."""
    assert "SD_TP_CD2" not in cls_strategy.cls_contract.tuple_required


_BOND_READERS = [InstrumentsFileNtlBdReader, InstrumentsFileIntlBdReader]


@pytest.mark.parametrize("cls_reader", _BOND_READERS)
def test_currency_companions_accompany_every_amount_in_the_new_bond_readers(
    cls_reader: type[_BaseInstrumentsFileReader],
) -> None:
    """Each ISO-20022 amount carries its ``Ccy`` attribute: the unit is never dropped.

    B3 puts the currency in an attribute of the amount element, so a text-only read would say
    ``27.35`` with no way back to ``BRL``. Regression guard for the gap that #147 still tracks on
    the consolidated reader.
    """
    cls_r = cls_reader(_DATE_REF)

    assert all(
        cls_r.dict_own_paths[f"{str_col}_CCY"].endswith("/@Ccy")
        for str_col in cls_r.list_decimal_cols
    )


@pytest.mark.parametrize("cls_reader", _BOND_READERS)
def test_currency_companions_are_text(cls_reader: type[_BaseInstrumentsFileReader]) -> None:
    """Each currency companion is typed as text."""
    cls_r = cls_reader(_DATE_REF)

    assert all(cls_r.dict_dtypes[f"{str_col}_CCY"] == "str" for str_col in cls_r.list_decimal_cols)


@pytest.mark.parametrize(
    ("str_col", "str_path"), [("CCY", "Ccy"), ("ISSE_PRIC_CCY", "IssePric/@Ccy")]
)
def test_international_bond_keeps_both_currency_fields(str_col: str, *, str_path: str) -> None:
    """The bond's denomination and the issue price's unit are different fields, not duplicates."""
    assert InstrumentsFileIntlBdReader(_DATE_REF).dict_own_paths[str_col] == str_path


def test_base_rejects_a_reader_missing_a_required_attribute() -> None:
    """A reader that forgets its contract fails at import, not deep inside a network read."""
    with pytest.raises(NotImplementedError, match="cls_contract"):

        class _Incomplete(_BaseInstrumentsFileReader):
            str_source_key = "oops"
