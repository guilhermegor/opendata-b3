"""Unit tests for the FX market readers (``CT{yymmdd}`` and ``CV{yymmdd}``).

The rows are verbatim records of the real ``CT261207`` / ``CV261207`` files. B3 serves each as a
ZIP holding a ZIP holding one extensionless text member; that wrapper is rebuilt here.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
import zipfile

from _downloads import serve_downloads
import pandas as pd
import pytest

from opendata_b3.search_trading_session import (
    FxMarketNetSettledVolumeReader,
    FxMarketTradedRatesReader,
)


_CT_LINES = [
    "CCO1002220261207202612072026120700005705900005683700005701120261207202612070000568930120020"
    "261207202612070000000800063911136830036436129043",
    "CCO1002220261207202612072026120800005705000005636200005684220261207202612080000568930120020"
    "261207202612080000002800759284496020431590930910",
    "CCO1002220261207202612072026120900005717700005639000005675920261207202612090000568930120020"
    "261207202612090000007302321159128351317455837343",
]
_CV_LINES = [
    "CCO10022202612072026120700851457649870480784978465",
    "CCO10022202612072026120800955559693360543624384227",
    "CCO10022202612072026120901753830000000995648083100",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, str_name: str, list_lines: list[str]) -> None:
    """Patch the download seam to serve ``list_lines`` wrapped as ZIP > ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    str_name : str
        File code, e.g. ``CT261207``.
    list_lines : list of str
        The records of the text member.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr(str_name, "\n".join(list_lines) + "\n")
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr(f"{str_name}.zip", buf_inner.getvalue())

    serve_downloads(monkeypatch, fn_answer=lambda _url: buf_outer.getvalue())


def test_ct_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``CT`` + yymmdd + ``.zip``."""
    assert (
        FxMarketTradedRatesReader(date(2026, 12, 7)).build_url().endswith("?filelist=CT261207.zip")
    )


def test_cv_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``CV`` + yymmdd + ``.zip``."""
    assert (
        FxMarketNetSettledVolumeReader(date(2026, 12, 7))
        .build_url()
        .endswith("?filelist=CV261207.zip")
    )


@pytest.fixture
def df_ct(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Read the CT file: rates keep 4 places, the scenario code and amounts 2.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    _serve(monkeypatch, str_name="CT261207", list_lines=_CT_LINES)
    return FxMarketTradedRatesReader(date(2026, 12, 7)).read()


def test_ct_read_keeps_every_row(df_ct: pd.DataFrame) -> None:
    """The three records are read."""
    assert len(df_ct) == 3


@pytest.mark.parametrize(
    ("str_col", "list_expected"),
    [
        ("IDENTIFICACAO_DA_TRANSACAO", ["CCO10022"] * 3),
        ("NUMERO_DE_OPERACOES_CONTRATADAS", [8, 28, 73]),
        (
            "DATA_DE_LIQUIDACAO_DAS_OPERACOES_CONTRATADAS",
            [date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)],
        ),
    ],
)
def test_ct_read_types_whole_columns(
    df_ct: pd.DataFrame, *, str_col: str, list_expected: list
) -> None:
    """Codes, counts and settlement dates are typed."""
    assert df_ct[str_col].tolist() == list_expected


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("TAXA_PRATICADA_MAXIMA", Decimal("5.7059")),
        ("TAXA_PRATICADA_MINIMA", Decimal("5.6837")),
        ("TAXA_PRATICADA_MEDIA", Decimal("5.7011")),
        ("TAXA_DE_ABERTURA", Decimal("5.6893")),
        ("CODIGO_DO_CENARIO", Decimal("12.00")),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_US", Decimal("63911136.83")),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_R", Decimal("364361290.43")),
        ("DATA_DE_GERACAO_DO_ARQUIVO", date(2026, 12, 7)),
    ],
)
def test_ct_read_types_the_first_row(
    df_ct: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Rates, amounts and the generation date of the first record are exact."""
    assert df_ct[str_col].iloc[0] == expected


def test_ct_read_has_no_missing_maximum_rate(df_ct: pd.DataFrame) -> None:
    """Every record has a maximum rate."""
    assert not df_ct["TAXA_PRATICADA_MAXIMA"].isna().any()


@pytest.mark.parametrize(
    ("str_col", "int_exp"),
    [
        ("TAXA_PRATICADA_MAXIMA", -4),
        ("TAXA_DE_ABERTURA", -4),
        ("CODIGO_DO_CENARIO", -2),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_US", -2),
        ("VALOR_DAS_OPERACOES_CONTRATADAS_EM_R", -2),
    ],
)
def test_ct_read_keeps_the_source_scale(
    df_ct: pd.DataFrame, *, str_col: str, int_exp: int
) -> None:
    """Decimal equality ignores the exponent, so the scales are pinned explicitly."""
    assert df_ct[str_col].iloc[0].as_tuple().exponent == int_exp


@pytest.fixture
def df_out_cv_read_types_net_settled_amounts(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: uSD and BRL amounts keep 2 places; the settlement date is a date.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, str_name="CV261207", list_lines=_CV_LINES)
    return FxMarketNetSettledVolumeReader(date(2026, 12, 7)).read()


def test_cv_read_types_net_settled_with_the_valor_liquido_compensado_em_values(
    df_out_cv_read_types_net_settled_amounts: pd.DataFrame,
) -> None:
    """Cv read types net settled with the valor liquido compensado em values."""
    df_out = df_out_cv_read_types_net_settled_amounts

    assert df_out["VALOR_LIQUIDO_COMPENSADO_EM_US"].tolist() == [
        Decimal("851457649.87"),
        Decimal("955559693.36"),
        Decimal("1753830000.00"),
    ]


def test_cv_read_types_net_settled_with_the_valor_liquido_compensado_em_values_2(
    df_out_cv_read_types_net_settled_amounts: pd.DataFrame,
) -> None:
    """Cv read types net settled with the valor liquido compensado em values 2."""
    df_out = df_out_cv_read_types_net_settled_amounts

    assert df_out["VALOR_LIQUIDO_COMPENSADO_EM_R"].tolist() == [
        Decimal("4807849784.65"),
        Decimal("5436243842.27"),
        Decimal("9956480831.00"),
    ]


@pytest.mark.parametrize(
    "str_col", ["VALOR_LIQUIDO_COMPENSADO_EM_US", "VALOR_LIQUIDO_COMPENSADO_EM_R"]
)
def test_cv_read_types_net_settled_amounts_as_exact_checking_out_iloc_0_for_each_col(
    df_out_cv_read_types_net_settled_amounts: pd.DataFrame, *, str_col: str
) -> None:
    """Cv read types net settled amounts as exact checking out iloc 0 for each col."""
    df_out = df_out_cv_read_types_net_settled_amounts

    assert df_out[str_col].iloc[0].as_tuple().exponent == -2


def test_cv_read_types_net_settled_amounts_as_with_the_data_de_liquidacao_values(
    df_out_cv_read_types_net_settled_amounts: pd.DataFrame,
) -> None:
    """Cv read types net settled amounts as with the data de liquidacao values."""
    df_out = df_out_cv_read_types_net_settled_amounts

    assert df_out["DATA_DE_LIQUIDACAO"].tolist() == [
        date(2026, 12, 7),
        date(2026, 12, 8),
        date(2026, 12, 9),
    ]


def test_cv_read_types_net_settled_amounts_with_data_de_geracao_do_of_the_first_row(
    df_out_cv_read_types_net_settled_amounts: pd.DataFrame,
) -> None:
    """Cv read types net settled amounts with data de geracao do of the first row."""
    df_out = df_out_cv_read_types_net_settled_amounts

    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[0] == date(2026, 12, 7)


@pytest.fixture
def list_fields_fixed_width_fields_match_contract_and(cls_reader: type) -> list:
    """Arrange the case below.

    Field names equal the contract's required columns; slices tile the record exactly.

    Parameters
    ----------
    cls_reader : type
        Input of the arrangement.

    Returns
    -------
    list
        list_fields, as arranged.
    """
    return cls_reader.tuple_fields


@pytest.mark.parametrize(
    ("cls_reader", "int_width"),
    [(FxMarketTradedRatesReader, 139), (FxMarketNetSettledVolumeReader, 50)],
)
def test_fixed_width_fields_match_contract_and_are_checking_tuple_f_0_for_f(
    list_fields_fixed_width_fields_match_contract_and: list, *, cls_reader: type, int_width: int
) -> None:
    """Fixed width fields match contract and are checking tuple f 0 for f."""
    list_fields = list_fields_fixed_width_fields_match_contract_and

    assert tuple(f[0] for f in list_fields) == cls_reader.cls_contract.tuple_required


@pytest.mark.parametrize(
    ("cls_reader", "int_width"),
    [(FxMarketTradedRatesReader, 139), (FxMarketNetSettledVolumeReader, 50)],
)
def test_fixed_width_fields_match_contract_and_are_contiguous_checking_fields_0_1(
    list_fields_fixed_width_fields_match_contract_and: list, *, cls_reader: type, int_width: int
) -> None:
    """Fixed width fields match contract and are contiguous checking fields 0 1."""
    list_fields = list_fields_fixed_width_fields_match_contract_and

    assert list_fields[0][1] == 1


@pytest.mark.parametrize(
    ("cls_reader", "int_width"),
    [(FxMarketTradedRatesReader, 139), (FxMarketNetSettledVolumeReader, 50)],
)
def test_fixed_width_fields_match_contract_and_are_contiguous_with_all_nxt_1_cur_2(
    list_fields_fixed_width_fields_match_contract_and: list, *, cls_reader: type, int_width: int
) -> None:
    """Fixed width fields match contract and are contiguous with all nxt 1 cur 2."""
    list_fields = list_fields_fixed_width_fields_match_contract_and

    assert all(
        nxt[1] == cur[2] + 1 for cur, nxt in zip(list_fields, list_fields[1:], strict=False)
    )


@pytest.mark.parametrize(
    ("cls_reader", "int_width"),
    [(FxMarketTradedRatesReader, 139), (FxMarketNetSettledVolumeReader, 50)],
)
def test_fixed_width_fields_match_contract_and_are_contiguous_checking_fields_1_2(
    list_fields_fixed_width_fields_match_contract_and: list, *, int_width: int, cls_reader: type
) -> None:
    """Fixed width fields match contract and are contiguous checking fields 1 2."""
    list_fields = list_fields_fixed_width_fields_match_contract_and

    assert list_fields[-1][2] == int_width
