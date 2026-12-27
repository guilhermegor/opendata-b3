"""Tests for the margin scenarios (CN), maximum theoretical margin (MT) and indicator (II) readers.

Each fixture is a small excerpt of the real 2026-12-07 file, kept in its real shape: a ZIP holding
a ZIP holding the member. The download is faked offline.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from _fakes import zip_bytes
import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3.search_trading_session import (
    DerivativesMarketMarginScenariosReader,
    InstrumentsFileIndicatorsReader,
    MaximumTheoreticalMarginReader,
)


_SESSION = date(2026, 12, 7)

_CN = (
    "01;20261207;CENLIQWEB.TXT\n"
    "02;BLBT39         ;000109;09998;+00000000000386700;"
    "+00000000000000000;+00000000000000000;+00000000000000000;M\n"
    "02;ABEV3          ;000021;10000;-00000000000012345;"
    "+00000000000000000;+00000000000000000;+00000000000000000;A\n"
)
_MT = (
    "2026-12-07;maximumTheoreticalMargin;1\n"
    "INSTRUMENT;10000001;8;BVMF;12,3456;PETR4\n"
    "MTM;1;1,5;-2,25;;3;\n"
    "MTM;2;;;1;1;\n"
    "INSTRUMENT;10000002;8;BVMF;0;BRL\n"
    "MTM;1;;;1;1;\n"
)


def _ind(str_id: str, *, str_desc: str) -> str:
    """Build one ``<Inds>`` record."""
    return (
        "<Inds><RptParams><ActvtyInd>true</ActvtyInd><Frqcy>DAIL</Frqcy><NetPosId>XXXX</NetPosId>"
        "<RptDtAndTm><Dt>2026-12-07</Dt></RptDtAndTm><UpdTp>COMP</UpdTp></RptParams>"
        f"<InstrmId><OthrId><Id>{str_id}</Id><Tp><Prtry>8</Prtry></Tp></OthrId>"
        "<PlcOfListg><MktIdrCd>BVMF</MktIdrCd></PlcOfListg></InstrmId>"
        f"<InstrmInf><InstrmNm>Indicador</InstrmNm><Desc>{str_desc}</Desc><Sgmt>11</Sgmt>"
        "<Mkt>85</Mkt><Asst>FFN</Asst><SctyCtgy>50</SctyCtgy></InstrmInf>"
        "<InstrmDtls><EcncIndsInf><TpCd>1</TpCd>"
        f"<EcncIndDesc>{str_desc}</EcncIndDesc><BaseCd>0</BaseCd><ValTpCd>1</ValTpCd>"
        "<NtryRefCd>1</NtryRefCd><DcmlPrcsn>2</DcmlPrcsn><Mtrty>2</Mtrty></EcncIndsInf>"
        "</InstrmDtls></Inds>"
    )


def _xml(str_stamp: str, *, list_records: list[str]) -> str:
    """Build a BVBG.029.02 document holding one ``BizGrp`` per record."""
    str_groups = "".join(
        f"<BizGrp><Document>{str_rec}</Document></BizGrp>" for str_rec in list_records
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?><BizFileHdr><Xchg><BizGrpDesc><BizGrpDtls>'
        f"<TtlNbOfMsg>{len(list_records)}</TtlNbOfMsg><BizGrpTp>BVBG.029.02</BizGrpTp>"
        f"<CreDtAndTm>{str_stamp}</CreDtAndTm></BizGrpDtls></BizGrpDesc>{str_groups}"
        "</Xchg></BizFileHdr>"
    )


def _nested(dict_members: dict[str, str]) -> bytes:
    """Build an outer ZIP holding one inner ZIP that holds ``dict_members``."""
    return zip_bytes({"inner.zip": zip_bytes(dict_members)})


def _patch(monkeypatch: pytest.MonkeyPatch, *, bytes_zip: bytes) -> None:
    """Make the download seam write ``bytes_zip`` instead of hitting the network."""
    serve(monkeypatch, fn_body=lambda _url: bytes_zip)


@pytest.fixture
def df_out_margin_scenarios_rescale_amounts_and_strip(
    monkeypatch: pytest.MonkeyPatch,
) -> pd.DataFrame:
    """Arrange this case: amounts are integer/10^4 as exact Decimals; the padded name is stripped.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch(monkeypatch, bytes_zip=_nested({"CENLIQWEB.txt": _CN}))
    return DerivativesMarketMarginScenariosReader(_SESSION).read()


def test_margin_scenarios_rescale_amounts_and_strip_names_data_is_session(
    df_out_margin_scenarios_rescale_amounts_and_strip: pd.DataFrame,
) -> None:
    """Margin scenarios rescale amounts and strip names with the data values."""
    df_out = df_out_margin_scenarios_rescale_amounts_and_strip
    assert df_out["DATA"].unique().tolist() == [_SESSION]


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("NOME_DO_FPR", ["BLBT39", "ABEV3"]),
        ("VALOR", [Decimal("38.6700"), Decimal("-1.2345")]),
        ("VERTICE_CODIGO_DA_DISTRIBUICAO", [109, 21]),
        ("ID_DO_CENARIO", [9998, 10000]),
        ("TIPO_DE_CHOQUE", ["M", "A"]),
    ],
)
def test_margin_scenarios_rescale_amounts_and_strip_reads_each_column_as_sent(
    df_out_margin_scenarios_rescale_amounts_and_strip: pd.DataFrame,
    *,
    str_col: str,
    expected: object,
) -> None:
    """Margin scenarios rescale amounts and strip with the nome do fpr values."""
    df_out = df_out_margin_scenarios_rescale_amounts_and_strip
    assert df_out[str_col].tolist() == expected


def test_margin_scenarios_rescale_amounts_option_scenario_factor_com_ajuste_is_decimal_0_0000_2(
    df_out_margin_scenarios_rescale_amounts_and_strip: pd.DataFrame,
) -> None:
    """Margin scenarios rescale amounts option scenario factor com ajuste is decimal 0 0000 2."""
    df_out = df_out_margin_scenarios_rescale_amounts_and_strip
    assert df_out["FATOR_CENARIO_OPCAO_COM_AJUSTE"].tolist() == [Decimal("0.0000")] * 2


def test_margin_scenarios_url_names_the_session() -> None:
    """The URL names CN<yymmdd>."""
    str_url = DerivativesMarketMarginScenariosReader(_SESSION).build_url()

    assert str_url.endswith("filelist=CN261207.zip")


def test_margin_scenarios_malformed_amount_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-integer amount fails loudly."""
    str_bad = _CN.replace("+00000000000386700", "+0000000000038.700")
    _patch(monkeypatch, bytes_zip=_nested({"CENLIQWEB.txt": str_bad}))

    with pytest.raises(ValueError, match="invalid literal for int"):
        DerivativesMarketMarginScenariosReader(_SESSION).read()


@pytest.fixture
def df_out_maximum_margin_flattens_one_row_per(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Each MTM becomes a row carrying its instrument; decimal commas become exact Decimals.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch(monkeypatch, bytes_zip=_nested({"MaximumTheoreticalMargin.csv": _MT}))
    return MaximumTheoreticalMarginReader(_SESSION).read()


def test_maximum_margin_flattens_one_row_per_holding_day_returns_3_rows(
    df_out_maximum_margin_flattens_one_row_per: pd.DataFrame,
) -> None:
    """Maximum margin flattens one row per holding day returns 3 rows."""
    df_out = df_out_maximum_margin_flattens_one_row_per
    int_holding_days_in_the_margin_input = 3
    assert len(df_out) == int_holding_days_in_the_margin_input


def test_maximum_margin_flattens_one_row_per_holding_day_data_is_session(
    df_out_maximum_margin_flattens_one_row_per: pd.DataFrame,
) -> None:
    """Maximum margin flattens one row per holding day data is session."""
    df_out = df_out_maximum_margin_flattens_one_row_per
    assert df_out["DATA"].unique().tolist() == [_SESSION]


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("IDENTIFICACAO_DO_INSTRUMENTO", ["10000001", "10000001", "10000002"]),
        ("HOLDING_DAY", [1, 2, 1]),
        ("PRECO_DE_REFERENCIA", [Decimal("12.3456"), Decimal("12.3456"), Decimal("0")]),
        ("CODIGO_DE_NEGOCIACAO", ["PETR4", "PETR4", "BRL"]),
    ],
)
def test_maximum_margin_flattens_one_reads_each_column_as_sent(
    df_out_maximum_margin_flattens_one_row_per: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Maximum margin flattens one reads each column as sent."""
    df_out = df_out_maximum_margin_flattens_one_row_per
    assert df_out[str_col].tolist() == expected


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1", Decimal("1.5")),
        ("MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1", Decimal("-2.25")),
    ],
)
def test_maximum_margin_flattens_one_reads_each_expected_value(
    df_out_maximum_margin_flattens_one_row_per: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Maximum margin flattens one reads each expected value."""
    df_out = df_out_maximum_margin_flattens_one_row_per
    assert df_out[str_col].iloc[0] == expected


def test_maximum_margin_flattens_one_margem_teorica_maxima_comprada_phi1_is_false_true_true(
    df_out_maximum_margin_flattens_one_row_per: pd.DataFrame,
) -> None:
    """Maximum margin flattens one margem teorica maxima comprada phi1 is false true true."""
    df_out = df_out_maximum_margin_flattens_one_row_per
    assert df_out["MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1"].isna().tolist() == [False, True, True]


@pytest.mark.parametrize(
    "str_text",
    [
        "",
        "2026-12-07;maximumTheoreticalMargin;1\nMTM;1;;;1;1;\n",
        "2026-12-07;maximumTheoreticalMargin;1\nINSTRUMENT;1;8;BVMF;0\n",
        "2026-12-07;maximumTheoreticalMargin\n",
    ],
)
def test_maximum_margin_malformed_file_raises(
    monkeypatch: pytest.MonkeyPatch, *, str_text: str
) -> None:
    """A missing header, an orphan MTM or a short record fails loudly."""
    _patch(monkeypatch, bytes_zip=_nested({"MaximumTheoreticalMargin.csv": str_text}))
    with pytest.raises(
        ValueError, match=r"first line is not a 3-field header|line 2: unexpected record"
    ):
        MaximumTheoreticalMarginReader(_SESSION).read()


@pytest.fixture
def df_out_indicators_read_latest_snapshot_with_typed(
    monkeypatch: pytest.MonkeyPatch,
) -> pd.DataFrame:
    """Arrange the case below.

    The snapshot with the greatest CreDtAndTm wins; decimal-place counts are Int64.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _patch(
        monkeypatch,
        bytes_zip=_nested(
            {
                "BVBG.029.02_a.xml": _xml(
                    "2026-12-07T00:19:00", list_records=[_ind("1", str_desc="OLD")]
                ),
                "BVBG.029.02_b.xml": _xml(
                    "2026-12-07T18:40:26",
                    list_records=[
                        _ind("200000182500", str_desc="RTRENT3AJ"),
                        _ind("2", str_desc="X"),
                    ],
                ),
            }
        ),
    )
    return InstrumentsFileIndicatorsReader(_SESSION).read()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [("OTHR_ID", ["200000182500", "2"]), ("DCML_PRCSN", [2, 2]), ("ASST", ["FFN", "FFN"])],
)
def test_indicators_read_latest_snapshot_with_typed_counts_reads_each_column_as_sent(
    df_out_indicators_read_latest_snapshot_with_typed: pd.DataFrame,
    *,
    str_col: str,
    expected: object,
) -> None:
    """Indicators read latest snapshot with typed counts reads each column as sent."""
    df_out = df_out_indicators_read_latest_snapshot_with_typed
    assert df_out[str_col].tolist() == expected


def test_indicators_read_latest_snapshot_with_typed_counts_rpt_dt_is_session(
    df_out_indicators_read_latest_snapshot_with_typed: pd.DataFrame,
) -> None:
    """Indicators read latest snapshot with typed counts rpt dt is session."""
    df_out = df_out_indicators_read_latest_snapshot_with_typed
    assert df_out["RPT_DT"].unique().tolist() == [_SESSION]


def test_indicators_read_latest_snapshot_mtrty_is_typed_int64(
    df_out_indicators_read_latest_snapshot_with_typed: pd.DataFrame,
) -> None:
    """Indicators read latest snapshot mtrty is typed int64."""
    df_out = df_out_indicators_read_latest_snapshot_with_typed
    assert str(df_out["MTRTY"].dtype) == "Int64"


def test_indicators_read_latest_snapshot_with_ecnc_ind_desc_of_the_first_row_is_rtrent3aj(
    df_out_indicators_read_latest_snapshot_with_typed: pd.DataFrame,
) -> None:
    """Indicators read latest snapshot with ecnc ind desc of the first row is rtrent3aj."""
    df_out = df_out_indicators_read_latest_snapshot_with_typed
    assert df_out["ECNC_IND_DESC"].iloc[0] == "RTRENT3AJ"


def test_indicators_url_names_ii_file() -> None:
    """The download URL names II<yymmdd>."""
    assert InstrumentsFileIndicatorsReader(_SESSION).build_url().endswith("filelist=II261207.zip")
