"""Unit tests for the reader of the BDI table ``SharesInvesVolumMonthly``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's declarations and value
shapes are checked offline against verbatim rows of live responses (sessions named below).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.shares_inves_volum_monthly import (  # noqa: E501
    BDI_SHARES_INVES_VOLUM_MONTHLY,
)
from opendata_b3.daily_bulletin import BdiSharesInvesVolumMonthlyReader


_COLUMNS = [
    "TckrSymb",
    "VistaRS",
    "VistaPart",
    "TermRS",
    "TermPart",
    "OptionsRS",
    "OptionsPart",
    "OptionsExerciseRS",
    "OptionsExercisePart",
    "BlockRS",
    "BlockPart",
    "GeneralTotalRS",
    "GeneralTotalPart",
    "Vista",
    "Term",
    "Options",
    "OptionsExercise",
    "Block",
    "GeneralTotal",
]
# Verbatim rows of the session 2026-12-22.
_RAW_ROWS = (
    '[["Institucionais",307946308527,23,2297332406,68,8280219512,17,81081347702,33,5767063873,3'
    "7,405372272020,25,null,null,null,null,null,null,null],"
    '["Investidor Estrangeiro",837836158385,63,140739894,4,25782478173,53,158489493868,64,75269'
    "83315,48,1029775853635,63,null,null,null,null,null,null,null],"
    '["Investidores Individuais",147478662369,11,635647493,19,10716421494,22,3848573698,2,73979'
    "368,0,162753284422,10,null,null,null,null,null,null,null],"
    '["Outros",9656220666,1,77106686,2,671672626,1,113992197,0,304553584,2,10823545759,1,null,n'
    "ull,null,null,null,null,null],"
    '["Institui\u00e7\u00f5es Financeiras",28482900554,2,237095341,7,2921182406,6,4239991807,2,'
    "1920979742,12,37802149851,2,null,null,null,null,null,null,null]]"
)
# Verbatim rows of the session 2026-12-01, still on October.
_OCTOBER_ROWS = (
    '[["Institucionais",535009129012,24,5391668200,74,29572364726,27,79057058431,36,12611366872'
    ",39,661641587241,26,null,null,null,null,null,null,null],"
    '["Investidor Estrangeiro",1381457853361,63,165793713,2,58871379922,53,128275530044,59,1637'
    "2116657,50,1585142673696,62,null,null,null,null,null,null,null],"
    '["Investidores Individuais",218272987207,10,1225335284,17,19093245668,17,5057033662,2,5726'
    "8104,0,243705869925,10,null,null,null,null,null,null,null],"
    '["Outros",14670233892,1,84961765,1,928690258,1,121686938,0,600160116,2,16405732969,1,null,'
    "null,null,null,null,null,null],"
    '["Institui\u00e7\u00f5es Financeiras",40926663564,2,410295539,6,2612649907,2,4097100528,2,'
    "2925161489,9,50971871028,2,null,null,null,null,null,null,null]]"
)
_OCTOBER_TEXT = (
    "Contribuição de diferentes perfis de investidores no volume total de negociações"
    " realizadas na B3 no mês anterior.\r\nTotal de dados acumulados (Compras + Vendas)"
    " por tipo de Mercado do mês anterior  (Outubro)."
)


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Serve one response body at the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.

    Returns
    -------
    Callable
        Installs the fake for the given raw rows and table text.
    """

    def _install(
        str_rows: str,
        *,
        str_text: str = (
            "Contribuição de diferentes perfis de investidores no volume total de negociações"
            " realizadas na B3 no mês anterior.\r\nTotal de dados acumulados (Compras + "
            "Vendas) por tipo de Mercado do mês anterior  (Novembro)."
        ),
    ) -> None:
        def _fake_download(
            str_url: str,
            *,
            path_dest: Path,
            int_timeout_s: int = 30,
            bytes_payload: bytes | None = None,
            str_content_type: str | None = None,
        ) -> Path:
            str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
            str_texts = json.dumps([{"textPt": str_text}])
            path_dest.parent.mkdir(parents=True, exist_ok=True)
            path_dest.write_text(
                f'{{"table": {{"columns": {str_columns}, "texts": {str_texts}, '
                f'"values": {str_rows}}}}}',
                encoding="utf-8",
            )
            return path_dest

        monkeypatch.setattr(
            "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
        )

    return _install


@pytest.fixture
def df_out_read_returns_the_contract_columns_typed(serve: Callable[..., None]) -> pd.DataFrame:
    """Arrange this case: every source column arrives; the header groups are null.

    Parameters
    ----------
    serve : Callable[..., None]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    serve(_RAW_ROWS)
    return BdiSharesInvesVolumMonthlyReader(date(2026, 12, 22)).read()


def test_read_returns_the_contract_columns_in_order(
    df_out_read_returns_the_contract_columns_typed: pd.DataFrame,
) -> None:
    """Read returns the contract columns in order."""
    df_out = df_out_read_returns_the_contract_columns_typed

    assert list(df_out.columns[:20]) == list(BDI_SHARES_INVES_VOLUM_MONTHLY.tuple_required)


def test_read_returns_the_typed_vista_rs_of_the_first_row(
    df_out_read_returns_the_contract_columns_typed: pd.DataFrame,
) -> None:
    """Read returns the typed vista rs of the first row."""
    df_out = df_out_read_returns_the_contract_columns_typed

    assert df_out["VISTA_RS"].iloc[0] == Decimal("307946308527")


def test_read_returns_the_typed_block_part_of_the_third_row(
    df_out_read_returns_the_contract_columns_typed: pd.DataFrame,
) -> None:
    """Read returns the typed block part of the third row."""
    df_out = df_out_read_returns_the_contract_columns_typed

    assert df_out["BLOCK_PART"].iloc[2] == Decimal("0")


def test_read_returns_the_typed_general_total(
    df_out_read_returns_the_contract_columns_typed: pd.DataFrame,
) -> None:
    """Read returns the typed general total."""
    df_out = df_out_read_returns_the_contract_columns_typed

    assert df_out["GENERAL_TOTAL"].isna().all()


def test_read_returns_the_typed_reference_month(
    df_out_read_returns_the_contract_columns_typed: pd.DataFrame,
) -> None:
    """Read returns the typed reference month."""
    df_out = df_out_read_returns_the_contract_columns_typed

    assert (df_out["REFERENCE_MONTH"] == date(2026, 11, 1)).all()


def test_a_session_can_still_show_the_month_before_last(serve: Callable[..., None]) -> None:
    """On 2026-12-01 the table still referred to October."""
    serve(_OCTOBER_ROWS, str_text=_OCTOBER_TEXT)
    df_out = BdiSharesInvesVolumMonthlyReader(date(2026, 12, 1)).read()

    assert (df_out["REFERENCE_MONTH"] == date(2026, 10, 1)).all()


def test_december_read_in_january_is_the_year_before(serve: Callable[..., None]) -> None:
    """Synthetic: a January request whose text names December."""
    serve(_RAW_ROWS, str_text=_OCTOBER_TEXT.replace("Outubro", "Dezembro"))
    df_out = BdiSharesInvesVolumMonthlyReader(date(2027, 1, 5)).read()

    assert (df_out["REFERENCE_MONTH"] == date(2026, 12, 1)).all()


@pytest.mark.parametrize(
    "str_text",
    [
        "Total de dados acumulados do mês anterior.",
        "Total de dados acumulados do mês anterior  (Nov).",
        "Total de dados acumulados do mês anterior  (Dezembro).",
    ],
)
def test_text_of_another_shape_fails(serve: Callable[..., None], *, str_text: str) -> None:
    """Synthetic texts: no month, an unknown name, or the session's own month.

    Parameters
    ----------
    serve : Callable
        Installs the fake download.
    str_text : str
        The synthetic table text.
    """
    serve(_RAW_ROWS, str_text=str_text)

    with pytest.raises(ValueError, match="month"):
        BdiSharesInvesVolumMonthlyReader(date(2026, 12, 22)).read()
