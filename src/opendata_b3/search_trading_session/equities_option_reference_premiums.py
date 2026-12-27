"""B3 equities market — option reference premiums (``PE{yymmdd}.ex_``).

One record per equity or BDR option authorised for trading: its theoretical (reference) premium.
Names follow B3's layout document ``Premio-de-Acoes.xlsx`` ("Layout Mercado de Ações - Prêmio de
Referência para Opções de Ações"), in Portuguese: a header line with the file's generation date
(``AAAAMMDD``), then ``;``-delimited records ``código da opção;tipo (C|V);modelo (A|E);vencimento;
preço de exercício;prêmio de referência;volatilidade por preço de exercício``. Not to be confused
with the derivatives file ``RE{yymmdd}.ex_`` (``Premio.xls``, fixed-width), which has its own
reader.
Measured on ``PE261204`` (63,678 options, 2026-12-04) the file matches the document; volatility
ranges from 0.0 to 182.4 with 11 decimals (stpstone reads it as implied volatility, context only).

The download is a ZIP around a self-extracting ``.ex_`` (an ``MZ`` stub with a ZIP appended); the
reader opens it in memory and never executes it. Prices stay exact :class:`~decimal.Decimal`.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io
from pathlib import Path
import zipfile

from opendata_b3._internal.config.contracts.search_trading_session.equities_option_reference_premiums import (  # noqa: E501
    EQUITIES_OPTION_REFERENCE_PREMIUMS,
)
from opendata_b3._internal.utils.zip_extractor import extract_member_to_memory
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_LIST_FIELDS: tuple[str, ...] = (
    "CODIGO_DA_OPCAO",
    "TIPO_DE_OPCAO",
    "MODELO_DE_OPCAO",
    "DATA_DE_VENCIMENTO",
    "PRECO_DE_EXERCICIO",
    "PREMIO_DE_REFERENCIA",
    "VOLATILIDADE_POR_PRECO_DE_EXERCICIO",
)


class EquitiesOptionReferencePremiumsReader(_BasePregaoReader):
    """Reader for the equities option reference premiums file of a trading session."""

    str_source_key = "equities_option_reference_premiums"
    cls_contract = EQUITIES_OPTION_REFERENCE_PREMIUMS
    dict_dtypes = {
        "CODIGO_DA_OPCAO": "string",
        "TIPO_DE_OPCAO": "string",
        "MODELO_DE_OPCAO": "string",
    }
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO", "DATA_DE_VENCIMENTO")
    list_decimal_cols = (
        "PRECO_DE_EXERCICIO",
        "PREMIO_DE_REFERENCIA",
        "VOLATILIDADE_POR_PRECO_DE_EXERCICIO",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=PE{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=PE{self.date_ref:%y%m%d}.ex_"

    def locate_table(self, path_download: Path) -> Path:
        """Unwrap the ``.ex_`` and write the options as a headered CSV beside the download.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ZIP holding the self-extracting member.

        Returns
        -------
        pathlib.Path
            A CSV with ``DATA_DE_GERACAO_DO_ARQUIVO`` (the first line of the text) on every row.

        Raises
        ------
        ValueError
            If the archive is not ZIP > one ``.ex_`` > ZIP > one text, the first line is not a
            ``AAAAMMDD`` date, no option follows it, or a record does not have seven fields.
        """
        with zipfile.ZipFile(path_download) as zip_outer:
            list_outer = zip_outer.namelist()
        if len(list_outer) != 1:
            raise ValueError(f"expected one member in {path_download.name}, got {list_outer}")
        bytes_exe = extract_member_to_memory(path_download, str_member=list_outer[0])
        with zipfile.ZipFile(io.BytesIO(bytes_exe)) as zip_inner:  # MZ stub skipped, never run
            list_inner = zip_inner.namelist()
            if len(list_inner) != 1:
                raise ValueError(f"expected one text member in {list_outer[0]}, got {list_inner}")
            str_text = zip_inner.read(list_inner[0]).decode("latin-1")
        # Only LF ends a record (str.splitlines would also cut on \x85 and \u2028).
        list_lines = [s.removesuffix("\r") for s in str_text.split("\n") if s.strip()]
        if not list_lines:
            raise ValueError(f"{list_inner[0]} is empty")
        # strptime alone reads "2026111" as 2026-11-01.
        if len(list_lines[0]) != len("AAAAMMDD"):
            raise ValueError(f"first line does not match AAAAMMDD: {list_lines[0]!r}")
        str_date = datetime.strptime(list_lines[0], "%Y%m%d").date().isoformat()
        if len(list_lines) == 1:
            raise ValueError(f"{list_inner[0]} has a date line and no option")
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(["DATA_DE_GERACAO_DO_ARQUIVO", *_LIST_FIELDS])
            for int_line, str_line in enumerate(list_lines[1:], start=2):
                list_cells = str_line.split(";")
                if len(list_cells) != len(_LIST_FIELDS):
                    raise ValueError(
                        f"line {int_line}: {len(list_cells)} fields, layout needs "
                        f"{len(_LIST_FIELDS)}"
                    )
                writer.writerow([str_date, *list_cells])
        return path_csv
