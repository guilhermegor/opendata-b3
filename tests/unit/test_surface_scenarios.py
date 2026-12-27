"""Unit tests for ``SurfaceScenariosReader`` (range responses mocked, no network)."""

from __future__ import annotations

import contextlib
from datetime import date
from decimal import Decimal
from functools import partial
import itertools
from pathlib import Path
from urllib import error
import zipfile

from _fakes import answer_range, raising, zip_bytes
import pandas as pd
import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3.search_trading_session import SurfaceScenariosReader, surface_scenarios as mod


def _member_line(int_fpr: int, *, int_scn: int, int_day: int, str_delta: str) -> str:
    """Build one surface record; day 0 repeats across scenarios.

    Parameters
    ----------
    int_fpr : int
        Risk factor id.
    int_scn : int
        Scenario id.
    int_day : int
        Holding day.
    str_delta : str
        Delta, with a decimal comma.

    Returns
    -------
    str
        The record.
    """
    str_phi = "0,3000" if int_day == 0 else f"0,{int_scn}{int_day}00"
    return f"02;{int_fpr};{int_scn};2;{int_day};{str_delta};11;9;{str_phi};0,0000"


def _member_text(int_fpr: int) -> bytes:
    """Two scenarios x days 0 and 1; day 0 repeats across scenarios."""
    list_lines = [
        _member_line(int_fpr, int_scn=int_scn, int_day=int_day, str_delta=str_delta)
        for int_scn, int_day, str_delta in itertools.product((1, 2), (0, 1), ("0,01", "0,50"))
    ]
    return ("\n".join(["01;07/12/2026", *list_lines]) + "\n").encode()


@pytest.fixture
def ranges(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve the zip by byte range; returns the Range headers requested."""
    bytes_zip = zip_bytes(
        {
            f"SCENARIO_SURFACE_P0000_FPR_{int_fpr}.txt": _member_text(int_fpr)
            for int_fpr in (10, 20)
        }
    )
    list_seen: list[str] = []
    monkeypatch.setattr(
        remote_zip, "_get_range", partial(answer_range, bytes_zip=bytes_zip, list_ranges=list_seen)
    )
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


def test_read_day0_returns_only_first_sscenario_day0_as_decimal_with_2_rows(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as decimal with 2 rows."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert len(df_out) == 2


def test_read_day0_returns_only_first_sscenario_day0_as_with_dia_do_holding_period(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as with dia do holding period."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert set(df_out["DIA_DO_HOLDING_PERIOD"]) == {0}


def test_read_day0_returns_only_first_sscenario_with_valor_em_phi1_of_the_first_row(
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


def test_read_day0_returns_only_first_sscenario_day0_as_with_data_of_the_first_row(
    df_out_read_day0_returns_only_first_scenario: pd.DataFrame,
) -> None:
    """Read day0 returns only first scenario day0 as with data of the first row."""
    df_out = df_out_read_day0_returns_only_first_scenario

    assert df_out["DATA"].iloc[0] == date(2026, 12, 7)


def test_read_day0_returns_only_first_sscenario_day0_as_decimal_stamps_the_url(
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


def test_iter_scenarios_chunks_by_the_requested_size(
    list_frames_iter_scenarios_streams_every_row_in: list,
) -> None:
    """Iter scenarios streams every row in chunks checking len f for f in."""
    list_frames = list_frames_iter_scenarios_streams_every_row_in

    assert [len(f) for f in list_frames] == [3, 3, 2]


def test_iter_scenarios_yields_all_eight_rows(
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


def test_iter_sscenarios_filters_days_with_dia_do_holding_period(
    df_out_iter_scenarios_filters_days: pd.DataFrame,
) -> None:
    """Iter scenarios filters days with dia do holding period."""
    df_out = df_out_iter_scenarios_filters_days

    assert set(df_out["DIA_DO_HOLDING_PERIOD"]) == {1}


def test_iter_scenarios_filters_days_with_id_do_scenario(
    df_out_iter_scenarios_filters_days: pd.DataFrame,
) -> None:
    """Iter scenarios filters days with scenario id."""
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
    cls_error = OSError("Failed to download")
    cls_error.__cause__ = error.URLError(TimeoutError("timed out"))
    return cls_error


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
    monkeypatch.setattr(SurfaceScenariosReader, "_fp_names", raising(cls_err))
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
    monkeypatch.setattr(SurfaceScenariosReader, "_fp_names", raising(TimeoutError("slow")))

    with pytest.raises(TimeoutError):
        SurfaceScenariosReader(date(2026, 12, 7), on_fp_error="raise").list_factors()


def test_invalid_on_fp_error_rejected() -> None:
    """Invalid on fp error rejected."""
    with pytest.raises(ValueError, match="on_fp_error"):
        SurfaceScenariosReader(date(2026, 12, 7), on_fp_error="ignore")


def _record_and_time_out(_str_url: str, *, dict_seen: dict[str, object], **kwargs: object) -> None:
    """Keep the download options, then time out.

    Parameters
    ----------
    _str_url : str
        Requested URL.
    dict_seen : dict[str, object]
        Receives the keyword arguments.
    **kwargs : object
        Keyword arguments of the download seam.

    Raises
    ------
    TimeoutError
        Always.
    """
    dict_seen.update(kwargs)
    raise TimeoutError("timed out")


def test_fp_download_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """A timed out FP download surfaces."""
    monkeypatch.setattr(mod, "download_file", raising(TimeoutError("timed out")))

    with pytest.raises(TimeoutError):
        SurfaceScenariosReader(date(2026, 12, 7))._fp_names()


@pytest.fixture
def dict_fp_download_options(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Capture what the FP download asks the seam for.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    dict[str, object]
        The keyword arguments.
    """
    dict_seen: dict[str, object] = {}
    monkeypatch.setattr(mod, "download_file", partial(_record_and_time_out, dict_seen=dict_seen))
    with contextlib.suppress(TimeoutError):
        SurfaceScenariosReader(date(2026, 12, 7))._fp_names()
    return dict_seen


def test_fp_download_uses_300s_timeout(dict_fp_download_options: dict[str, object]) -> None:
    """Fp download uses 300s timeout."""
    assert dict_fp_download_options["int_timeout_s"] == 300


def test_fp_download_allows_three_attempts(dict_fp_download_options: dict[str, object]) -> None:
    """Fp download allows three attempts."""
    assert dict_fp_download_options["cls_retry_policy"].int_max_attempts == 3


def _write_bytes(_str_url: str, *, path_dest: Path, bytes_body: bytes, **_kwargs: object) -> Path:
    """Write ``bytes_body`` where the reader's own ``download_file`` was asked to.

    Parameters
    ----------
    _str_url : str
        Requested URL.
    path_dest : Path
        Destination file.
    bytes_body : bytes
        Body written.
    **_kwargs : object
        Other options of the seam.

    Returns
    -------
    Path
        ``path_dest``.
    """
    path_dest.write_bytes(bytes_body)
    return path_dest


def test_fp_names_join_the_columns_the_fp_reader_publishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A real-shaped FP file yields the id-to-name map: the join reads the published names."""
    bytes_inner = zip_bytes(
        {
            "FatoresPrimitivosRisco.txt": (
                "01;07/12/2026\n02;1422;VLRAPT4;2;1;BVMF;200000008810;8;0;0;0\n"
            )
        }
    )
    bytes_outer = zip_bytes({"FP261207.zip": bytes_inner})
    monkeypatch.setattr(mod, "download_file", partial(_write_bytes, bytes_body=bytes_outer))

    assert SurfaceScenariosReader(date(2026, 12, 7))._fp_names() == {1422: "VLRAPT4"}


@pytest.fixture
def list_frames(ranges: list[str]) -> list:
    """Stream two factors in chunks of three rows.

    Parameters
    ----------
    ranges : list[str]
        Requested ranges.

    Returns
    -------
    list
        The chunks.
    """
    reader = SurfaceScenariosReader(date(2026, 12, 7))
    return list(reader.iter_scenarios([10, 20], rows_per_chunk=3))


@pytest.fixture
def df_all(list_frames: list) -> pd.DataFrame:
    """Stack the chunks.

    Parameters
    ----------
    list_frames : list
        The chunks.

    Returns
    -------
    pd.DataFrame
        All rows.
    """
    return pd.concat(list_frames, ignore_index=True)


def test_iter_sscenarios_yields_six_chunks(list_frames: list) -> None:
    """Two factors of eight rows each yield six chunks."""
    assert len(list_frames) == 6


def test_iter_sscenarios_stamps_every_chunk_stamps_the_url(df_all: pd.DataFrame) -> None:
    """Every streamed chunk carries the url."""
    assert set(df_all["url"]) == {SurfaceScenariosReader(date(2026, 12, 7)).build_url()}


def test_iter_sscenarios_stamps_every_chunk_with_its_member(df_all: pd.DataFrame) -> None:
    """Every streamed chunk names its member."""
    assert set(df_all["member"]) == {
        "SCENARIO_SURFACE_P0000_FPR_10.txt",
        "SCENARIO_SURFACE_P0000_FPR_20.txt",
    }


def test_iter_sscenarios_member_matches_the_factor(df_all: pd.DataFrame) -> None:
    """The member of a row is the file of its factor."""
    series_fpr = df_all["member"].str.extract(r"_FPR_(\d+)")[0].astype(int)

    assert (series_fpr == df_all["ID_DO_FPR"]).all()


def test_iter_sscenarios_has_no_content_hash(df_all: pd.DataFrame) -> None:
    """A streamed chunk has no content hash."""
    assert df_all["content_hash"].isna().all()


def test_iter_sscenarios_collection_time_has_a_zone(df_all: pd.DataFrame) -> None:
    """The collection time is zone-aware."""
    assert df_all["updated_at"].dt.tz is not None


@pytest.mark.parametrize("str_col", ["updated_at", "ingestion_run_id"])
def test_iter_sscenarios_chunks_share_the_run(df_all: pd.DataFrame, *, str_col: str) -> None:
    """All chunks of one run share time and run id."""
    assert len(set(df_all[str_col])) == 1


def test_iter_sscenarios_stamps_the_provenance_columns(df_all: pd.DataFrame) -> None:
    """Source key and package version are stamped."""
    assert {"source_key", "package_version"} <= set(df_all.columns)


def test_iter_sscenarios_keeps_the_contract_columns(df_all: pd.DataFrame) -> None:
    """The source columns come first, in contract order."""
    assert list(df_all.columns[:11]) == list(mod.SURFACE_SCENARIOS.tuple_required)


def test_iter_sscenarios_runs_differ_between_calls(ranges: list[str]) -> None:
    """Two calls are two ingestion runs."""
    reader = SurfaceScenariosReader(date(2026, 12, 7))
    str_a = next(reader.iter_scenarios([10]))["ingestion_run_id"].iloc[0]
    str_b = next(reader.iter_scenarios([10]))["ingestion_run_id"].iloc[0]
    assert str_a != str_b
