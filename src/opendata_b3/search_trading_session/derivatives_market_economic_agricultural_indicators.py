"""B3 derivatives market — economic and agricultural indicators (``ID{yymmdd}.ex_``).

One record per indicator and session date, fixed-width (109 characters), laid out as in B3's
``Indica.xls`` document. The value's decimal count is a field of its own on every record, so
``VALOR_DO_INDICADOR_NA_DATA`` is the signed digits divided by ``10 **
NUMERO_DE_DECIMAIS_DO_VALOR``, as an exact :class:`~decimal.Decimal`. The file holds the previous
session too, so ``DATA_DE_GERACAO_DO_ARQUIVO`` may carry two dates.

A record is 109 characters in B3's layout: 73 of fields and a 36-character filler. The value
field holds 24 digits, and B3 documents 00 to 11 decimal places.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_economic_agricultural_indicators import (  # noqa: E501
    DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
    _insert_decimal_point,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


_RECORD_WIDTH = 109
_FIELDS_WIDTH = 73
_MAX_DECIMALS = 24


@type_checker
def _require_record_width(str_line: str, *, int_row: int) -> None:
    """Refuse a line of another width.

    Parameters
    ----------
    str_line : str
        The line.
    int_row : int
        Its number.

    Raises
    ------
    ValueError
        If the width differs.
    """
    if len(str_line) != _RECORD_WIDTH:
        raise ValueError(f"line {int_row}: {len(str_line)} chars, layout needs {_RECORD_WIDTH}")


@type_checker
def _require_places_number(str_places: str, *, int_row: int) -> None:
    """Refuse a decimals count that is not digits.

    Parameters
    ----------
    str_places : str
        The text.
    int_row : int
        Line number.

    Raises
    ------
    ValueError
        If it is not ASCII digits.
    """
    if not str_places.isascii() or not str_places.isdigit():
        raise ValueError(
            f"line {int_row}: NUMERO_DE_DECIMAIS_DO_VALOR not numeric: {str_places!r}"
        )


@type_checker
def _require_places_fit(str_places: str, *, int_row: int) -> None:
    """Refuse more decimals than the value has digits.

    Parameters
    ----------
    str_places : str
        The count.
    int_row : int
        Line number.

    Raises
    ------
    ValueError
        If it exceeds the value digits.
    """
    if int(str_places) > _MAX_DECIMALS:
        raise ValueError(
            f"line {int_row}: NUMERO_DE_DECIMAIS_DO_VALOR {str_places} exceeds the "
            f"{_MAX_DECIMALS} value digits"
        )


class DerivativesMarketEconomicAgriculturalIndicatorsReader(_BasePregaoFixedWidthReader):
    """Reader for the economic and agricultural indicators file of a trading session.

    ``tuple_fields``: (column, start, end), 1-based inclusive. The document's 25-wide value field
    is split in sign (47) + 24 digits (48-71) so the base folds the sign; the filler (74-109) is
    skipped (the width check lives in _parse_line, which trims it before the base slices).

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

    str_source_key = "derivatives_market_economic_agricultural_indicators"
    cls_contract = DERIVATIVES_MARKET_ECONOMIC_AGRICULTURAL_INDICATORS
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 6),
        ("COMPLEMENTO_DA_TRANSACAO", 7, 9),
        ("TIPO_DE_REGISTRO", 10, 11),
        ("DATA_DE_GERACAO_DO_ARQUIVO", 12, 19),
        ("GRUPO_DO_INDICADOR", 20, 21),
        ("CODIGO_DO_INDICADOR", 22, 46),
        ("SINAL_DO_VALOR_DO_INDICADOR_NA_DATA", 47, 47),
        ("VALOR_DO_INDICADOR_NA_DATA", 48, 71),
        ("NUMERO_DE_DECIMAIS_DO_VALOR", 72, 73),
    )
    dict_implied_decimals = {"VALOR_DO_INDICADOR_NA_DATA": 0}
    dict_signs = {"VALOR_DO_INDICADOR_NA_DATA": "SINAL_DO_VALOR_DO_INDICADOR_NA_DATA"}
    dict_dtypes = {
        "IDENTIFICACAO_DA_TRANSACAO": "string",
        "COMPLEMENTO_DA_TRANSACAO": "string",
        "TIPO_DE_REGISTRO": "string",
        "GRUPO_DO_INDICADOR": "string",
        "CODIGO_DO_INDICADOR": "string",
        "NUMERO_DE_DECIMAIS_DO_VALOR": "Int64",
    }
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO",)
    list_decimal_cols = ("VALOR_DO_INDICADOR_NA_DATA",)

    def _parse_line(self, str_line: str, *, int_row: int, list_out_cols: list[str]) -> list[str]:
        """Slice one record, fold the sign, then apply the record's own decimal count.

        The base, given 0 implied places, returns ``-`` or nothing followed by bare digits (no
        ``+``, no point), so the per-row scale is applied here in one further pass.

        Parameters
        ----------
        str_line : str
            One record of the text member.
        int_row : int
            1-based line number, for error messages.
        list_out_cols : list of str
            The columns to emit, in order.

        Returns
        -------
        list of str
            The cell texts, in ``list_out_cols`` order.

        Raises
        ------
        ValueError
            If the line has the wrong width, the value/sign is malformed or the decimal count is
            not numeric.
        """
        _require_record_width(str_line, int_row=int_row)
        list_cells = super()._parse_line(
            str_line[:_FIELDS_WIDTH], int_row=int_row, list_out_cols=list_out_cols
        )
        dict_cells = dict(zip(list_out_cols, list_cells, strict=True))
        str_places = dict_cells["NUMERO_DE_DECIMAIS_DO_VALOR"]
        _require_places_number(str_places, int_row=int_row)
        _require_places_fit(str_places, int_row=int_row)
        str_value = dict_cells["VALOR_DO_INDICADOR_NA_DATA"]
        str_sign = "-" if str_value.startswith("-") else ""
        dict_cells["VALOR_DO_INDICADOR_NA_DATA"] = str_sign + _insert_decimal_point(
            str_value.lstrip("-"), int_places=int(str_places)
        )
        return [dict_cells[str_name] for str_name in list_out_cols]

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=ID{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=ID{self.date_ref:%y%m%d}.ex_"
