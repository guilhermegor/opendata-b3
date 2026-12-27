"""Pesquisa por Pregão maximum theoretical margin (``MT{yymmdd}.zip``).

The download is a ZIP holding a ZIP holding ``MaximumTheoreticalMargin.csv``: a 3-field header
(``aaaa-mm-dd;maximumTheoreticalMargin;1``), then every ``INSTRUMENT`` record followed by its ten
``MTM`` (holding day) records. ``locate_table`` streams that file into one flat CSV, one row per
(instrument, holding day), which the inherited lifecycle reads. Decimal commas are normalised to
points as text, so no value ever passes through a float.

Layout document: ``MargemteoricaMaxima-Atualizado2.xlsx`` (sheet ``MARGEM TEÓRICA MÁXIMA``). The
real ``MTM`` record carries a trailing empty field the layout does not list; it is ignored.
A full session is ~0.8-1.5 million rows, so memory is proportional to the result.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from opendata_b3._internal.config.contracts.search_trading_session.maximum_theoretical_margin import (  # noqa: E501
    MAXIMUM_THEORETICAL_MARGIN,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import extract_all, find_member
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_MEMBER = "MaximumTheoreticalMargin.csv"
_HEADER_FIELDS = 3
_INSTRUMENT_FIELDS = 6
_MTM_FIELDS = 7
_FLAT_COLUMNS: tuple[str, ...] = MAXIMUM_THEORETICAL_MARGIN.tuple_required
_DECIMAL_COLS: tuple[str, ...] = (
    "PRECO_DE_REFERENCIA",
    "MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1",
    "MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1",
    "VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI1",
    "VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI2",
)


@type_checker
def _flatten(path_csv: Path, *, path_out: Path, str_sep: str) -> None:
    """Write the one-row-per-holding-day CSV of a ``MaximumTheoreticalMargin.csv``.

    Parameters
    ----------
    path_csv : pathlib.Path
        The extracted source file.
    path_out : pathlib.Path
        Where to write the flat, headered CSV.
    str_sep : str
        Field delimiter, both read and written.

    Raises
    ------
    ValueError
        If the header is malformed, a record has an unexpected kind or field count, or an
        ``MTM`` record precedes every ``INSTRUMENT``.
    """
    with (
        path_csv.open(encoding="utf-8", newline="") as fh_in,
        path_out.open("w", encoding="utf-8", newline="") as fh_out,
    ):
        iter_rows = csv.reader(fh_in, delimiter=str_sep)
        list_head = next(iter_rows, [])
        if len(list_head) != _HEADER_FIELDS:
            raise ValueError(f"{_MEMBER}: first line is not a 3-field header")
        str_date = date.fromisoformat(list_head[0]).isoformat()
        cls_writer = csv.writer(fh_out, delimiter=str_sep, lineterminator="\n")
        cls_writer.writerow(_FLAT_COLUMNS)
        list_instrument: list[str] | None = None
        for int_line, list_row in enumerate(iter_rows, start=2):
            if not list_row:
                continue
            if list_row[0] == "INSTRUMENT" and len(list_row) == _INSTRUMENT_FIELDS:
                # Reorder to the flat layout: id, origin, clearing house, price, ticker.
                list_instrument = [*list_row[1:4], list_row[4].replace(",", "."), list_row[5]]
            elif list_row[0] == "MTM" and len(list_row) == _MTM_FIELDS and list_instrument:
                list_values = [str_val.replace(",", ".") for str_val in list_row[2:6]]
                cls_writer.writerow([str_date, *list_instrument, list_row[1], *list_values])
            else:
                raise ValueError(f"{_MEMBER} line {int_line}: unexpected record {list_row[:1]}")


class MaximumTheoreticalMarginReader(_BasePregaoReader):
    """Reader for B3's maximum theoretical margin file.

    Prices and margins are exact ``Decimal``; the holding day is ``Int64``; the margin columns
    are null where the instrument class does not use them.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary
        directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "maximum_theoretical_margin"
    cls_contract = MAXIMUM_THEORETICAL_MARGIN
    dict_dtypes = {
        "IDENTIFICACAO_DO_INSTRUMENTO": "string",
        "ORIGEM_DO_INSTRUMENTO": "string",
        "IDENTIFICACAO_DA_CAMARA": "string",
        "CODIGO_DE_NEGOCIACAO": "string",
        "HOLDING_DAY": "Int64",
    }
    list_date_cols = ("DATA",)
    list_decimal_cols = _DECIMAL_COLS

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=MT{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=MT{self.date_ref:%y%m%d}.zip"

    def locate_table(self, path_download: Path) -> Path:
        """Extract the nested CSV and flatten it into the CSV the base reads.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded outer archive.

        Returns
        -------
        pathlib.Path
            The flat, headered CSV.
        """
        path_dir = path_download.parent / f"{path_download.name}_extracted"
        list_paths = extract_all(path_download, path_dest_dir=path_dir)
        for path_inner in [p for p in list_paths if p.suffix.lower() == ".zip"]:
            list_paths += extract_all(path_inner, path_dest_dir=path_dir / path_inner.stem)
        path_src = find_member(list_paths, str_name=_MEMBER)
        path_flat = path_src.with_name("flat.csv")
        _flatten(path_src, path_out=path_flat, str_sep=self.str_csv_sep)
        return path_flat
