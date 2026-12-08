"""Tests for the price report reader (BVBG.086.01, ``PR{yymmdd}.zip``).

The archive is built in-test as the real envelope (a ZIP holding a ZIP holding the XML), from the
field table of *Catálogo de Mensagens e Arquivos — Preços e Índices* v1.3. The real file could not
be downloaded when this reader was written (B3's endpoint answered 524/500), so these records are
modelled on the catalog and **not** an excerpt of ``PR{yymmdd}.zip``; replace them with one once it
is reachable.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.config.contracts import PRICE_REPORT
import opendata_b3._internal.utils.http_downloader as http_downloader
from opendata_b3.search_trading_session import PriceReportReader


_SESSION = date(2026, 12, 4)

_HEADER = (
    '<?xml version="1.0" encoding="utf-8" ?>\n'
    '<Document xmlns="urn:bvmf.052.01.xsd"><BizFileHdr><Xchg><BizGrpDesc><BizGrpDtls>'
    "<TtlNbOfMsg>3</TtlNbOfMsg><BizGrpTp>BVBG.086.01</BizGrpTp>"
    "<CreDtAndTm>2026-12-04T19:00:00</CreDtAndTm></BizGrpDtls></BizGrpDesc>"
    "</Xchg></BizFileHdr><BizGrp>"
)

_EQUITY = """<Document><PricRpt>
<TradDt><Dt>2026-12-04</Dt></TradDt>
<SctyId><TckrSymb>PETR4</TckrSymb></SctyId>
<FinInstrmId><OthrId><Id>200000011</Id><Tp><Prtry>8</Prtry></Tp></OthrId>
<PlcOfListg><MktIdrCd>BVMF</MktIdrCd></PlcOfListg></FinInstrmId>
<TradDtls><TradQty>123456</TradQty></TradDtls>
<FinInstrmAttrbts><MktDataStrmId>RLP</MktDataStrmId>
<NtlFinVol Ccy="BRL">1234567.89</NtlFinVol>
<FinInstrmQty>1000</FinInstrmQty>
<BestBidPric Ccy="BRL">38.10</BestBidPric>
<FrstPric Ccy="BRL">38.00</FrstPric>
<MinPric Ccy="BRL">37.90</MinPric>
<MaxPric Ccy="BRL">38.50</MaxPric>
<TradAvrgPric Ccy="BRL">38.123456789012</TradAvrgPric>
<LastPric Ccy="BRL">38.20</LastPric>
<RglrTxsQty>120</RglrTxsQty>
<OscnPctg>-1.25</OscnPctg>
</FinInstrmAttrbts></PricRpt></Document>"""

_FUTURE = """<Document><PricRpt>
<TradDt><Dt>2026-12-04</Dt></TradDt>
<SctyId><TckrSymb>DOLF27</TckrSymb></SctyId>
<FinInstrmId><OthrId><Id>300000022</Id><Tp><Prtry>8</Prtry></Tp></OthrId>
<PlcOfListg><MktIdrCd>BVMF</MktIdrCd></PlcOfListg></FinInstrmId>
<TradDtls><DaysToSttlm>0030</DaysToSttlm></TradDtls>
<FinInstrmAttrbts><OpnIntrst>4321</OpnIntrst>
<AdjstdQt Ccy="BRL">5400.500</AdjstdQt>
<AdjstdQtStin>1</AdjstdQtStin>
<PrvsAdjstdQt Ccy="BRL">5390.000</PrvsAdjstdQt>
<PrvsAdjstdQtStin>1</PrvsAdjstdQtStin>
<VartnPts Ccy="BRL">10.5</VartnPts>
</FinInstrmAttrbts></PricRpt></Document>"""

_BARE = """<Document><PricRpt>
<TradDt><Dt>2026-12-04</Dt></TradDt>
<SctyId><TckrSymb>XPTO3F</TckrSymb></SctyId>
<FinInstrmId><OthrId><Id>400000033</Id><Tp><Prtry>8</Prtry></Tp></OthrId>
<PlcOfListg><MktIdrCd>BVMF</MktIdrCd></PlcOfListg></FinInstrmId>
<FinInstrmAttrbts/></PricRpt></Document>"""


def _archive(str_records: str) -> bytes:
    """Return a ``PR.zip`` (a ZIP holding a ZIP holding the XML) around the given records."""
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as cls_inner:
        cls_inner.writestr("PR261204.xml", f"{_HEADER}{str_records}</BizGrp></Document>")
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as cls_outer:
        cls_outer.writestr("PR261204.zip", buf_inner.getvalue())
    return buf_outer.getvalue()


def _serve(monkeypatch: pytest.MonkeyPatch, bytes_zip: bytes) -> None:
    """Patch the download seam to drop ``bytes_zip`` where the reader expects the archive."""

    def _fake_download(str_url: str, path_dest: Path, int_timeout_s: int = 0) -> Path:  # noqa: ARG001
        path_dest.write_bytes(bytes_zip)
        return path_dest

    monkeypatch.setattr(http_downloader, "download_file", _fake_download)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the three-record sample archive."""
    _serve(monkeypatch, _archive(_EQUITY + _FUTURE + _BARE))


def test_build_url_is_date_addressed() -> None:
    """The download URL carries the session date as ``PR{yymmdd}.zip``."""
    assert PriceReportReader(_SESSION).build_url().endswith("filelist=PR261204.zip")


def test_read_yields_one_row_per_record_and_stamps_provenance(_patch_download: None) -> None:
    """Each ``PricRpt`` is one row, dated, identified and stamped."""
    df_out = PriceReportReader(_SESSION).read()

    assert df_out["TCKR_SYMB"].tolist() == ["PETR4", "DOLF27", "XPTO3F"]
    assert (df_out["TRAD_DT"] == _SESSION).all()
    assert (df_out["source_key"] == "price_report").all()
    for str_col in PRICE_REPORT.PROVENANCE_COLUMNS:
        assert str_col in df_out.columns
    for str_col in PRICE_REPORT.tuple_required:
        assert df_out[str_col].notna().all(), str_col


def test_amounts_and_quantities_are_exact_decimals(_patch_download: None) -> None:
    """Prices, volumes and quantities are ``Decimal`` and keep every digit the source sent."""
    df_out = PriceReportReader(_SESSION).read()

    for str_col in PriceReportReader.list_decimal_cols:
        assert all(isinstance(val, Decimal) for val in df_out[str_col].dropna()), str_col
    assert df_out.loc[0, "TRAD_AVRG_PRIC"] == Decimal("38.123456789012")
    assert df_out.loc[0, "OSCN_PCTG"] == Decimal("-1.25")
    assert df_out.loc[1, "ADJSTD_QT"] == Decimal("5400.500")


def test_each_amount_carries_its_currency_as_a_code(_patch_download: None) -> None:
    """``<COL>_CCY`` is the attribute, not the element text, and is null with its amount."""
    df_out = PriceReportReader(_SESSION).read()

    list_ccy = [str_col for str_col in df_out.columns if str_col.endswith("_CCY")]
    assert list_ccy
    for str_col in list_ccy:
        series_present = df_out[str_col.removesuffix("_CCY")].notna()
        assert (df_out.loc[series_present, str_col] == "BRL").all(), str_col
        assert df_out.loc[~series_present, str_col].isna().all(), str_col
    assert df_out["MIN_PRIC_CCY"].tolist()[0] == "BRL"
    assert df_out["ADJSTD_QT_CCY"].tolist()[1] == "BRL"


def test_fields_a_record_omits_stay_null(_patch_download: None) -> None:
    """Optional (``[0..1]``) fields missing from a record are null on its row only."""
    df_out = PriceReportReader(_SESSION).read()

    assert df_out["OPN_INTRST"].isna().tolist() == [True, False, True]
    assert df_out["DAYS_TO_STTLM"].tolist()[1] == "0030"
    assert df_out["DAYS_TO_STTLM"].isna().tolist() == [True, False, True]
    assert df_out.loc[2, ["LAST_PRIC", "TRAD_QTY", "MKT_DATA_STRM_ID"]].isna().all()


def test_a_file_with_no_record_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A session file with zero ``PricRpt`` is a bad download, not an empty session."""
    _serve(monkeypatch, _archive(""))

    with pytest.raises(ValueError, match="no PricRpt"):
        PriceReportReader(_SESSION).read()
