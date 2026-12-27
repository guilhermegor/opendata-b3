"""Unit tests for the debenture register reader.

``Debentures.csv`` is six whole lines of the live export of 2026-12-26 with its header, bytes
untouched (cp1252, CRLF, one blank line at the end); ``header.csv`` was written by
``bin/pin_contract_oracle.py`` from the whole file. The server sends the CSV in base64, so the
tests encode it the same way.
"""

from __future__ import annotations

import base64
import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.market_files.debentures_characteristics import (
    DEBENTURES_CHARACTERISTICS,
)
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_files import DebenturesCharacteristicsReader


_FIXTURES = Path(__file__).parents[1] / "fixtures" / "debentures_characteristics"
_CSV = (_FIXTURES / "Debentures.csv").read_bytes()


def _body(bytes_csv: bytes) -> bytes:
    return base64.b64encode(bytes_csv)


def _edit_row(int_line: int, *, bytes_old: bytes, bytes_new: bytes) -> bytes:
    list_lines = _CSV.split(b"\r\n")
    list_lines[int_line] = list_lines[int_line].replace(bytes_old, bytes_new, 1)
    return _body(b"\r\n".join(list_lines))


def test_read_returns_every_fixture_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert len(df_out) == 6


def test_read_puts_the_contract_columns_first_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert list(df_out.columns[:11]) == list(DEBENTURES_CHARACTERISTICS.tuple_required)


def test_read_stamps_the_update_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert "updated_at" in df_out.columns


def test_read_keeps_the_issue_volume_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["ENEY12", "VOLUME_EMISSAO"] == Decimal("255000000.00")


def test_read_parses_the_issue_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["ENEY12", "DATA_DE_EMISSAO"] == datetime.date(2026, 10, 15)


def test_read_keeps_a_year_9999_maturity(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["TCTB12", "DATA_DE_VENCIMENTO"] == datetime.date(9999, 1, 1)


def test_read_keeps_the_leading_zeros_of_the_issue_number(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["TCTB12", "N_DA_EMISSAO"] == "0002"


def test_read_keeps_an_accented_series(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["ENEY12", "N_DA_SERIE"] == "ÚNICA"


def test_read_keeps_the_remuneration_text_as_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out.loc["EN2W22", "REMUNERACAO"] == " 100% DI +6,50%"


def test_read_keeps_one_missing_isin(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out["ISIN"].isna().sum() == 1


def test_read_keeps_one_missing_trustee(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` decodes the base64 body and types money, dates and text."""

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.write_bytes(_body(_CSV))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = DebenturesCharacteristicsReader().read().set_index("CODIGO", drop=False)
    assert df_out["AGENTE_FIDUCIARIO"].isna().sum() == 1


def test_contract_matches_the_pinned_header() -> None:
    """The contract's names derive from the header pinned from the real file."""
    bytes_header = (_FIXTURES / "header.csv").read_text(encoding="utf-8").encode("cp1252")
    list_names, _ = DebenturesCharacteristicsReader._split_csv(
        _body(bytes_header.rstrip() + b"\r\n" + b";" * 10 + b"\r\n\r\n")
    )
    assert tuple(list_names) == DEBENTURES_CHARACTERISTICS.tuple_required


def test_rows_closed_by_a_separator_are_accepted() -> None:
    """The issue's sample ends every line in ``;``; the live rows do not. Both read."""
    bytes_csv = _CSV.rstrip(b"\r\n").replace(b"\r\n", b";\r\n").replace(b";;\r\n", b";\r\n", 1)
    df_out = DebenturesCharacteristicsReader._to_frame(_body(bytes_csv + b";\r\n\r\n"))
    assert len(df_out) == 6


def test_added_column_flows_through_as_text() -> None:
    """A column B3 adds does not break the read."""
    list_lines = _CSV.rstrip(b"\r\n").split(b"\r\n")
    list_new = [list_lines[0] + b"Nova Coluna;"] + [line + b";007" for line in list_lines[1:]]
    df_out = DebenturesCharacteristicsReader._to_frame(_body(b"\r\n".join(list_new) + b"\r\n\r\n"))
    assert df_out["NOVA_COLUNA"].tolist() == ["007"] * 6


@pytest.mark.parametrize(
    ("bytes_body", "str_match"),
    [
        (b"<html>blocked</html>", "not base64"),
        (_body(_CSV.split(b"\r\n")[0] + b"\r\n\r\n"), "no data row"),
        (_body(_CSV[: _CSV.index(b"\r\n", 600) + 2]), "truncated download"),
        (_body(_CSV[:-6]), "truncated download"),
        (_edit_row(2, bytes_old=b";IPCA", bytes_new=b""), "line 3 has 10 fields, not 11"),
        (_edit_row(2, bytes_old=b";IPCA", bytes_new=b";IPCA;x"), "line 3 has 12 fields, not 11"),
        (_body(_CSV.replace(b"\r\n\r\n", b";\r\n\r\n")), "line 7 has 12 fields, not 11"),
        (_body(_CSV.replace(b"\r\n", b"\r\n\r\n", 1)), "line 2 has 1 fields"),
        (_edit_row(0, bytes_old=b"ISIN", bytes_new=b"Outra"), "Required column missing.*'ISIN'"),
        (
            _edit_row(0, bytes_old=b"N\xb0 da Emiss", bytes_new=b"N\xba da Emiss"),
            "missing.*'N_DA_EMISSAO'",
        ),
        (_edit_row(0, bytes_old=b"ISIN", bytes_new=b"Emissor"), "repeated column name"),
        (_edit_row(2, bytes_old=b"ENEY12", bytes_new=b'"ENEY12"'), "line 3 has a quoted field"),
        (
            _edit_row(2, bytes_old=b"255.000.000,00", bytes_new=b"255000000.00"),
            "not a pt-BR number",
        ),
        (_edit_row(2, bytes_old=b"15/10/2026", bytes_new=b"2026-10-15"), "not dd/mm/yyyy"),
    ],
)
def test_broken_export_raises(bytes_body: bytes, *, str_match: str) -> None:
    """A changed or broken answer raises instead of returning a partial frame."""
    with pytest.raises(ContractError, match=str_match):
        DebenturesCharacteristicsReader._to_frame(bytes_body)
