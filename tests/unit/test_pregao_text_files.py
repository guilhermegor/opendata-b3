"""Unit tests for the FR, MO, AI and PG trading-session text readers.

Fixtures are excerpts of the real ``FR/MO/AI/PG261207`` files (accents, empty fields, a filled
date pair kept). The download is faked offline with the nested ZIP-in-ZIP B3 serves.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
import zipfile

import pytest
from served_downloads import serve

from opendata_b3.search_trading_session import (
    InstrumentGroupParametersReader,
    MappingOtcInstrumentGroupsReader,
    RiskFormulasReader,
    StandardizedInstrumentGroupsReader,
)


_DATE = date(2026, 12, 7)


def _patch_download(monkeypatch: pytest.MonkeyPatch, *, str_member: str, str_text: str) -> None:
    """Fake ``download_file`` with a nested archive holding ``str_member``."""
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr(str_member, str_text.encode("utf-8"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("inner.zip", buf_inner.getvalue())

    serve(monkeypatch, fn_body=lambda _url: buf_outer.getvalue())


@pytest.fixture
def arranged_risk_formulas_reads_accented_names(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: names keep their accents and the header date is broadcast.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        reader, df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_member="FormulasRisco.txt",
        str_text="01;07/12/2026\n02;0;Sem Risco\n02;7;Opção Índice\n",
    )
    reader = RiskFormulasReader(_DATE)
    df_out = reader.read()
    return reader, df_out


def test_risk_formulas_reads_accented_names_build_url_ends_in_filelist_fr261207_zip(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names build url ends in filelist fr261207 zip."""
    reader, _ = arranged_risk_formulas_reads_accented_names
    assert reader.build_url().endswith("filelist=FR261207.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("ID_DA_FORMULA_DE_RISCO", [0, 7]),
        ("NOME_DA_FORMULA_DE_RISCO", ["Sem Risco", "Opção Índice"]),
    ],
)
def test_risk_formulas_reads_accented_names_reads_each_column_as_sent(
    arranged_risk_formulas_reads_accented_names: tuple, *, str_col: str, expected: object
) -> None:
    """Risk formulas reads accented names reads each column as sent."""
    _, df_out = arranged_risk_formulas_reads_accented_names
    assert df_out[str_col].tolist() == expected


def test_risk_formulas_reads_accented_names_data_is_date(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names data is date."""
    _, df_out = arranged_risk_formulas_reads_accented_names
    assert df_out["DATA"].unique().tolist() == [_DATE]


@pytest.fixture
def arranged_mapping_otc_reads_nine_fields(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: ids are Int64, the underlying instrument id stays text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        reader, df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_member="MapeamentoGruposInstrumentosOTC.txt",
        str_text="01;07/12/2026\n02;5650;BVMF;10010099;8;123;2923;0;Ativo-objeto\n",
    )
    reader = MappingOtcInstrumentGroupsReader(_DATE)
    df_out = reader.read()
    return reader, df_out


def test_mapping_otc_reads_nine_fields_build_url_ends_in_filelist_mo261207_zip(
    arranged_mapping_otc_reads_nine_fields: tuple,
) -> None:
    """Mapping otc reads nine fields build url ends in filelist mo261207 zip."""
    reader, _ = arranged_mapping_otc_reads_nine_fields
    assert reader.build_url().endswith("filelist=MO261207.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO", ["10010099"]),
        ("ID_DO_FPR", [2923]),
        ("DESCRICAO_DO_QUALIFICADOR", ["Ativo-objeto"]),
    ],
)
def test_mapping_otc_reads_nine_fields_reads_each_column_as_sent(
    arranged_mapping_otc_reads_nine_fields: tuple, *, str_col: str, expected: object
) -> None:
    """Mapping otc reads nine fields reads each column as sent."""
    _, df_out = arranged_mapping_otc_reads_nine_fields
    assert df_out[str_col].tolist() == expected


def test_mapping_otc_rejects_wrong_width(monkeypatch: pytest.MonkeyPatch) -> None:
    """A record with another field count fails loudly."""
    _patch_download(
        monkeypatch,
        str_member="MapeamentoGruposInstrumentosOTC.txt",
        str_text="01;07/12/2026\n02;1;BVMF\n",
    )
    with pytest.raises(ValueError, match="fields"):
        MappingOtcInstrumentGroupsReader(_DATE).read()


@pytest.fixture
def arranged_standardized_groups_reads_five_fields(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: group id is Int64; the 12-digit instrument id is exact text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        reader, df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_member="AgrupamentoInstrumentosPadronizados.txt",
        str_text="01;07/12/2026\n02;5641;BVMF;10000001;8\n",
    )
    reader = StandardizedInstrumentGroupsReader(_DATE)
    df_out = reader.read()
    return reader, df_out


def test_standardized_groups_reads_five_build_url_ends_in_filelist_ai261207_zip(
    arranged_standardized_groups_reads_five_fields: tuple,
) -> None:
    """Standardized groups reads five build url ends in filelist ai261207 zip."""
    reader, _ = arranged_standardized_groups_reads_five_fields
    assert reader.build_url().endswith("filelist=AI261207.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [("ID_DO_GRUPO_DE_INSTRUMENTOS", [5641]), ("IDENTIFICACAO_DO_INSTRUMENTO", ["10000001"])],
)
def test_standardized_groups_reads_five_fields_reads_each_column_as_sent(
    arranged_standardized_groups_reads_five_fields: tuple, *, str_col: str, expected: object
) -> None:
    """Standardized groups reads five fields reads each column as sent."""
    _, df_out = arranged_standardized_groups_reads_five_fields
    assert df_out[str_col].tolist() == expected


@pytest.fixture
def arranged_group_parameters_types_dates_and_decimal(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    Bounds are read day-first, empties stay null, the liquidity limit is an exact Decimal.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        reader, df_out, as arranged.
    """
    _patch_download(
        monkeypatch,
        str_member="ParametrosGruposInstrumentos.txt",
        str_text="01;07/12/2026\n"
        "02;5641;1;Financeiros;1;;0;0;0;;;0\n"
        "02;5700;3;TítulosPúblicos;2;12.5000;1;2;3;05/06/2017;15/08/2018;1\n",
    )
    reader = InstrumentGroupParametersReader(_DATE)
    df_out = reader.read()
    return reader, df_out


def test_group_parameters_types_dates_and_build_url_ends_in_filelist_pg261207_zip(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and build url ends in filelist pg261207 zip."""
    reader, _ = arranged_group_parameters_types_dates_and_decimal
    assert reader.build_url().endswith("filelist=PG261207.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("NOME_DA_CLASSIFICACAO", ["Financeiros", "TítulosPúblicos"]),
        ("INDICADOR_MODELO_GENERICO", [0, 1]),
    ],
)
def test_group_parameters_types_dates_and_reads_each_column_as_sent(
    arranged_group_parameters_types_dates_and_decimal: tuple, *, str_col: str, expected: object
) -> None:
    """Group parameters types dates and reads each column as sent."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal
    assert df_out[str_col].tolist() == expected


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS", date(2017, 6, 5)),
        ("DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS", date(2018, 8, 15)),
        ("LIMITE_DE_LIQUIDEZ", Decimal("12.5000")),
    ],
)
def test_group_parameters_types_dates_and_reads_each_column_as_sent_by_case(
    arranged_group_parameters_types_dates_and_decimal: tuple, *, str_col: str, expected: object
) -> None:
    """Group parameters types dates and reads each column as sent by case."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal
    assert df_out[str_col].tolist()[1] == expected


def test_group_parameters_leave_an_absent_interval_start_null(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters leave an absent interval start null."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [True, False]
