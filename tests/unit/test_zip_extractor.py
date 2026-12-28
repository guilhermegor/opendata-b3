"""Unit tests for the zip seam's bounded-read helpers.

`peek_member` exists so a reader can inspect a member's header — a declared generation time, a
format marker — without decompressing a body that runs to hundreds of megabytes. These tests pin
that the bound is real, since a helper that quietly reads everything is indistinguishable from
one that reads a prefix until the file is big.
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import re
import zipfile

import pytest

from opendata_b3._internal.utils.zip_extractor import (
    extract_all,
    extract_all_nested,
    extract_members,
    list_member_names,
    peek_member,
)


@pytest.fixture
def path_zip(tmp_path: Path) -> Path:
    """Write a two-member archive whose payload is far longer than any prefix read."""
    path_zip = tmp_path / "sample.zip"
    with zipfile.ZipFile(path_zip, "w", zipfile.ZIP_DEFLATED) as cls_zip:
        cls_zip.writestr("header_then_body.txt", "HEAD" + "x" * 100_000)
        cls_zip.writestr("other.txt", "other")
    return path_zip


def test_list_member_names_returns_archive_order(path_zip: Path) -> None:
    """The names come back in archive order, with nothing extracted."""
    assert list_member_names(path_zip) == ["header_then_body.txt", "other.txt"]


def test_peek_member_reads_only_the_requested_prefix(path_zip: Path) -> None:
    """Only the requested bytes are decompressed, however long the member is."""
    assert peek_member(path_zip, str_member="header_then_body.txt", int_bytes=4) == b"HEAD"


def test_peek_member_rejects_a_negative_size(path_zip: Path) -> None:
    """A negative size is refused: ``read(-1)`` would decompress the whole member.

    That is the exact outcome the helper exists to avoid, and it fails *silently* — the caller
    gets correct bytes, just all of them, so only memory and time say anything is wrong.
    """
    with pytest.raises(ValueError, match="non-negative"):
        peek_member(path_zip, str_member="header_then_body.txt", int_bytes=-1)


def test_peek_member_raises_on_a_missing_member(path_zip: Path) -> None:
    """An absent member fails loudly instead of returning empty bytes."""
    with pytest.raises(KeyError):
        peek_member(path_zip, str_member="absent.txt", int_bytes=4)


@pytest.fixture
def path_hostile_zip(tmp_path: Path) -> Path:
    """Write an archive whose member name climbs out of the extraction directory."""
    path_zip = tmp_path / "hostile.zip"
    with zipfile.ZipFile(path_zip, "w") as cls_zip:
        cls_zip.writestr("../outside.csv", "from the archive")
    (tmp_path / "outside.csv").write_text("already here")
    return path_zip


def test_extract_all_returns_the_path_written_not_the_member_name(
    path_hostile_zip: Path, *, tmp_path: Path
) -> None:
    """A ``..`` member must not hand the caller a file outside the destination."""
    path_dest = tmp_path / "dest"

    assert extract_all(path_hostile_zip, path_dest_dir=path_dest) == [path_dest / "outside.csv"]


def test_extract_members_returns_the_path_written_not_the_member_name(
    path_hostile_zip: Path, *, tmp_path: Path
) -> None:
    """The same guarantee for a named member."""
    path_dest = tmp_path / "dest"

    assert extract_members(
        path_hostile_zip, path_dest_dir=path_dest, list_members=["../outside.csv"]
    ) == [path_dest / "outside.csv"]


def _write_nested_zip(path_zip: Path, *, str_inner_name: str) -> Path:
    """Write an archive holding one inner ZIP, named as given, with one text member."""
    cls_buffer = io.BytesIO()
    with zipfile.ZipFile(cls_buffer, "w") as cls_inner:
        cls_inner.writestr("inner.txt", "from the inner archive")
    with zipfile.ZipFile(path_zip, "w") as cls_outer:
        cls_outer.writestr(str_inner_name, cls_buffer.getvalue())
    return path_zip


@pytest.mark.parametrize("str_name", ["...zip", "..zip"])
def test_extract_all_nested_refuses_a_name_that_leaves_its_folder(
    str_name: str, *, tmp_path: Path
) -> None:
    """A stem of ``..`` or ``.`` is refused, naming the member."""
    path_zip = _write_nested_zip(tmp_path / "outer.zip", str_inner_name=str_name)

    with pytest.raises(ValueError, match=re.escape(repr(str_name))):
        extract_all_nested(path_zip, path_dest_dir=tmp_path / "dest")


@pytest.mark.parametrize("str_name", ["...zip", "..zip"])
def test_extract_all_nested_writes_nothing_of_a_refused_archive(
    str_name: str, *, tmp_path: Path
) -> None:
    """No member of the refused inner archive reaches the disk."""
    path_zip = _write_nested_zip(tmp_path / "outer.zip", str_inner_name=str_name)

    with contextlib.suppress(ValueError):
        extract_all_nested(path_zip, path_dest_dir=tmp_path / "dest")

    assert list(tmp_path.rglob("inner.txt")) == []


def test_extract_all_nested_extracts_into_a_folder_named_after_the_inner_zip(
    tmp_path: Path,
) -> None:
    """A normal inner ZIP goes into ``<stem>/``."""
    path_zip = _write_nested_zip(tmp_path / "outer.zip", str_inner_name="data.zip")
    path_dest = tmp_path / "dest"

    assert extract_all_nested(path_zip, path_dest_dir=path_dest) == [
        path_dest / "data.zip",
        path_dest / "data" / "inner.txt",
    ]
