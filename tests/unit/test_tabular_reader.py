"""Unit tests for the tabular reading seam: which values become missing."""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pytest

from opendata_b3._internal.utils.tabular_reader import FileContract, read_table


_CONTRACT = FileContract("t", "t", (), ())
_TEXT = ["NA", "N/A", "null", "None", "NaN", "-"]


def _write_csv(path: Path) -> Path:
    list_rows = ["CODE;NAME"] + [f"{i};{s}" for i, s in enumerate(_TEXT)] + ["99;"]
    path.write_text("\n".join(list_rows) + "\n", encoding="utf-8")
    return path


def _write_xlsx(path: Path) -> Path:
    cls_book = openpyxl.Workbook()
    cls_sheet = cls_book.active
    cls_sheet.append(["CODE", "NAME"])
    for int_row, str_text in enumerate(_TEXT):
        cls_sheet.append([str(int_row), str_text])
    cls_sheet.append(["99", None])
    cls_book.save(path)
    return path


@pytest.mark.parametrize(
    ("str_name", "fn_write"), [("t.csv", _write_csv), ("t.xlsx", _write_xlsx)]
)
def test_read_table_literal_na_text_survives_and_empty_is_null(
    tmp_path: Path, *, str_name: str, fn_write: object
) -> None:
    """``NA``/``null`` stay text; only the empty field is missing (CSV and Excel)."""
    path_file = fn_write(tmp_path / str_name)  # type: ignore[operator]
    df_out = read_table(
        path_file, str_sheet="", dict_dtypes={"CODE": "str", "NAME": "str"}, cls_contract=_CONTRACT
    )
    assert df_out["NAME"].tolist()[: len(_TEXT)] == _TEXT
    assert bool(df_out["NAME"].isna().iloc[-1])
    assert int(df_out["NAME"].isna().sum()) == 1
