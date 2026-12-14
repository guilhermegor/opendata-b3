"""BDI economic indicators — the market indicators B3 uses to price futures and options.

Reads B3's ``EconomicIndicators`` table from the Boletim Diário do Mercado: one row per contract
asset and indicator of a trading session, with the asset's description, its segment, the
indicator's symbol and description, and its value.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiEconomicIndicatorsReader

    df = BdiEconomicIndicatorsReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.economic_indicators import (
    BDI_ECONOMIC_INDICATORS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiEconomicIndicatorsReader(_BaseBdiReader):
    """Reader for the BDI economic indicators (``EconomicIndicators``).

    Single page by design, measured rather than assumed: a session has 441 to 458 rows (six
    sessions between 2026-11-17 and 2026-12-07), well under the 1 000-row page cap, and page 2
    of 2026-12-04 is empty. A holiday or weekend returns no rows, and the read returns an empty,
    contract-shaped frame. A single-page read that ever receives a full page logs a warning.

    The seven columns are the six of B3's glossary *Indicadores Econômicos (BDI)* (30/11/2023)
    preceded by *Data* (``RPT_DT``), which the source sends and the glossary does not list. The
    glossary types nothing; the source sends the date as text, the value as a JSON number and
    every other column as text.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        The API publishes the glossary's *Ativo* (the commodity associated with the contract,
        such as ``DOL`` or ``BGI``) under the field name ``TckrSymb``. Kept as is it would publish
        ``TCKR_SYMB``, the column that holds an instrument ticker everywhere else in the library,
        and a join on it would match nothing. It is renamed ``ASST``, after the glossary's
        *Ativo* / *Asset* and the sibling field ``AsstDesc``.
    list_date_cols : tuple of str
        ``RPT_DT`` is the trading session the indicators belong to.
    dict_dtypes : dict of {str: str}
        The text columns, kept as the source sends them.
    list_decimal_cols : tuple of str
        ``INDX_VAL`` carries up to eight decimals (``0.3265252``) or a whole number (``1621``).
        It is kept as exact :class:`decimal.Decimal` at the source's own scale.
    """

    str_source_key = "bdi_economic_indicators"
    str_endpoint = "EconomicIndicators"
    cls_contract = BDI_ECONOMIC_INDICATORS
    # Keyed by the API's own field names, applied before the UPPER_SNAKE_CASE conversion.
    dict_field_renames = {"TckrSymb": "Asst"}  # noqa: RUF012 - declarative class-level config
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "ASST": "str",
        "ASST_DESC": "str",
        "SGMT": "str",
        "INDC_SYMB": "str",
        "INDC_DESC": "str",
    }
    list_decimal_cols = ("INDX_VAL",)
