"""Tests for the margin scenarios (CN), maximum theoretical margin (MT) and indicator (II) readers.

Each fixture is a small excerpt of the real 2026-12-07 file, kept in its real shape: a ZIP holding
a ZIP holding the member. The download is faked offline.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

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
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        for str_name, str_text in dict_members.items():
            zip_inner.writestr(str_name, str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("inner.zip", buf_inner.getvalue())
    return buf_outer.getvalue()


def _patch(monkeypatch: pytest.MonkeyPatch, *, bytes_zip: bytes) -> None:
    """Make the download seam write ``bytes_zip`` instead of hitting the network."""

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:  # noqa: ARG001
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(bytes_zip)
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_margin_scenarios_rescale_amounts_and_strip_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """Amounts are integer/10^4 as exact Decimals; the padded name is stripped."""
    _patch(monkeypatch, bytes_zip=_nested({"CENLIQWEB.txt": _CN}))
    df_out = DerivativesMarketMarginScenariosReader(_SESSION).read()

    assert df_out["DATA"].unique().tolist() == [_SESSION]
    assert df_out["NOME_DO_FPR"].tolist() == ["BLBT39", "ABEV3"]
    assert df_out["VALOR"].tolist() == [Decimal("38.6700"), Decimal("-1.2345")]
    assert df_out["FATOR_CENARIO_OPCAO_COM_AJUSTE"].tolist() == [Decimal("0.0000")] * 2
    assert df_out["VERTICE_CODIGO_DA_DISTRIBUICAO"].tolist() == [109, 21]
    assert df_out["ID_DO_CENARIO"].tolist() == [9998, 10000]
    assert df_out["TIPO_DE_CHOQUE"].tolist() == ["M", "A"]


def test_margin_scenarios_url_and_malformed_amount(monkeypatch: pytest.MonkeyPatch) -> None:
    """The URL names CN<yymmdd>; a non-integer amount fails loudly."""
    assert (
        DerivativesMarketMarginScenariosReader(_SESSION)
        .build_url()
        .endswith("filelist=CN261207.zip")
    )
    str_bad = _CN.replace("+00000000000386700", "+0000000000038.700")
    _patch(monkeypatch, bytes_zip=_nested({"CENLIQWEB.txt": str_bad}))
    with pytest.raises(ValueError, match="invalid literal for int"):
        DerivativesMarketMarginScenariosReader(_SESSION).read()


def test_maximum_margin_flattens_one_row_per_holding_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each MTM becomes a row carrying its instrument; decimal commas become exact Decimals."""
    _patch(monkeypatch, bytes_zip=_nested({"MaximumTheoreticalMargin.csv": _MT}))
    df_out = MaximumTheoreticalMarginReader(_SESSION).read()

    assert len(df_out) == 3
    assert df_out["DATA"].unique().tolist() == [_SESSION]
    assert df_out["IDENTIFICACAO_DO_INSTRUMENTO"].tolist() == ["10000001", "10000001", "10000002"]
    assert df_out["HOLDING_DAY"].tolist() == [1, 2, 1]
    assert df_out["PRECO_DE_REFERENCIA"].tolist() == [
        Decimal("12.3456"),
        Decimal("12.3456"),
        Decimal("0"),
    ]
    assert df_out["MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1"].iloc[0] == Decimal("1.5")
    assert df_out["MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1"].iloc[0] == Decimal("-2.25")
    assert df_out["MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1"].isna().tolist() == [False, True, True]
    assert df_out["CODIGO_DE_NEGOCIACAO"].tolist() == ["PETR4", "PETR4", "BRL"]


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


def test_indicators_read_latest_snapshot_with_typed_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The snapshot with the greatest CreDtAndTm wins; decimal-place counts are Int64."""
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
    df_out = InstrumentsFileIndicatorsReader(_SESSION).read()

    assert df_out["OTHR_ID"].tolist() == ["200000182500", "2"]
    assert df_out["RPT_DT"].unique().tolist() == [_SESSION]
    assert df_out["DCML_PRCSN"].tolist() == [2, 2]
    assert str(df_out["MTRTY"].dtype) == "Int64"
    assert df_out["ECNC_IND_DESC"].iloc[0] == "RTRENT3AJ"
    assert df_out["ASST"].tolist() == ["FFN", "FFN"]


def test_indicators_url_names_ii_file() -> None:
    """The download URL names II<yymmdd>."""
    assert InstrumentsFileIndicatorsReader(_SESSION).build_url().endswith("filelist=II261207.zip")
