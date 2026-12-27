"""Unit tests for the tabular reading seam: which values become missing."""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pandas as pd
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


@pytest.fixture
def df_out_read_table_literal_na_text_survives(
    tmp_path: Path, *, str_name: str, fn_write: object
) -> pd.DataFrame:
    """Arrange the case below.

    ``NA``/``null`` stay text; only the empty field is missing (CSV and Excel).

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.
    str_name : str
        Input of the arrangement.
    fn_write : object
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    path_file = fn_write(tmp_path / str_name)  # type: ignore[operator]
    return read_table(
        path_file, str_sheet="", dict_dtypes={"CODE": "str", "NAME": "str"}, cls_contract=_CONTRACT
    )


@pytest.mark.parametrize(
    ("str_name", "fn_write"), [("t.csv", _write_csv), ("t.xlsx", _write_xlsx)]
)
def test_read_table_literal_na_text_survives_and_empty_is_null_with_the_name_values(
    df_out_read_table_literal_na_text_survives: pd.DataFrame, *, str_name: str, fn_write: object
) -> None:
    """Read table literal na text survives and empty is null with the name values."""
    df_out = df_out_read_table_literal_na_text_survives

    assert df_out["NAME"].tolist()[: len(_TEXT)] == _TEXT


@pytest.mark.parametrize(
    ("str_name", "fn_write"), [("t.csv", _write_csv), ("t.xlsx", _write_xlsx)]
)
def test_read_table_literal_na_text_survives_and_empty_is_with_name_of_the_last_row(
    df_out_read_table_literal_na_text_survives: pd.DataFrame, *, str_name: str, fn_write: object
) -> None:
    """Read table literal na text survives and empty is with name of the last row."""
    df_out = df_out_read_table_literal_na_text_survives

    assert bool(df_out["NAME"].isna().iloc[-1])


@pytest.mark.parametrize(
    ("str_name", "fn_write"), [("t.csv", _write_csv), ("t.xlsx", _write_xlsx)]
)
def test_read_table_literal_na_text_survives_and_empty_is_null_with_name(
    df_out_read_table_literal_na_text_survives: pd.DataFrame, *, str_name: str, fn_write: object
) -> None:
    """Read table literal na text survives and empty is null with name."""
    df_out = df_out_read_table_literal_na_text_survives

    assert int(df_out["NAME"].isna().sum()) == 1
