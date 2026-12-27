"""Unit tests for the FX market readers (``CT{yymmdd}`` and ``CV{yymmdd}``).

The rows are verbatim records of the real ``CT261207`` / ``CV261207`` files. B3 serves each as a
ZIP holding a ZIP holding one extensionless text member; that wrapper is rebuilt here.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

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

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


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


def test_ct_read_types_rates_and_amounts_as_exact_decimals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rates keep 4 places, the scenario code and amounts 2; dates and count are typed."""
    _serve(monkeypatch, str_name="CT261207", list_lines=_CT_LINES)

    df_out = FxMarketTradedRatesReader(date(2026, 12, 7)).read()

    assert len(df_out) == 3
    assert df_out["IDENTIFICACAO_DA_TRANSACAO"].tolist() == ["CCO10022"] * 3
    assert df_out["TAXA_PRATICADA_MAXIMA"].iloc[0] == Decimal("5.7059")
    assert df_out["TAXA_PRATICADA_MINIMA"].iloc[0] == Decimal("5.6837")
    assert df_out["TAXA_PRATICADA_MEDIA"].iloc[0] == Decimal("5.7011")
    assert df_out["TAXA_DE_ABERTURA"].iloc[0] == Decimal("5.6893")
    assert df_out["CODIGO_DO_CENARIO"].iloc[0] == Decimal("12.00")
    assert df_out["NUMERO_DE_OPERACOES_CONTRATADAS"].tolist() == [8, 28, 73]
    assert df_out["VALOR_DAS_OPERACOES_CONTRATADAS_EM_US"].iloc[0] == Decimal("63911136.83")
    assert df_out["VALOR_DAS_OPERACOES_CONTRATADAS_EM_R"].iloc[0] == Decimal("364361290.43")
    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[0] == date(2026, 12, 7)
    assert df_out["DATA_DE_LIQUIDACAO_DAS_OPERACOES_CONTRATADAS"].tolist() == [
        date(2026, 12, 7),
        date(2026, 12, 8),
        date(2026, 12, 9),
    ]
    assert not df_out["TAXA_PRATICADA_MAXIMA"].isna().any()
    # Decimal equality ignores the exponent, so pin the scales explicitly.
    for str_col, int_exp in {
        "TAXA_PRATICADA_MAXIMA": -4,
        "TAXA_DE_ABERTURA": -4,
        "CODIGO_DO_CENARIO": -2,
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_US": -2,
        "VALOR_DAS_OPERACOES_CONTRATADAS_EM_R": -2,
    }.items():
        assert df_out[str_col].iloc[0].as_tuple().exponent == int_exp


def test_cv_read_types_net_settled_amounts_as_exact_decimals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """USD and BRL amounts keep 2 places; the settlement date is a date."""
    _serve(monkeypatch, str_name="CV261207", list_lines=_CV_LINES)

    df_out = FxMarketNetSettledVolumeReader(date(2026, 12, 7)).read()

    assert df_out["VALOR_LIQUIDO_COMPENSADO_EM_US"].tolist() == [
        Decimal("851457649.87"),
        Decimal("955559693.36"),
        Decimal("1753830000.00"),
    ]
    assert df_out["VALOR_LIQUIDO_COMPENSADO_EM_R"].tolist() == [
        Decimal("4807849784.65"),
        Decimal("5436243842.27"),
        Decimal("9956480831.00"),
    ]
    for str_col in ("VALOR_LIQUIDO_COMPENSADO_EM_US", "VALOR_LIQUIDO_COMPENSADO_EM_R"):
        assert df_out[str_col].iloc[0].as_tuple().exponent == -2
    assert df_out["DATA_DE_LIQUIDACAO"].tolist() == [
        date(2026, 12, 7),
        date(2026, 12, 8),
        date(2026, 12, 9),
    ]
    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[0] == date(2026, 12, 7)


@pytest.mark.parametrize(
    ("cls_reader", "int_width"),
    [(FxMarketTradedRatesReader, 139), (FxMarketNetSettledVolumeReader, 50)],
)
def test_fixed_width_fields_match_contract_and_are_contiguous(
    cls_reader: type, *, int_width: int
) -> None:
    """Field names equal the contract's required columns; slices tile the record exactly."""
    list_fields = cls_reader.tuple_fields

    assert tuple(f[0] for f in list_fields) == cls_reader.cls_contract.tuple_required
    assert list_fields[0][1] == 1
    assert all(
        nxt[1] == cur[2] + 1 for cur, nxt in zip(list_fields, list_fields[1:], strict=False)
    )
    assert list_fields[-1][2] == int_width
