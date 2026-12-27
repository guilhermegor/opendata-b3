"""Unit tests for the FR, MO, AI and PG trading-session text readers.

Fixtures are excerpts of the real ``FR/MO/AI/PG261207`` files (accents, empty fields, a filled
date pair kept). The download is faked offline with the nested ZIP-in-ZIP B3 serves.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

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

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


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


def test_risk_formulas_reads_accented_names_with_reader_build_url_endswith_filelist(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names with reader build url endswith filelist."""
    reader, _ = arranged_risk_formulas_reads_accented_names

    assert reader.build_url().endswith("filelist=FR261207.zip")


def test_risk_formulas_reads_accented_names_with_the_id_da_formula_de_values(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names with the id da formula de values."""
    _, df_out = arranged_risk_formulas_reads_accented_names

    assert df_out["ID_DA_FORMULA_DE_RISCO"].tolist() == [0, 7]


def test_risk_formulas_reads_accented_names_with_the_nome_da_formula_de_values(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names with the nome da formula de values."""
    _, df_out = arranged_risk_formulas_reads_accented_names

    assert df_out["NOME_DA_FORMULA_DE_RISCO"].tolist() == ["Sem Risco", "Opção Índice"]


def test_risk_formulas_reads_accented_names_with_the_data_values(
    arranged_risk_formulas_reads_accented_names: tuple,
) -> None:
    """Risk formulas reads accented names with the data values."""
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


def test_mapping_otc_reads_nine_fields_with_reader_build_url_endswith_filelist(
    arranged_mapping_otc_reads_nine_fields: tuple,
) -> None:
    """Mapping otc reads nine fields with reader build url endswith filelist."""
    reader, _ = arranged_mapping_otc_reads_nine_fields

    assert reader.build_url().endswith("filelist=MO261207.zip")


def test_mapping_otc_reads_nine_fields_with_the_identificacao_do_instrumento_do(
    arranged_mapping_otc_reads_nine_fields: tuple,
) -> None:
    """Mapping otc reads nine fields with the identificacao do instrumento do."""
    _, df_out = arranged_mapping_otc_reads_nine_fields

    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO"].tolist() == ["10010099"]


def test_mapping_otc_reads_nine_fields_with_the_id_do_fpr_values(
    arranged_mapping_otc_reads_nine_fields: tuple,
) -> None:
    """Mapping otc reads nine fields with the id do fpr values."""
    _, df_out = arranged_mapping_otc_reads_nine_fields

    assert df_out["ID_DO_FPR"].tolist() == [2923]


def test_mapping_otc_reads_nine_fields_with_the_descricao_do_qualificador_values(
    arranged_mapping_otc_reads_nine_fields: tuple,
) -> None:
    """Mapping otc reads nine fields with the descricao do qualificador values."""
    _, df_out = arranged_mapping_otc_reads_nine_fields

    assert df_out["DESCRICAO_DO_QUALIFICADOR"].tolist() == ["Ativo-objeto"]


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


def test_standardized_groups_reads_five_with_reader_build_url_endswith_filelist(
    arranged_standardized_groups_reads_five_fields: tuple,
) -> None:
    """Standardized groups reads five with reader build url endswith filelist."""
    reader, _ = arranged_standardized_groups_reads_five_fields

    assert reader.build_url().endswith("filelist=AI261207.zip")


def test_standardized_groups_reads_five_fields_with_the_id_do_grupo_de_values(
    arranged_standardized_groups_reads_five_fields: tuple,
) -> None:
    """Standardized groups reads five fields with the id do grupo de values."""
    _, df_out = arranged_standardized_groups_reads_five_fields

    assert df_out["ID_DO_GRUPO_DE_INSTRUMENTOS"].tolist() == [5641]


def test_standardized_groups_reads_five_with_the_identificacao_do_instrumento_values(
    arranged_standardized_groups_reads_five_fields: tuple,
) -> None:
    """Standardized groups reads five with the identificacao do instrumento values."""
    _, df_out = arranged_standardized_groups_reads_five_fields

    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO"].tolist() == ["10000001"]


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


def test_group_parameters_types_dates_and_with_reader_build_url_endswith_filelist(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with reader build url endswith filelist."""
    reader, _ = arranged_group_parameters_types_dates_and_decimal

    assert reader.build_url().endswith("filelist=PG261207.zip")


def test_group_parameters_types_dates_and_with_the_nome_da_classificacao_values(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with the nome da classificacao values."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["NOME_DA_CLASSIFICACAO"].tolist() == ["Financeiros", "TítulosPúblicos"]


def test_group_parameters_types_dates_and_with_the_data_inicial_do_intervalo_values(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with the data inicial do intervalo values."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2017, 6, 5)


def test_group_parameters_types_dates_and_with_the_data_final_do_intervalo_values(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with the data final do intervalo values."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2018, 8, 15)


def test_group_parameters_types_dates_and_with_the_data_inicial_do_intervalo_values_2(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with the data inicial do intervalo values 2."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [True, False]


def test_group_parameters_types_dates_and_decimal_with_the_limite_de_liquidez_values(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and decimal with the limite de liquidez values."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["LIMITE_DE_LIQUIDEZ"].tolist()[1] == Decimal("12.5000")


def test_group_parameters_types_dates_and_with_the_indicador_modelo_generico_values(
    arranged_group_parameters_types_dates_and_decimal: tuple,
) -> None:
    """Group parameters types dates and with the indicador modelo generico values."""
    _, df_out = arranged_group_parameters_types_dates_and_decimal

    assert df_out["INDICADOR_MODELO_GENERICO"].tolist() == [0, 1]
