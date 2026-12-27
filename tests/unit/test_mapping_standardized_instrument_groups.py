"""Unit tests for the standardized instrument groups mapping reader.

The fixture is an excerpt of the real ``MP261204`` file (11 fields; the two last ones are not in
B3's layout document and are named INFERIDO_*). The download is faked offline with the nested
ZIP-in-ZIP B3 serves; the pre-2026 9-field layout has its own test.
"""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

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

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(_nested_zip(str_text))
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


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


def test_read_types_every_column_and_keeps_checking_list_df_out_columns_12(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps checking list df out columns 12."""
    df_out = df_out_read_types_every_column_and_keeps

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)


def test_read_types_every_column_and_keeps_undocumented_fields_with_the_data_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps undocumented fields with the data values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]


def test_read_types_every_column_and_keeps_with_the_id_do_grupo_de_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the id do grupo de values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["ID_DO_GRUPO_DE_INSTRUMENTOS"].tolist() == [3524, 9665, 26889, 27025]


def test_read_types_every_column_and_keeps_with_the_descricao_do_qualificador_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the descricao do qualificador values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DESCRICAO_DO_QUALIFICADOR"].tolist()[2] == "Taxa de Juros"


def test_read_types_every_column_and_keeps_with_the_data_inicial_do_intervalo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the data inicial do intervalo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2017, 4, 17)


def test_read_types_every_column_and_keeps_with_the_data_inicial_do_intervalo_values_2(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the data inicial do intervalo values 2."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[3] == date(2017, 6, 5)


def test_read_types_every_column_and_keeps_with_the_data_final_do_intervalo_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the data final do intervalo values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2018, 8, 15)


def test_read_types_every_column_and_keeps_with_the_data_final_do_intervalo_values_2(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the data final do intervalo values 2."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [
        True,
        False,
        True,
        True,
    ]


def test_read_types_every_column_and_with_the_indicador_fpr_independente_modelo(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and with the indicador fpr independente modelo."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO"].tolist() == [0, 0, 0, 1]


def test_read_types_every_column_and_with_the_inferido_classe_tratamento_fpr_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and with the inferido classe tratamento fpr values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].tolist() == [0, 0, 2, 1]


def test_read_types_every_column_and_keeps_with_the_inferido_id_conjunto_fpr_values(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps with the inferido id conjunto fpr values."""
    df_out = df_out_read_types_every_column_and_keeps

    assert df_out["INFERIDO_ID_CONJUNTO_FPR"].tolist() == [0, 0, 1, 0]


def test_read_types_every_column_and_keeps_typing_inferido_classe_tratamento_fpr(
    df_out_read_types_every_column_and_keeps: pd.DataFrame,
) -> None:
    """Read types every column and keeps typing inferido classe tratamento fpr."""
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


def test_ambiguous_first_bound_is_read_day_with_the_data_inicial_do_intervalo_values(
    df_out_ambiguous_first_bound_is_read_day: pd.DataFrame,
) -> None:
    """Ambiguous first bound is read day with the data inicial do intervalo values."""
    df_out = df_out_ambiguous_first_bound_is_read_day

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist() == [date(2017, 6, 5)]


def test_ambiguous_first_bound_is_read_day_with_the_data_final_do_intervalo_values(
    df_out_ambiguous_first_bound_is_read_day: pd.DataFrame,
) -> None:
    """Ambiguous first bound is read day with the data final do intervalo values."""
    df_out = df_out_ambiguous_first_bound_is_read_day

    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist() == [date(2018, 8, 7)]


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


def test_nine_field_record_reads_with_null_checking_list_df_out_columns_12(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null checking list df out columns 12."""
    df_out = df_out_nine_field_record_reads_with_null

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)


def test_nine_field_record_reads_with_null_undocumented_fields_with_the_data_values(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null undocumented fields with the data values."""
    df_out = df_out_nine_field_record_reads_with_null

    assert df_out["DATA"].unique().tolist() == [date(2025, 12, 1)]


def test_nine_field_record_reads_with_with_the_indicador_fpr_independente_modelo(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with with the indicador fpr independente modelo."""
    df_out = df_out_nine_field_record_reads_with_null

    assert df_out["INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO"].tolist() == [0, 1]


def test_nine_field_record_reads_with_null_with_inferido_classe_tratamento_fpr(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null with inferido classe tratamento fpr."""
    df_out = df_out_nine_field_record_reads_with_null

    assert df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].isna().all()


def test_nine_field_record_reads_with_null_with_inferido_id_conjunto_fpr(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null with inferido id conjunto fpr."""
    df_out = df_out_nine_field_record_reads_with_null

    assert df_out["INFERIDO_ID_CONJUNTO_FPR"].isna().all()


def test_nine_field_record_reads_with_null_typing_inferido_classe_tratamento_fpr(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null typing inferido classe tratamento fpr."""
    df_out = df_out_nine_field_record_reads_with_null

    assert str(df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].dtype) == "Int64"


def test_nine_field_record_reads_with_null_with_the_data_final_do_intervalo_values(
    df_out_nine_field_record_reads_with_null: pd.DataFrame,
) -> None:
    """Nine field record reads with null with the data final do intervalo values."""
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
