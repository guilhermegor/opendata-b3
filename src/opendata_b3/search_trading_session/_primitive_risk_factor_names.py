"""Readable names for primitive risk factors (FPR), curated from B3's own statements.

The ``FP{aammdd}.zip`` layout defines ``NOME_FPR`` as ``Alfanumerico(15)`` — a mnemonic, not a
description — and no B3 file carries a descriptive name. The only official statement of what the
mnemonics mean is B3's e-mail of 10/08/2026 (B3 customer-service channel), whose
auxiliary table is reproduced in :data:`LIST_RULES` verbatim in meaning, in pt-BR.

Every rule carries its source, and nothing is added by our own prefix inference (the wildcard
families ``FWD*``, ``SB_*``, ``Y_GOV*`` and ``FCY*`` are the e-mail's own): ``FCY`` and ``SB_``
were once inferred wrongly (equity factor / issuer spread) and the e-mail corrected both. The one
exception is ``CF[A-Z]``: the e-mail lists ``CFX``/``CFB``/``CFC``... open-endedly, and a single
letter is our reading of that shape (checked on the FP20261211 file: CFB/CFC/CFH/CFM match,
CFHF11/CFII11 do not). A mnemonic no rule covers stays unnamed (``<NA>``) rather than guessed.
The e-mail also points to the ``MP``/``MO``, ``FR`` and ``MT`` files as the way to see how each
factor is applied; that join is a separate concern and is not done here.
"""

from __future__ import annotations

import re

import pandas as pd

from opendata_b3._internal.utils.typing import type_checker


STR_SOURCE_EMAIL: str = "e-mail B3 10/08/2026"

# (anchored pattern on the raw mnemonic, readable name). First match wins; patterns are disjoint.
LIST_RULES: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(str_pattern), str_name)
    for str_pattern, str_name in (
        (r"CF[A-Z]", "Curva de commodities"),
        (r"CIPCA", "Cupom IPCA"),
        (r"CUPOM", "Cupom cambial"),
        (r"DESAGIOLFT", "Choque curva LFT"),
        (r"FWD.*", "Curva Forward de moeda estrangeira"),
        (r"GLD", "Ouro"),
        (r"PRE", "Taxa Pre"),
        (r"SB_.*", "Choque de debentures"),
        (r"Y_GOV.*", "Curva de juros internacional"),
        (r"FCY.*", "Convenience yield usada em futuros"),
    )
)


@type_checker
def name_factors(ser_mnemonic: pd.Series) -> pd.DataFrame:
    """Look up the readable name of each primitive risk factor mnemonic.

    Parameters
    ----------
    ser_mnemonic : pd.Series
        Raw ``FPR_NM`` values; never modified.

    Returns
    -------
    pd.DataFrame
        Same index as the input, with ``INFERIDO_FPR_DESCR`` (the name, ``<NA>`` where B3 has
        said nothing) and ``INFERIDO_FPR_DESCR_FONTE`` (the source of that name).
    """
    ser_name = pd.Series(pd.NA, index=ser_mnemonic.index, dtype="string")
    for cls_pattern, str_name in LIST_RULES:
        mask = ser_name.isna() & ser_mnemonic.astype("string").str.fullmatch(cls_pattern.pattern)
        ser_name = ser_name.mask(mask.fillna(False), str_name)
    ser_source = pd.Series(STR_SOURCE_EMAIL, index=ser_mnemonic.index, dtype="string").where(
        ser_name.notna(), pd.NA
    )
    return pd.DataFrame({"INFERIDO_FPR_DESCR": ser_name, "INFERIDO_FPR_DESCR_FONTE": ser_source})
