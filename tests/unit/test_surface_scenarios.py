"""Unit tests for ``SurfaceScenariosReader`` (range responses mocked, no network)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import re
from urllib import error
import zipfile

import pandas as pd
import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3.search_trading_session import SurfaceScenariosReader, surface_scenarios as mod


def _member_text(int_fpr: int) -> bytes:
    """Two scenarios x days 0 and 1; day 0 repeats across scenarios."""
    list_lines = ["01;07/12/2026"]
    for int_scn in (1, 2):
        for int_day in (0, 1):
            for str_delta in ("0,01", "0,50"):
                phi = "0,3000" if int_day == 0 else f"0,{int_scn}{int_day}00"
                list_lines.append(
                    f"02;{int_fpr};{int_scn};2;{int_day};{str_delta};11;9;{phi};0,0000"
                )
    return ("\n".join(list_lines) + "\n").encode()


@pytest.fixture
def ranges(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve the zip by byte range; returns the Range headers requested."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for int_fpr in (10, 20):
            zf.writestr(f"SCENARIO_SURFACE_P0000_FPR_{int_fpr}.txt", _member_text(int_fpr))
    bytes_zip = buf.getvalue()
    list_seen: list[str] = []

    def fake(
        str_url: str, *, str_range: str, int_timeout_s: int
    ) -> tuple[int, dict[str, str], bytes]:
        list_seen.append(str_range)
        n = len(bytes_zip)
        m = re.fullmatch(r"bytes=(-?)(\d+)(?:-(\d+))?", str_range)
        if m.group(1):
            start, end = max(n - int(m.group(2)), 0), n - 1
        else:
            start, end = int(m.group(2)), min(int(m.group(3)), n - 1)
        return 206, {"content-range": f"bytes {start}-{end}/{n}"}, bytes_zip[start : end + 1]

    monkeypatch.setattr(remote_zip, "_get_range", fake)
    return list_seen


def test_build_url_uses_yymmdd() -> None:
    """Build url uses yymmdd."""
    assert (
        SurfaceScenariosReader(date(2026, 12, 7))
        .build_url()
        .endswith("/RISCO/CenariosTipoSuperficie261207.zip")
    )


@pytest.fixture
def df_out_read_day0_returns_only_first_scenario(ranges: list[str]) -> pd.DataFrame:
    """Arrange this case: read day0 returns only first scenario day0 as decimal.

    Parameters
    ----------
    ranges : list[str]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return SurfaceScenariosReader(date(2026, 12, 7)).read_day0([10])


def test_read_day0_returns_only_first_scenario_day0_as_decimal_with_2_rows(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as decimal with 2 rows."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert len(df_out) == 2


def test_read_day0_returns_only_first_scenario_day0_as_with_dia_do_holding_period(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as with dia do holding period."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert set(df_out["DIA_DO_HOLDING_PERIOD"]) == {0}


def test_read_day0_returns_only_first_scenario_with_valor_em_phi1_of_the_first_row(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario with valor em phi1 of the first row."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert df_out["VALOR_EM_PHI1"].iloc[0] == Decimal("0.3000")


def test_read_day0_returns_only_first_with_delta_preco_de_exercicio_of_the_second(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first with delta preco de exercicio of the second."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert df_out["DELTA_PRECO_DE_EXERCICIO"].iloc[1] == Decimal("0.50")


def test_read_day0_returns_only_first_scenario_day0_as_with_data_of_the_first_row(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as with data of the first row."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert df_out["DATA"].iloc[0] == date(2026, 12, 7)


def test_read_day0_returns_only_first_scenario_day0_as_decimal_with_the_url(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as decimal with the url."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert {"url", "content_hash"} <= set(df_out.columns)


def test_read_defaults_to_every_factor(ranges: list[str]) -> None:
    """Read defaults to every factor."""
    df_out = SurfaceScenariosReader(date(2026, 12, 7)).read()
    assert sorted(set(df_out["ID_DO_FPR"])) == [10, 20]


def test_read_day0_unknown_factor_raises(ranges: list[str]) -> None:
    """Read day0 unknown factor raises."""
    with pytest.raises(KeyError):
        SurfaceScenariosReader(date(2026, 12, 7)).read_day0([999])


@pytest.fixture
def list_frames_iter_scenarios_streams_every_row_in(ranges: list[str]) -> list:
    """Arrange this case: iter scenarios streams every row in chunks.

    Parameters
    ----------
    ranges : list[str]
        Input of the arrangement.

    Returns
    -------
    list
        list_frames, as arranged.
    """
    return list(SurfaceScenariosReader(date(2026, 12, 7)).iter_scenarios([20], rows_per_chunk=3))


def test_iter_scenarios_streams_every_row_in_chunks_checking_len_f_for_f_in(
    list_frames_iter_scenarios_streams_every_row_in: list,
) -> None:
    """Iter scenarios streams every row in chunks checking len f for f in."""
    list_frames = list_frames_iter_scenarios_streams_every_row_in

    assert [len(f) for f in list_frames] == [3, 3, 2]


def test_iter_scenarios_streams_every_row_in_chunks_checking_sum_len_f_for_f(
    list_frames_iter_scenarios_streams_every_row_in: list,
) -> None:
    """Iter scenarios streams every row in chunks checking sum len f for f."""
    list_frames = list_frames_iter_scenarios_streams_every_row_in

    assert sum(len(f) for f in list_frames) == 8


@pytest.fixture
def df_out_iter_scenarios_filters_days(ranges: list[str]) -> pd.DataFrame:
    """Arrange this case: iter scenarios filters days.

    Parameters
    ----------
    ranges : list[str]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    list_frames = list(SurfaceScenariosReader(date(2026, 12, 7)).iter_scenarios([10], days=[1]))
    return list_frames[0]


def test_iter_scenarios_filters_days_with_dia_do_holding_period(
    df_out_iter_scenarios_filters_days: pd.DataFrame,
) -> None:
    """Iter scenarios filters days with dia do holding period."""
    df_out = df_out_iter_scenarios_filters_days

    assert set(df_out["DIA_DO_HOLDING_PERIOD"]) == {1}


def test_iter_scenarios_filters_days_with_id_do_cenario(
    df_out_iter_scenarios_filters_days: pd.DataFrame,
) -> None:
    """Iter scenarios filters days with id do cenario."""
    df_out = df_out_iter_scenarios_filters_days

    assert set(df_out["ID_DO_CENARIO"]) == {1, 2}


@pytest.fixture
def df_out_list_factors_joins_names_and_status(
    ranges: list[str], *, monkeypatch: pytest.MonkeyPatch
) -> pd.DataFrame:
    """Arrange this case: list factors joins names and status.

    Parameters
    ----------
    ranges : list[str]
        Input of the arrangement.
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    monkeypatch.setattr(SurfaceScenariosReader, "_fp_names", lambda self: {10: "VLRAPT4"})
    return SurfaceScenariosReader(date(2026, 12, 7)).list_factors()


def test_list_factors_joins_names_and_status_with_name_of_the_first_row(
    df_out_list_factors_joins_names_and_status: pd.DataFrame,
) -> None:
    """List factors joins names and status with name of the first row."""
    df_out = df_out_list_factors_joins_names_and_status

    assert df_out["NAME"].iloc[0] == "VLRAPT4"


def test_list_factors_joins_names_and_status_with_the_name_values(
    df_out_list_factors_joins_names_and_status: pd.DataFrame,
) -> None:
    """List factors joins names and status with the name values."""
    df_out = df_out_list_factors_joins_names_and_status

    assert df_out["NAME"].isna().tolist() == [False, True]


def test_list_factors_joins_names_and_status_with_the_name_status_values(
    df_out_list_factors_joins_names_and_status: pd.DataFrame,
) -> None:
    """List factors joins names and status with the name status values."""
    df_out = df_out_list_factors_joins_names_and_status

    assert df_out["NAME_STATUS"].tolist() == ["OK", "NOT_IN_FP"]


def test_list_factors_joins_names_and_status_with_compressed_bytes(
    df_out_list_factors_joins_names_and_status: pd.DataFrame,
) -> None:
    """List factors joins names and status with compressed bytes."""
    df_out = df_out_list_factors_joins_names_and_status

    assert df_out["COMPRESSED_BYTES"].gt(0).all()


def _wrapped_timeout() -> OSError:
    """Build what ``download_file`` raises on a connect timeout: OSError from a URLError."""
    try:
        raise OSError("Failed to download") from error.URLError(TimeoutError("timed out"))
    except OSError as cls_err:
        return cls_err


@pytest.fixture
def df_out_list_factors_fp_failure_keeps_name(
    ranges: list[str], *, monkeypatch: pytest.MonkeyPatch, cls_err: Exception
) -> pd.DataFrame:
    """Arrange this case: list factors fp failure keeps name null.

    Parameters
    ----------
    ranges : list[str]
        Input of the arrangement.
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    cls_err : Exception
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """

    def boom(self: object) -> dict[int, str]:
        raise cls_err

    monkeypatch.setattr(SurfaceScenariosReader, "_fp_names", boom)
    return SurfaceScenariosReader(date(2026, 12, 7)).list_factors()


@pytest.mark.parametrize(
    ("cls_err", "str_status"),
    [
        (TimeoutError("x"), "FP_TIMEOUT"),
        (_wrapped_timeout(), "FP_TIMEOUT"),
        (OSError("Failed: <urlopen error timed out>"), "FP_HTTP_ERROR"),
        (OSError("status 500"), "FP_HTTP_ERROR"),
        (zipfile.BadZipFile("bad"), "FP_PARSE_ERROR"),
    ],
)
def test_list_factors_fp_failure_keeps_name_null_with_name(
    df_out_list_factors_fp_failure_keeps_name: pd.DataFrame, *, str_status: str, cls_err: Exception
) -> None:
    """List factors fp failure keeps name null with name."""
    df_out = df_out_list_factors_fp_failure_keeps_name

    assert df_out["NAME"].isna().all()


@pytest.mark.parametrize(
    ("cls_err", "str_status"),
    [
        (TimeoutError("x"), "FP_TIMEOUT"),
        (_wrapped_timeout(), "FP_TIMEOUT"),
        (OSError("Failed: <urlopen error timed out>"), "FP_HTTP_ERROR"),
        (OSError("status 500"), "FP_HTTP_ERROR"),
        (zipfile.BadZipFile("bad"), "FP_PARSE_ERROR"),
    ],
)
def test_list_factors_fp_failure_keeps_name_null_with_name_status(
    df_out_list_factors_fp_failure_keeps_name: pd.DataFrame, *, str_status: str, cls_err: Exception
) -> None:
    """List factors fp failure keeps name null with name status."""
    df_out = df_out_list_factors_fp_failure_keeps_name

    assert set(df_out["NAME_STATUS"]) == {str_status}


def test_list_factors_on_fp_error_raise(
    ranges: list[str], *, monkeypatch: pytest.MonkeyPatch
) -> None:
    """List factors on fp error raise."""

    def boom(self: object) -> dict[int, str]:
        raise TimeoutError("slow")

    monkeypatch.setattr(SurfaceScenariosReader, "_fp_names", boom)
    with pytest.raises(TimeoutError):
        SurfaceScenariosReader(date(2026, 12, 7), on_fp_error="raise").list_factors()


def test_invalid_on_fp_error_rejected() -> None:
    """Invalid on fp error rejected."""
    with pytest.raises(ValueError, match="on_fp_error"):
        SurfaceScenariosReader(date(2026, 12, 7), on_fp_error="ignore")


def test_fp_download_uses_300s_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fp download uses 300s timeout."""
    dict_seen: dict[str, object] = {}

    def fake_download(str_url: str, *, path_dest: object, **kw: object) -> None:
        dict_seen.update(kw)
        raise TimeoutError("timed out")

    monkeypatch.setattr(mod, "download_file", fake_download)
    with pytest.raises(TimeoutError):
        SurfaceScenariosReader(date(2026, 12, 7))._fp_names()
    assert dict_seen["int_timeout_s"] == 300
    assert dict_seen["cls_retry_policy"].int_max_attempts == 3


def test_fp_names_join_the_columns_the_fp_reader_publishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A real-shaped FP file yields the id-to-name map: the join reads the published names."""
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zf:
        zf.writestr(
            "FatoresPrimitivosRisco.txt",
            "01;07/12/2026\n02;1422;VLRAPT4;2;1;BVMF;200000008810;8;0;0;0\n",
        )
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zf:
        zf.writestr("FP261207.zip", buf_inner.getvalue())

    def fake_download(str_url: str, *, path_dest: Path, **kw: object) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr(mod, "download_file", fake_download)

    assert SurfaceScenariosReader(date(2026, 12, 7))._fp_names() == {1422: "VLRAPT4"}


def test_iter_scenarios_stamps_every_chunk_with_url_member_and_time(ranges: list[str]) -> None:
    """Every streamed chunk carries url, member and collection time, and no content hash."""
    reader = SurfaceScenariosReader(date(2026, 12, 7))
    list_frames = list(reader.iter_scenarios([10, 20], rows_per_chunk=3))
    assert len(list_frames) == 6
    df_all = pd.concat(list_frames, ignore_index=True)
    assert set(df_all["url"]) == {reader.build_url()}
    assert set(df_all["member"]) == {
        "SCENARIO_SURFACE_P0000_FPR_10.txt",
        "SCENARIO_SURFACE_P0000_FPR_20.txt",
    }
    assert (
        df_all["member"].str.extract(r"_FPR_(\d+)")[0].astype(int) == df_all["ID_DO_FPR"]
    ).all()
    assert df_all["content_hash"].isna().all()
    assert df_all["updated_at"].dt.tz is not None
    assert len(set(df_all["updated_at"])) == 1
    assert len(set(df_all["ingestion_run_id"])) == 1
    assert {"source_key", "package_version"} <= set(df_all.columns)
    assert list(df_all.columns[:11]) == list(mod.SURFACE_SCENARIOS.tuple_required)


def test_iter_scenarios_runs_differ_between_calls(ranges: list[str]) -> None:
    """Two calls are two ingestion runs."""
    reader = SurfaceScenariosReader(date(2026, 12, 7))
    str_a = next(reader.iter_scenarios([10]))["ingestion_run_id"].iloc[0]
    str_b = next(reader.iter_scenarios([10]))["ingestion_run_id"].iloc[0]
    assert str_a != str_b
