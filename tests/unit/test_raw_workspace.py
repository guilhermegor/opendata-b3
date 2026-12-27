"""Unit tests for the raw-artifact workspace seam (``_internal.utils.raw_workspace``).

This seam decides whether the bytes a reader downloaded survive the read. That is the
datalake's bronze layer, so the two branches are asserted directly: ``None`` must leave
nothing behind, a path must keep everything.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from opendata_b3._internal.utils.raw_workspace import raw_workspace


def test_default_workspace_exists_inside_the_block() -> None:
    """With no path, the workspace is a real directory while the block runs."""
    with raw_workspace() as path_dir:
        assert path_dir.is_dir()


def test_default_workspace_is_removed_on_exit() -> None:
    """With no path, the workspace is temporary and gone once the block exits.

    The regression this guards: a reader that leaked its tempdir would slowly fill the disk of
    any long-running consumer, and the leak is invisible until it isn't.
    """
    with raw_workspace() as path_dir:
        (path_dir / "artifact.csv").write_bytes(b"a;b\n1;2\n")

    assert not path_dir.exists()


@pytest.fixture
def path_bronze_given_path_keeps_the_artifact_after(tmp_path: Path) -> Path:
    """Arrange the case below.

    With a path, the directory and everything written into it survive the block.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory standing in for a bronze-layer location.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    Path
        path_bronze, as arranged.
    """
    path_bronze = tmp_path / "bronze" / "b3" / "bdi" / "20250102"
    with raw_workspace(path_bronze) as path_dir:
        (path_dir / "IN250102.zip").write_bytes(b"PK\x03\x04stub")
    return path_bronze


def test_given_path_keeps_the_artifact_after_exit_with_path_bronze_is_dir(
    path_bronze_given_path_keeps_the_artifact_after: Path,
) -> None:
    """Given path keeps the artifact after exit with path bronze is dir."""
    path_bronze = path_bronze_given_path_keeps_the_artifact_after

    assert path_bronze.is_dir()


def test_given_path_keeps_the_artifact_after_checking_path_bronze_in250102_zip_read(
    path_bronze_given_path_keeps_the_artifact_after: Path,
) -> None:
    """Given path keeps the artifact after checking path bronze in250102 zip read."""
    path_bronze = path_bronze_given_path_keeps_the_artifact_after

    assert (path_bronze / "IN250102.zip").read_bytes() == b"PK\x03\x04stub"


def test_given_path_does_not_exist_beforehand(tmp_path: Path) -> None:
    """The deep path starts absent, so its creation is the workspace's work.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory.
    """
    assert not (tmp_path / "a" / "b" / "c").exists()


def test_given_path_is_the_workspace(tmp_path: Path) -> None:
    """The given path is what the block receives.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory.
    """
    path_deep = tmp_path / "a" / "b" / "c"

    with raw_workspace(path_deep) as path_dir:
        assert path_dir == path_deep


def test_given_path_is_created_with_parents(tmp_path: Path) -> None:
    """A deep bronze-layer path is created wholesale: the caller pre-creates nothing.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory.
    """
    with raw_workspace(tmp_path / "a" / "b" / "c") as path_dir:
        assert path_dir.is_dir()


@pytest.fixture
def path_bronze_existing_directory_is_reused_not_cleared(tmp_path: Path) -> Path:
    """Arrange the case below.

    Re-reading into an existing bronze directory must not wipe what is already there.

    The failure this prevents is silent data loss: a second run of the same dataset for a
    different member would otherwise destroy the first run's artifact.

    Parameters
    ----------
    tmp_path : pathlib.Path
        pytest-provided temporary directory.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    Path
        path_bronze, as arranged.
    """
    path_bronze = tmp_path / "bronze"
    path_bronze.mkdir()
    (path_bronze / "earlier.csv").write_bytes(b"kept")
    with raw_workspace(path_bronze) as path_dir:
        (path_dir / "later.csv").write_bytes(b"also kept")
    return path_bronze


def test_existing_directory_is_reused_not_checking_path_bronze_earlier_csv_read(
    path_bronze_existing_directory_is_reused_not_cleared: Path,
) -> None:
    """Existing directory is reused not checking path bronze earlier csv read."""
    path_bronze = path_bronze_existing_directory_is_reused_not_cleared

    assert (path_bronze / "earlier.csv").read_bytes() == b"kept"


def test_existing_directory_is_reused_not_checking_path_bronze_later_csv_read(
    path_bronze_existing_directory_is_reused_not_cleared: Path,
) -> None:
    """Existing directory is reused not checking path bronze later csv read."""
    path_bronze = path_bronze_existing_directory_is_reused_not_cleared

    assert (path_bronze / "later.csv").read_bytes() == b"also kept"


def test_rejects_a_non_path_argument() -> None:
    """A string path is rejected at the boundary — the seam is runtime type-checked.

    ``path_raw`` is annotated ``Path | None`` and the module is under ``@type_checker``, so
    passing a ``str`` (the easy mistake) fails loudly instead of half-working.
    """
    with pytest.raises(Exception, match=r"(?i)type|annotat"), raw_workspace("not-a-path-object"):  # type: ignore[arg-type]
        pass
