"""Unit tests for ``B3IsinDetailReader``; answers captured live on 2026-12-26."""

from __future__ import annotations

import base64
import contextlib
from datetime import date
from decimal import Decimal
import functools
import json
from pathlib import Path

import pytest
from served_downloads import SEAM

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_data import B3IsinDetailReader


_PETR4 = (
    '{"isin":"BRPETRACNPR6","cfi":"EPNNPR","fisn":"PETROBRASID7/Var NCu PfdSh","emissor":'
    '{"id":58343,"codigo":"PETR","descricaoRazaoSocial":"PETROLEO BRASILEIRO SA PETROBRAS",'
    '"nomeResumido":"PETROBRASID7","cnpj":"33000167000101","situacaoAtiva":true},"sigla":'
    '{"codigo":"ACN",'  # codespell:ignore
    '"descricaoPt":"ACOES NOMINATIVAS","descricaoEn":"REGISTERED SHARES",'
    '"categoria":{"codigo":"E","descricaoPt":"RENDA VARIÁVEL","descricaoEn":"EQUITIES"}},'
    '"especie":{"codigo":"PR","descricaoPt":"PREFERENCIAIS","descricaoEn":"PREFERENCIALS"},'
    '"moeda":"BRL","valorNominal":0,"situacaoAtiva":true,"forma":"R","descricaoPt":'
    '"ACOES NOMINATIVAS - PREFERENCIAIS - ACOES PREFERENCIAIS","descricaoEn":'
    '"REGISTERED SHARES - PREFERENCIALS - PREFERRED SHARES","patrocinado":false,'
    '"tipoEmissao":"D","taxaJuros":0,"protecao":"N"}'
)
_LFT = (
    '{"isin":"BRSTNCLF1R25","cfi":"DBVTFR","fisn":"SECRETARIN0O/Var Bd 20200301 GvG",'
    '"emissor":{"id":64372,"codigo":"STNC","descricaoRazaoSocial":"SECRETARIA TESOURO NACIONAL",'
    '"nomeResumido":"SECRETARIN0O","cnpj":"00394460040950","situacaoAtiva":true},"sigla":'
    '{"codigo":"LFT","descricaoPt":"LETRAS FINANCEIRAS DO TESOURO","descricaoEn":'
    '"TREASURY FINANCIAL BILLS","categoria":{"codigo":"D","descricaoPt":"RENDA FIXA",'
    '"descricaoEn":"DEBT INSTRUMENTS"}},"especie":{"codigo":"ZZ","descricaoPt":'
    '"ESPÉCIE AUTOMÁTICA","descricaoEn":"AUTOMATIC SPECIE"},"indexador":{"codigo":"SEL",'
    '"descricao":"TAXA SELIC"},"moeda":"BRL","valorNominal":1000,"situacaoAtiva":false,'
    '"dataEmissao":1389924000000,"dataVencimento":1583031600000,"forma":"R","descricaoPt":'
    '"LETRAS FINANCEIRAS DO TESOURO - LETRAS FINANCEIRAS DO TESOURO ","descricaoEn":'
    '"TREASURY FINANCIAL BILLS - TREASURY FINANCIAL BILLS ","patrocinado":false,'
    '"tipoEmissao":"D","garantia":"T","frequencia":"N","tipoJuros":"V","codigoSelic":"210100",'
    '"tipoVencimento":"F","percentualIndexador":100}'
)
_ANSWERS = {"BRPETRACNPR6": _PETR4, "BRSTNCLF1R25": _LFT}


def _answer(
    str_url: str,
    *,
    path_dest: Path,
    dict_answers: dict[str, str],
    list_requested: list[str],
    **_kwargs: object,
) -> Path:
    str_isin = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))["isin"]
    list_requested.append(str_isin)
    path_dest.write_text(dict_answers[str_isin], encoding="utf-8")
    return path_dest


def _install(monkeypatch: pytest.MonkeyPatch, *, dict_answers: dict[str, str]) -> list[str]:
    """Serve ``dict_answers[isin]`` as the body of each lookup."""
    list_requested: list[str] = []

    monkeypatch.setattr(
        SEAM,
        functools.partial(_answer, dict_answers=dict_answers, list_requested=list_requested),
    )
    return list_requested


def test_read_returns_one_row_per_isin_with_nested_keys_prefixed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rows follow the asked order; a nested object prefixes its key."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    df_out = B3IsinDetailReader(["BRSTNCLF1R25", "BRPETRACNPR6"]).read()
    assert df_out[["ISIN", "SIGLA_CATEGORIA_CODIGO", "EMISSOR_ID"]].values.tolist() == [
        ["BRSTNCLF1R25", "D", "64372"],
        ["BRPETRACNPR6", "E", "58343"],
    ]


def test_read_keeps_leading_zeros_of_the_cnpj(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CNPJ is text."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    df_out = B3IsinDetailReader(["BRSTNCLF1R25"]).read()
    assert df_out["EMISSOR_CNPJ"].iloc[0] == "00394460040950"


def test_read_parses_a_rate_as_exact_decimal(monkeypatch: pytest.MonkeyPatch) -> None:
    """A rate with a fraction never passes through a binary float."""
    str_body = _PETR4.replace('"taxaJuros":0', '"taxaJuros":5.6')
    _install(monkeypatch, dict_answers={"BRPETRACNPR6": str_body})
    df_out = B3IsinDetailReader(["BRPETRACNPR6"]).read()
    assert df_out["TAXA_JUROS"].iloc[0] == Decimal("5.6")


def test_read_dates_are_sao_paulo_days_under_daylight_saving(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """2014-01-17 is midnight at UTC-2; a fixed UTC-3 offset would give the 16th."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    df_out = B3IsinDetailReader(["BRSTNCLF1R25"]).read()
    assert (df_out["DATA_EMISSAO"].iloc[0], df_out["DATA_VENCIMENTO"].iloc[0]) == (
        date(2014, 1, 17),
        date(2020, 3, 1),
    )


def test_read_year_9999_is_no_date(monkeypatch: pytest.MonkeyPatch) -> None:
    """B3's ``31/12/9999`` is null, as in the listed-companies readers."""
    str_body = _LFT.replace("1583031600000", "253402225200000")
    _install(monkeypatch, dict_answers={"BRSTNCLF1R25": str_body})
    df_out = B3IsinDetailReader(["BRSTNCLF1R25"]).read()
    assert df_out["DATA_VENCIMENTO"].isna().all()


def test_read_field_that_does_not_apply_is_null(monkeypatch: pytest.MonkeyPatch) -> None:
    """A share has no index, maturity or strike."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    df_out = B3IsinDetailReader(["BRPETRACNPR6"]).read()
    assert df_out[["INDEXADOR_CODIGO", "DATA_VENCIMENTO", "PRECO_EXERCICIO"]].isna().all().all()


def test_read_added_key_flows_through_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """A key B3 adds later does not break the read."""
    str_body = _PETR4.replace('"moeda"', '"campoNovo":7,"moeda"')
    _install(monkeypatch, dict_answers={"BRPETRACNPR6": str_body})
    df_out = B3IsinDetailReader(["BRPETRACNPR6"]).read()
    assert df_out["CAMPO_NOVO"].iloc[0] == "7"


def test_read_missing_required_field_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A dropped field is loud, even when another ISIN still has it."""
    str_body = _PETR4.replace('"cfi":"EPNNPR",', "")
    _install(monkeypatch, dict_answers={"BRPETRACNPR6": str_body, "BRSTNCLF1R25": _LFT})
    with pytest.raises((ValueError, ContractError), match="CFI"):
        B3IsinDetailReader(["BRSTNCLF1R25", "BRPETRACNPR6"]).read()


def test_read_unknown_isin_raises_naming_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """B3 answers an unknown ISIN with an empty body."""
    _install(monkeypatch, dict_answers={"US0378331005": ""})
    with pytest.raises(ValueError, match="US0378331005"):
        B3IsinDetailReader(["US0378331005"]).read()


def test_read_answer_for_another_isin_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """The answered ISIN must be the asked one."""
    _install(monkeypatch, dict_answers={"US0378331005": _PETR4})
    with pytest.raises(ValueError, match="BRPETRACNPR6"):
        B3IsinDetailReader(["US0378331005"]).read()


@pytest.mark.parametrize(
    "isins",
    ["BRPETRACNPR6", [], ["BRPETRACNPR"], ["BRPETRACNPR5"], ["brpetracnpr6"]],
)
def test_init_invalid_isins_raise(monkeypatch: pytest.MonkeyPatch, *, isins: object) -> None:
    """A bare string, an empty list, a wrong length, check digit or case are refused."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    with pytest.raises(ValueError, match="(?i)isin"):
        B3IsinDetailReader(isins)


@pytest.mark.parametrize(
    "isins",
    ["BRPETRACNPR6", [], ["BRPETRACNPR"], ["BRPETRACNPR5"], ["brpetracnpr6"]],
)
def test_init_invalid_isins_send_no_request(
    monkeypatch: pytest.MonkeyPatch, *, isins: object
) -> None:
    """A bare string, an empty list, a wrong length, check digit or case are refused."""
    list_requested = _install(monkeypatch, dict_answers=_ANSWERS)
    with contextlib.suppress(ValueError):
        B3IsinDetailReader(isins)
    assert list_requested == []


def test_raw_files_of_a_repeated_isin_are_all_kept(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """An ISIN listed twice is fetched twice; the second answer does not replace the first."""
    _install(monkeypatch, dict_answers=_ANSWERS)
    df_out = B3IsinDetailReader(["BRPETRACNPR6"] * 2, path_raw=tmp_path).read()
    assert (len(df_out), sorted(path.name for path in tmp_path.iterdir())) == (
        2,
        ["b3_isin_detail_BRPETRACNPR6+1.json", "b3_isin_detail_BRPETRACNPR6.json"],
    )
