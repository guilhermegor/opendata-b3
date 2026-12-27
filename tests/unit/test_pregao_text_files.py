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


def test_risk_formulas_reads_accented_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """Names keep their accents and the header date is broadcast."""
    _patch_download(
        monkeypatch,
        str_member="FormulasRisco.txt",
        str_text="01;07/12/2026\n02;0;Sem Risco\n02;7;Opção Índice\n",
    )
    reader = RiskFormulasReader(_DATE)
    df_out = reader.read()

    assert reader.build_url().endswith("filelist=FR261207.zip")
    assert df_out["ID_DA_FORMULA_DE_RISCO"].tolist() == [0, 7]
    assert df_out["NOME_DA_FORMULA_DE_RISCO"].tolist() == ["Sem Risco", "Opção Índice"]
    assert df_out["DATA"].unique().tolist() == [_DATE]


def test_mapping_otc_reads_nine_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ids are Int64, the underlying instrument id stays text."""
    _patch_download(
        monkeypatch,
        str_member="MapeamentoGruposInstrumentosOTC.txt",
        str_text="01;07/12/2026\n02;5650;BVMF;10010099;8;123;2923;0;Ativo-objeto\n",
    )
    reader = MappingOtcInstrumentGroupsReader(_DATE)
    df_out = reader.read()

    assert reader.build_url().endswith("filelist=MO261207.zip")
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO_DO_ATIVO_OBJETO"].tolist() == ["10010099"]
    assert df_out["ID_DO_FPR"].tolist() == [2923]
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


def test_standardized_groups_reads_five_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """Group id is Int64; the 12-digit instrument id is exact text."""
    _patch_download(
        monkeypatch,
        str_member="AgrupamentoInstrumentosPadronizados.txt",
        str_text="01;07/12/2026\n02;5641;BVMF;10000001;8\n",
    )
    reader = StandardizedInstrumentGroupsReader(_DATE)
    df_out = reader.read()

    assert reader.build_url().endswith("filelist=AI261207.zip")
    assert df_out["ID_DO_GRUPO_DE_INSTRUMENTOS"].tolist() == [5641]
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO"].tolist() == ["10000001"]


def test_group_parameters_types_dates_and_decimal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Bounds are read day-first, empties stay null, the liquidity limit is an exact Decimal."""
    _patch_download(
        monkeypatch,
        str_member="ParametrosGruposInstrumentos.txt",
        str_text="01;07/12/2026\n"
        "02;5641;1;Financeiros;1;;0;0;0;;;0\n"
        "02;5700;3;TítulosPúblicos;2;12.5000;1;2;3;05/06/2017;15/08/2018;1\n",
    )
    reader = InstrumentGroupParametersReader(_DATE)
    df_out = reader.read()

    assert reader.build_url().endswith("filelist=PG261207.zip")
    assert df_out["NOME_DA_CLASSIFICACAO"].tolist() == ["Financeiros", "TítulosPúblicos"]
    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2017, 6, 5)
    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2018, 8, 15)
    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [True, False]
    assert df_out["LIMITE_DE_LIQUIDEZ"].tolist()[1] == Decimal("12.5000")
    assert df_out["INDICADOR_MODELO_GENERICO"].tolist() == [0, 1]
