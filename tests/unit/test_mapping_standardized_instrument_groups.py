"""Unit tests for the standardized instrument groups mapping reader.

The fixture is an excerpt of the real ``MP261204`` file (11 fields; the two last ones are not in
B3's layout document and are named INFERIDO_*). The download is faked offline with the nested
ZIP-in-ZIP B3 serves; the pre-2026 9-field layout has its own test.
"""

from __future__ import annotations

from datetime import date
import io
import zipfile

import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3._internal.config.contracts import MAPPING_STANDARDIZED_INSTRUMENT_GROUPS
from opendata_b3.search_trading_session.mapping_standardized_instrument_groups import (
    MappingStandardizedInstrumentGroupsReader,
)


_MEMBER = "MapeamentoGruposInstrumentosPadronizados.txt"
_TEXT = (
    "01;04/12/2026\n"
    "02;3524;90;1544;8;Valor a Vista;;;0;0;0\n"
    "02;9665;8;2934;0;Ativo-objeto;17/04/2017;15/08/2018;0;0;0\n"
    "02;26889;61;2962;1;Taxa de Juros;;;0;2;1\n"
    "02;27025;90;8832;8;Valor a Vista;05/06/2017;;1;1;0\n"
)


def _nested_zip(str_text: str) -> bytes:
    """Build ``outer.zip`` holding ``MP261204.zip`` holding the ``.txt``.

    Parameters
    ----------
    str_text : str
        Content of the ``.txt`` member.

    Returns
    -------
    bytes
        The outer archive.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr(_MEMBER, str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("MP261204.zip", buf_inner.getvalue())
    return buf_outer.getvalue()


def _patch_download(monkeypatch: pytest.MonkeyPatch, *, str_text: str) -> None:
    """Make ``download_file`` write the nested archive instead of hitting the network.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    str_text : str
        Content of the ``.txt`` the fake archive carries.
    """
    serve(monkeypatch, fn_body=lambda _url: _nested_zip(str_text))


@pytest.fixture
def df_out_read_types_every_column_and_keeps(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Codes stay exact, bounds parse day-first, the two extra fields are read raw.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch_download(monkeypatch, str_text=_TEXT)
    return MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()


def test_read_orders_the_contract_columns_first(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read orders the contract columns first."""
    df_out = df_out_read_types_every_column_and_keeps

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)


def test_read_types_every_column_and_keeps_undocumented_fields_data_is_2026_12_04(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps undocumented fields data is 2026 12 04."""
    df_out = df_out_read_types_every_column_and_keeps
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("ID_DO_GRUPO_DE_INSTRUMENTOS", [3524, 9665, 26889, 27025]),
        ("INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO", [0, 0, 0, 1]),
        ("INFERIDO_CLASSE_TRATAMENTO_FPR", [0, 0, 2, 1]),
        ("INFERIDO_ID_CONJUNTO_FPR", [0, 0, 1, 0]),
    ],
)
def test_read_types_every_column_and_keeps_reads_each_column_as_sent(
    df_out_read_types_every_column_and_keeps: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Read types every column and keeps reads each column as sent."""
    df_out = df_out_read_types_every_column_and_keeps
    assert df_out[str_col].tolist() == expected


def test_read_types_every_column_and_keeps_descricao_do_qualificador_is_taxa_de_juros(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps descricao do qualificador is taxa de juros."""
    df_out = df_out_read_types_every_column_and_keeps
    assert df_out["DESCRICAO_DO_QUALIFICADOR"].tolist()[2] == "Taxa de Juros"


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS", date(2017, 4, 17)),
        ("DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS", date(2018, 8, 15)),
    ],
)
def test_read_types_every_column_and_keeps_reads_each_column_as_sent_by_case(
    df_out_read_types_every_column_and_keeps: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Read types every column and keeps reads each column as sent by case."""
    df_out = df_out_read_types_every_column_and_keeps
    assert df_out[str_col].tolist()[1] == expected


def test_read_types_the_interval_start_date(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types the interval start date."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[3] == date(2017, 6, 5)


def test_read_leaves_the_missing_interval_end_dates_null(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read leaves the missing interval end dates null."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [
        True,
        False,
        True,
        True,
    ]


def test_read_types_every_column_and_keeps_inferido_classe_tratamento_fpr_is_typed_int64(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps inferido classe tratamento fpr is typed int64."""
    df_out = df_out_read_types_every_column_and_keeps
    assert str(df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].dtype) == "Int64"


@pytest.fixture
def df_out_ambiguous_first_bound_is_read_day(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: ``05/06/2017`` as the first non-empty bound must read 5 June, not May 6.

    pandas infers the format of a date column from its first non-empty value, so an ambiguous
    first value is the case that would silently flip every bound to month-first.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_text="01;04/12/2026\n02;1;90;1;8;Valor a Vista;05/06/2017;07/08/2018;0;0;0\n",
    )
    return MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS", [date(2017, 6, 5)]),
        ("DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS", [date(2018, 8, 7)]),
    ],
)
def test_ambiguous_first_bound_is_read_day_reads_each_column_as_sent(
    df_out_ambiguous_first_bound_is_read_day: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Ambiguous first bound is read day reads each column as sent."""
    df_out = df_out_ambiguous_first_bound_is_read_day
    assert df_out[str_col].tolist() == expected


def test_url_uses_two_digit_year_date() -> None:
    """The download URL names the file MP<yymmdd>."""
    str_url = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).build_url()
    assert str_url.endswith("filelist=MP261204.zip")


@pytest.fixture
def df_out_nine_field_record_reads_with_null(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A pre-2026 9-field file reads, with both INFERIDO_* columns null and the same columns.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_text="01;01/12/2025\n02;3524;90;1544;8;Valor a Vista;;;0\n"
        "02;9665;8;2934;0;Ativo-objeto;17/04/2017;15/08/2018;1\n",
    )
    return MappingStandardizedInstrumentGroupsReader(date(2025, 12, 1)).read()


def test_a_nine_field_record_keeps_the_contract_columns_first(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """A nine field record keeps the contract columns first."""
    df_out = df_out_nine_field_record_reads_with_null

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)


def test_nine_field_record_reads_with_null_undocumented_fields_data_is_2025_12_01(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null undocumented fields data is 2025 12 01."""
    df_out = df_out_nine_field_record_reads_with_null
    assert df_out["DATA"].unique().tolist() == [date(2025, 12, 1)]


def test_nine_field_records_keep_both_model_indicators(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field records keep both model indicators."""
    df_out = df_out_nine_field_record_reads_with_null
    assert df_out["INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO"].tolist() == [0, 1]


@pytest.mark.parametrize("str_col", ["INFERIDO_CLASSE_TRATAMENTO_FPR", "INFERIDO_ID_CONJUNTO_FPR"])
def test_nine_field_record_reads_with_null_leaves_the_values_missing(
    df_out_nine_field_record_reads_with_null: pd.DataFrame, *, str_col: str
) -> None:
    """Nine field record reads with null leaves the values missing."""
    df_out = df_out_nine_field_record_reads_with_null
    assert df_out[str_col].isna().all()


def test_nine_field_record_reads_inferido_classe_tratamento_fpr_is_typed_int64(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads inferido classe tratamento fpr is typed int64."""
    df_out = df_out_nine_field_record_reads_with_null
    assert str(df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].dtype) == "Int64"


def test_read_data_final_do_intervalo_de_vencimentos_is_2018_08_15(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Read data final do intervalo de vencimentos is 2018 08 15."""
    df_out = df_out_nine_field_record_reads_with_null
    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2018, 8, 15)


@pytest.mark.parametrize(
    "str_text",
    [
        "01;04/12/2026\n02;3524;90;1544;8;Valor a Vista;;\n",
        "01;04/12/2026\n02;3524;90;1544;8;Valor a Vista;;;0;0\n",
        "01;04/12/2026\n02;3524;90;1544;8;Valor a Vista;;;0;0;0;0\n",
        "01;04/12/2026\n03;3524;90;1544;8;Valor a Vista;;;0;0;0\n",
        "01;04/12/2026\n03;3524;90;1544;8;Valor a Vista;;;0\n",
        "",
    ],
)
def test_other_widths_or_malformed_file_raises(
    monkeypatch: pytest.MonkeyPatch, *, str_text: str
) -> None:
    """Only 9 or 11 fields read; 8, 10, 12, a foreign record type or no header fail loudly."""
    _patch_download(monkeypatch, str_text=str_text)
    with pytest.raises(
        ValueError, match=r"first line is not a 01 header|expected a 02 record with 11 fields"
    ):
        MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()
