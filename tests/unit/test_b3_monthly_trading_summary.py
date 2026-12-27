"""Unit tests for ``B3MonthlyTradingSummaryReader``.

The page is trimmed from the live ``PETR`` 11/2026 answer: every company row, three exchange rows.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from email.message import Message
import functools
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

import pytest
from served_downloads import SEAM

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_data import B3MonthlyTradingSummaryReader


_MONTH = date(2026, 11, 1)
_LABELS = ("Negociações", "Volume (R$)", "Negociações", "Volume (R$)")
_COMPANY_ROWS = (
    ("Lote-Padrão", "1.924.779", "57.982.335.887,00", "20.201.366", "652.707.455.090,00"),
    ("Exercício de Opções de Compra", "13", "1.511.974,00", "42.688", "37.002.244.340,00"),
    ("Exercício de Opções de Venda", "452", "250.444.573,00", "12.752", "16.629.522.496,00"),
    ("Mercado a Termo", "422", "49.041.161,92", "3.574", "542.010.258,70"),
    ("Opções de Compra", "432.638", "1.485.825.131,00", "6.939.708", "27.961.818.418,91"),
    ("Opções de Venda", "345.923", "1.799.841.397,00", "5.111.161", "15.509.290.359,00"),
    ("Mercado Fracionário", "467.866", "187.744.016,40", "4.934.941", "1.966.298.378,63"),
    ("Total Geral", "3.172.093", "61.756.744.140,32", "37.246.190", "752.318.639.341,24"),
    ("Participação Empresa/Setor", "51,31%", "71,60%", "50,72%", "68,77%"),
    ("Participação Setor/BOVESPA", "7,38%", "12,57%", "7,57%", "13,18%"),
)
_EXCHANGE_ROWS = (
    ("Lote-Padrão", "46.298.012", "553.761.469.083,98", "509.748.384", "6.440.084.320.054,80"),
    ("Total Geral", "83.814.240", "686.016.601.496,97", "970.525.859", "8.302.853.553.345,30"),
    (" ", "38.295.705", "487.679.505.425,07", "417.876.914", "5.577.571.363.820,51"),
)


def _row(*cells: str) -> str:
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def _table(str_label: str, *, rows: tuple[tuple[str, ...], ...]) -> str:
    str_group = "<td colspan='2'>Totais dos preg&otilde;es <br>Ref: {}</td>"
    return (
        "<table><tr><td>&#160;</td>"
        + str_group.format("Nov/2026")
        + str_group.format("Dez/2025 - Nov/2026")
        + "</tr>"
        + _row(str_label, *_LABELS)
        + "".join(_row(*row) for row in rows)
        + "</table>"
    )


def _page(str_company: str | None = None) -> str:
    str_company = str_company or _table("Mercado de Ações", rows=_COMPANY_ROWS)
    return (
        "<table><tr><td><table>"
        + _row("Resumo de Negociações")
        + f"<tr><td>{str_company}<br>"
        + f"<table>{_row('Totais por Mercado')}</table>"
        + _table("Mercado", rows=_EXCHANGE_ROWS)
        + "</td></tr></table></td></tr></table>"
    )


def _write_html(
    str_url: str,
    *,
    path_dest: Path,
    str_html: str,
    list_requested: list[tuple[str, str, object]],
    **kwargs: object,
) -> Path:
    list_requested.append((str_url, path_dest.name, kwargs.get("str_user_agent")))
    path_dest.write_text(str_html, encoding="latin-1")
    return path_dest


def _refuse_with_redirect(str_url: str, *, cls_headers: Message, **_kwargs: object) -> Path:
    cls_error = HTTPError(str_url, 302, "redirect blocked", cls_headers, BytesIO())
    cls_error.close()
    raise OSError("Failed to download") from cls_error


def _time_out(str_url: str, **_kwargs: object) -> Path:
    raise OSError("timed out")


def _install(monkeypatch: pytest.MonkeyPatch, *, str_html: str) -> list[tuple[str, str, object]]:
    """Serve ``str_html`` and record each request's URL, file name and User-Agent."""
    list_requested: list[tuple[str, str, object]] = []

    monkeypatch.setattr(
        SEAM, functools.partial(_write_html, str_html=str_html, list_requested=list_requested)
    )
    return list_requested


def _read(str_code: str = "PETR", *, dt_month: date = _MONTH) -> object:
    return B3MonthlyTradingSummaryReader(str_code, reference_month=dt_month).read()


def test_read_returns_company_rows_without_percentages_then_exchange_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Company rows lose the two percentage rows."""
    _install(monkeypatch, str_html=_page())
    df_out = _read()
    assert df_out["INFERIDO_TABELA"].tolist() == (
        ["Resumo de Negociações"] * 8 + ["Totais por Mercado"] * 3
    )


def test_read_types_volumes_as_exact_decimal_and_counts_as_int64(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Volumes are exact decimals and counts Int64."""
    _install(monkeypatch, str_html=_page())
    df_out = _read()
    row = df_out.iloc[3]
    assert (row["VOLUME_R"], row["NEGOCIACOES_12M"], str(df_out["NEGOCIACOES"].dtype)) == (
        Decimal("49041161.92"),
        3574,
        "Int64",
    )


def test_read_leaves_a_blank_market_name_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A name B3 leaves blank stays missing."""
    _install(monkeypatch, str_html=_page())
    assert _read()["MERCADO"].isna().tolist() == [False] * 10 + [True]


def test_read_requests_the_month_whatever_the_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only year and month of the date are used."""
    list_requested = _install(monkeypatch, str_html=_page())
    df_out = _read("petr", dt_month=date(2026, 11, 30))
    str_url, str_name, str_agent = list_requested[0]
    assert (
        "strSocEmissora=PETR&strDtReferencia=11/2026&" in str_url,
        str_name,
        str(str_agent).startswith("opendata-b3/"),
        df_out["INFERIDO_MES_DE_REFERENCIA"].iloc[0],
    ) == (True, "b3_monthly_trading_summary_PETR_202611.html", True, _MONTH)


def test_read_of_a_company_without_trades_returns_only_exchange_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A company that did not trade has no company rows."""
    str_empty = "<table>" + _row("Este papel não teve negociação no período selecionado")
    _install(monkeypatch, str_html=_page(str_empty + "</table>"))
    assert set(_read()["INFERIDO_TABELA"]) == {"Totais por Mercado"}


@pytest.mark.parametrize("rows", [(), _COMPANY_ROWS[-2:]])
def test_read_raises_on_a_company_table_without_data_rows(
    monkeypatch: pytest.MonkeyPatch, *, rows: tuple[tuple[str, ...], ...]
) -> None:
    """Only B3's no-trade message permits an empty company table."""
    _install(monkeypatch, str_html=_page(_table("Mercado de Ações", rows=rows)))
    with pytest.raises(ContractError, match="no rows under"):
        _read()


def test_read_raises_b3_message_when_redirected_to_the_error_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The redirect to the error page raises B3's own message."""
    cls_headers = Message()
    cls_headers["location"] = (
        "FormConsultaExibeErros.asp?strMensagemErro=N%E3o+h%E1+Resumos+para+essa+Empresa%2E"
    )

    monkeypatch.setattr(SEAM, functools.partial(_refuse_with_redirect, cls_headers=cls_headers))
    with pytest.raises(ValueError, match="Não há Resumos para essa Empresa"):
        _read("ZZZZ")


def test_read_keeps_a_transport_failure_as_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    """A failure without a redirect stays an OSError."""
    monkeypatch.setattr(SEAM, _time_out)
    with pytest.raises(OSError, match="timed out"):
        _read()


def test_read_raises_on_a_page_without_the_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page without the titles is refused."""
    _install(monkeypatch, str_html="<form><input value='Erro de Processamento'></form>")
    with pytest.raises(ContractError, match="found 0"):
        _read()


def test_read_raises_on_a_page_of_another_month(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header must name the requested month."""
    _install(monkeypatch, str_html=_page())
    with pytest.raises(ContractError, match="header is"):
        _read(dt_month=date(2026, 10, 1))


def test_read_raises_on_a_cell_that_is_not_a_number(monkeypatch: pytest.MonkeyPatch) -> None:
    """A value that is not pt-BR number text raises."""
    _install(monkeypatch, str_html=_page().replace("49.041.161,92", "n/d"))
    with pytest.raises(ContractError, match="VOLUME_R is not a number"):
        _read()


def test_read_raises_when_company_rows_do_not_add_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """Company rows must sum to B3's total."""
    _install(monkeypatch, str_html=_page().replace("49.041.161,92", "49.041.161,93"))
    with pytest.raises(ContractError, match="do not add up"):
        _read()


@pytest.mark.parametrize("str_code", ["", " ", "PETR&x=1", "../PETR"])
def test_init_rejects_a_code_that_is_not_letters_and_digits(str_code: str) -> None:
    """The code is validated before any request."""
    with pytest.raises(ValueError, match="letters and digits"):
        B3MonthlyTradingSummaryReader(str_code, reference_month=_MONTH)
