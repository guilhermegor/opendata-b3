"""Unit tests for the derivatives trade-by-trade reader and the checks of its base.

The fixture is the header and six whole lines of ``type=1`` of 2026-12-22, bytes untouched; the
server sends such a text file inside a ZIP, so the tests zip it. The broken files are synthetic
edits of it.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

from _downloads import recording, serve_downloads
import pytest

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.daily_bulletin import BdiTickByTickDerivativesReader


_FIXTURES = Path(__file__).parents[1] / "fixtures" / "bdi_tick_by_tick_derivatives"
_TXT = (_FIXTURES / "trades_2026-12-22.txt").read_bytes()
_DATE = date(2026, 12, 22)


def _zip(bytes_txt: bytes) -> bytes:
    cls_buffer = io.BytesIO()
    with zipfile.ZipFile(cls_buffer, "w", zipfile.ZIP_DEFLATED) as cls_zip:
        cls_zip.writestr("22-12-2026_NEGOCIOSAVISTA_DRV.txt", bytes_txt)
    return cls_buffer.getvalue()


def _damage(bytes_zip: bytes) -> bytes:
    int_start = 30 + int.from_bytes(bytes_zip[26:28], "little")
    return bytes_zip[:int_start] + b"\xff" + bytes_zip[int_start + 1 :]


def _serve(monkeypatch: pytest.MonkeyPatch, *, bytes_body: bytes) -> list[str]:
    """Serve ``bytes_body`` and return the URLs asked for.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    bytes_body : bytes
        Body served.

    Returns
    -------
    list of str
        Filled as the reader runs.
    """
    list_urls: list[str] = []
    serve_downloads(monkeypatch, fn_answer=recording(list_urls, fn_answer=lambda _url: bytes_body))
    return list_urls


@pytest.fixture
def tuple_read_trades(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Read the excerpt: prices are exact, both dates are kept and no row is removed.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    tuple
        The frame and the URLs asked for.
    """
    list_urls = _serve(monkeypatch, bytes_body=_zip(_TXT))
    return BdiTickByTickDerivativesReader(_DATE).read(), list_urls


def test_the_reader_asks_for_the_type_1_file(tuple_read_trades: tuple) -> None:
    """The reader asks for ``type=1``."""
    assert tuple_read_trades[1] == [
        "https://drp.b3.com.br/rapinegocios/tickercsv/2026-12-22?type=1"
    ]


def test_read_keeps_every_trade(tuple_read_trades: tuple) -> None:
    """No row is removed."""
    assert len(tuple_read_trades[0]) == 6


def test_read_orders_the_contract_columns(tuple_read_trades: tuple) -> None:
    """The source columns come first."""
    list_contract = list(BdiTickByTickDerivativesReader.cls_contract.tuple_required)

    assert list(tuple_read_trades[0].columns[:12]) == list_contract


def test_read_keeps_a_negative_price_exact(tuple_read_trades: tuple) -> None:
    """A negative price is exact."""
    assert tuple_read_trades[0]["PRECO_NEGOCIO"].tolist()[2] == Decimal("-0.020")


def test_read_keeps_the_price_scale(tuple_read_trades: tuple) -> None:
    """The source scale survives."""
    assert str(tuple_read_trades[0]["PRECO_NEGOCIO"].iloc[1]) == "395.000"


@pytest.mark.parametrize(
    ("str_col", "list_expected"),
    [
        ("QUANTIDADE_NEGOCIADA", [34, 5, 5, 215, 5, 215]),
        ("ACAO_ATUALIZACAO", ["0", "0", "0", "2", "0", "0"]),
    ],
)
def test_read_types_whole_columns(
    tuple_read_trades: tuple, *, str_col: str, list_expected: list
) -> None:
    """Quantities and update actions are typed."""
    assert tuple_read_trades[0][str_col].tolist() == list_expected


@pytest.mark.parametrize(
    ("str_col", "int_row", "expected"),
    [
        ("HORA_FECHAMENTO", 0, "090000129"),
        ("DATA_REFERENCIA", 4, date(2026, 12, 22)),
        ("DATA_NEGOCIO", 4, date(2026, 12, 23)),
    ],
)
def test_read_types_time_and_both_dates(
    tuple_read_trades: tuple, *, str_col: str, int_row: int, expected: object
) -> None:
    """The closing time stays text and both dates are kept."""
    assert tuple_read_trades[0][str_col].iloc[int_row] == expected


def test_read_keeps_missing_participants_null(tuple_read_trades: tuple) -> None:
    """Four trades name no buyer."""
    assert tuple_read_trades[0]["CODIGO_PARTICIPANTE_COMPRADOR"].isna().sum() == 4


@pytest.fixture
def list_frames_chunks_share_the_run_and_keep(monkeypatch: pytest.MonkeyPatch) -> list:
    """Arrange this case: ``iter_trades`` yields bounded frames of one run.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    list
        list_frames, as arranged.
    """
    _serve(monkeypatch, bytes_body=_zip(_TXT))
    return list(BdiTickByTickDerivativesReader(_DATE).iter_trades(rows_per_chunk=4))


def test_chunks_share_the_run_and_keep_the_order_checking_len_df_for_df_in(
    list_frames_chunks_share_the_run_and_keep: list,
) -> None:
    """Chunks share the run and keep the order checking len df for df in."""
    list_frames = list_frames_chunks_share_the_run_and_keep

    assert [len(df) for df in list_frames] == [4, 2]


def test_chunks_share_the_run_and_keep_the_with_ingestion_run_id_of_the_first_row(
    list_frames_chunks_share_the_run_and_keep: list,
) -> None:
    """Chunks share the run and keep the with ingestion run id of the first row."""
    list_frames = list_frames_chunks_share_the_run_and_keep

    assert len({df["ingestion_run_id"].iloc[0] for df in list_frames}) == 1


def test_chunks_share_the_run_and_keep_the_order_with_updated_at_of_the_first_row(
    list_frames_chunks_share_the_run_and_keep: list,
) -> None:
    """Chunks share the run and keep the order with updated at of the first row."""
    list_frames = list_frames_chunks_share_the_run_and_keep

    assert len({df["updated_at"].iloc[0] for df in list_frames}) == 1


def test_chunks_share_the_run_and_keep_the_order_typing_ingestion_run_id(
    list_frames_chunks_share_the_run_and_keep: list,
) -> None:
    """Chunks share the run and keep the order typing ingestion run id."""
    list_frames = list_frames_chunks_share_the_run_and_keep

    assert str(list_frames[1]["ingestion_run_id"].dtype) == "string"


def test_added_column_flows_through_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column B3 adds does not break the read."""
    list_lines = _TXT.splitlines()
    list_new = [list_lines[0] + b";NovaColuna"] + [line + b";007" for line in list_lines[1:]]
    _serve(monkeypatch, bytes_body=_zip(b"\n".join(list_new) + b"\n"))
    df_out = BdiTickByTickDerivativesReader(_DATE).read()
    assert df_out["NOVA_COLUNA"].tolist() == ["007"] * 6


@pytest.mark.parametrize(
    ("bytes_body", "str_match"),
    [
        (b"", "not a complete ZIP"),
        (_zip(_TXT)[:-40], "not a complete ZIP"),
        (_damage(_zip(_TXT)), "not a complete ZIP"),
        (_zip(_TXT.replace(b";34;", b";3\xff;")), "line 2 is not UTF-8"),
        (_zip(b"\xff" + _TXT), "line 1 is not UTF-8"),
        (_zip(_TXT.replace(b";395,000;", b";395,000\0;")), "holds a NUL byte"),
        (_zip(_TXT.replace(b";34;", b";9223372036854775808;")), "does not parse"),
        (_zip(_TXT.replace(b";34;", b";;")), "QUANTIDADE_NEGOCIADA is empty"),
        (_zip(_TXT.replace(b";395,000;", b";;")), "PRECO_NEGOCIO is empty"),
        (_zip(_TXT.replace(b"\n2026-12-22;", b"\n2026-12-21;")), "got trades of"),
        (_zip(_TXT[:-30]), "line 7 is not 12 fields wide"),
        (_zip(_TXT[:-1]), "cut inside line 7"),
        (_zip(_TXT.replace(b";1\n", b";1\n\n", 2)), "line 2 is not|line 3 is not"),
        (_zip(_TXT.splitlines(keepends=True)[0]), "no trade"),
        (_zip(_TXT.replace(b"TipoDoCanal", b"Outra")), "missing.*'TIPO_DO_CANAL'"),
        (_zip(_TXT.replace(b";395,000;", b";395.000;")), "not a price"),
        (_zip(_TXT.replace(b";34;", b";3,5;")), "does not parse"),
        (_zip(_TXT.replace(b"2026-12-23", b"23/12/2026")), "does not parse"),
    ],
)
def test_cut_or_malformed_file_raises(
    monkeypatch: pytest.MonkeyPatch, *, bytes_body: bytes, str_match: str
) -> None:
    """A broken answer raises instead of returning part of the trades."""
    _serve(monkeypatch, bytes_body=bytes_body)
    with pytest.raises(ContractError, match=str_match):
        BdiTickByTickDerivativesReader(_DATE).read()


def test_structure_is_checked_before_the_first_chunk(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file cut at its end yields no chunk at all."""
    _serve(monkeypatch, bytes_body=_zip(_TXT[:-30]))
    iter_frames = BdiTickByTickDerivativesReader(_DATE).iter_trades(rows_per_chunk=1)
    with pytest.raises(ContractError):
        next(iter_frames)


def test_non_positive_chunk_size_raises() -> None:
    """``rows_per_chunk`` must be positive; nothing is downloaded."""
    with pytest.raises(ValueError, match="positive"):
        next(BdiTickByTickDerivativesReader(_DATE).iter_trades(rows_per_chunk=0))
