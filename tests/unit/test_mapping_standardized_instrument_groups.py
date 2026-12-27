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


def test_read_types_every_column_and_keeps_undocumented_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Codes stay exact, bounds parse day-first, the two extra fields are read raw."""
    _patch_download(monkeypatch, str_text=_TEXT)
    df_out = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)
    assert df_out["DATA"].unique().tolist() == [date(2026, 12, 4)]
    assert df_out["ID_DO_GRUPO_DE_INSTRUMENTOS"].tolist() == [3524, 9665, 26889, 27025]
    assert df_out["DESCRICAO_DO_QUALIFICADOR"].tolist()[2] == "Taxa de Juros"
    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2017, 4, 17)
    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[3] == date(2017, 6, 5)
    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist()[1] == date(2018, 8, 15)
    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].isna().tolist() == [
        True,
        False,
        True,
        True,
    ]
    assert df_out["INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO"].tolist() == [0, 0, 0, 1]
    assert df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].tolist() == [0, 0, 2, 1]
    assert df_out["INFERIDO_ID_CONJUNTO_FPR"].tolist() == [0, 0, 1, 0]
    assert str(df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].dtype) == "Int64"


def test_ambiguous_first_bound_is_read_day_first(monkeypatch: pytest.MonkeyPatch) -> None:
    """``05/06/2017`` as the first non-empty bound must read 5 June, not May 6.

    pandas infers the format of a date column from its first non-empty value, so an ambiguous
    first value is the case that would silently flip every bound to month-first.
    """
    _patch_download(
        monkeypatch,
        str_text="01;04/12/2026\n02;1;90;1;8;Valor a Vista;05/06/2017;07/08/2018;0;0;0\n",
    )
    df_out = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()

    assert df_out["DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist() == [date(2017, 6, 5)]
    assert df_out["DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS"].tolist() == [date(2018, 8, 7)]


def test_url_uses_two_digit_year_date() -> None:
    """The download URL names the file MP<yymmdd>."""
    str_url = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).build_url()
    assert str_url.endswith("filelist=MP261204.zip")


def test_nine_field_record_reads_with_null_undocumented_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A pre-2026 9-field file reads, with both INFERIDO_* columns null and the same columns."""
    _patch_download(
        monkeypatch,
        str_text="01;01/12/2025\n02;3524;90;1544;8;Valor a Vista;;;0\n"
        "02;9665;8;2934;0;Ativo-objeto;17/04/2017;15/08/2018;1\n",
    )
    df_out = MappingStandardizedInstrumentGroupsReader(date(2025, 12, 1)).read()

    assert list(df_out.columns)[:12] == list(MAPPING_STANDARDIZED_INSTRUMENT_GROUPS.tuple_required)
    assert df_out["DATA"].unique().tolist() == [date(2025, 12, 1)]
    assert df_out["INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO"].tolist() == [0, 1]
    assert df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].isna().all()
    assert df_out["INFERIDO_ID_CONJUNTO_FPR"].isna().all()
    assert str(df_out["INFERIDO_CLASSE_TRATAMENTO_FPR"].dtype) == "Int64"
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
