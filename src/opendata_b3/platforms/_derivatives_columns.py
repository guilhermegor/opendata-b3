"""Column declarations shared by the derivatives trading-hours tables.

Four of the derivatives pages (foreign exchange, indices, interest rates, and — without the
after-hours window — cryptoassets) publish the same two-level header; declaring it once keeps the
readers one-liners and the header check identical. Each pair is ``(column name, header path)``.

Column names are the page's own pt-BR labels in UPPER_SNAKE, accents stripped, the header levels
joined by ``_``. B3 prints ``Cancelamento de ofertas`` twice (before and after the electronic
call), so the second occurrence takes the suffix ``_2``.

``CRYPTO_COLUMNS``: Cryptoassets stop at the extended-hours window; every other layout adds
after-hours (D+1).

``USDOLLAR_INTEREST_COLUMNS``: The dollar-denominated interest-rate table spells its
regular-trading group with a capital N.
"""

from __future__ import annotations

from opendata_b3._internal.utils.typing import type_checker


_KEYS: tuple[tuple[str, str | None], ...] = (("CONTRATO", "Contrato"), ("CODIGO", "Código"))


@type_checker
def _through_extended(str_normal: str) -> tuple[tuple[str, str | None], ...]:
    """Declare the columns up to and including the extended-hours (D+0) window.

    Parameters
    ----------
    str_normal : str
        How the page spells the regular-trading group: ``Negociação normal``, or
        ``Negociação Normal`` on the interest-rate table in dollars.

    Returns
    -------
    tuple of tuple
        ``(column name, header path)`` pairs.
    """
    return (
        *_KEYS,
        ("NEGOCIACAO_NORMAL_INICIO", f"{str_normal} / Início"),
        ("NEGOCIACAO_NORMAL_FIM", f"{str_normal} / Fim"),
        ("CANCELAMENTO_DE_OFERTAS_INICIO", "Cancelamento de ofertas / Início"),
        ("CANCELAMENTO_DE_OFERTAS_FIM", "Cancelamento de ofertas / Fim"),
        ("CALL_ELETRONICO_INICIO", "Call eletrônico / Início"),
        ("CANCELAMENTO_DE_OFERTAS_INICIO_2", "Cancelamento de ofertas / Início"),
        ("CANCELAMENTO_DE_OFERTAS_FIM_2", "Cancelamento de ofertas / Fim"),
        ("NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO", "Negociação estendida (pregão D+0) / Início"),
        ("NEGOCIACAO_ESTENDIDA_PREGAO_D_0_FIM", "Negociação estendida (pregão D+0) / Fim"),
    )


@type_checker
def _with_after_hours(str_normal: str) -> tuple[tuple[str, str | None], ...]:
    """Add the after-hours (D+1) window to :func:`_through_extended`.

    Parameters
    ----------
    str_normal : str
        See :func:`_through_extended`.

    Returns
    -------
    tuple of tuple
        ``(column name, header path)`` pairs.
    """
    return (
        *_through_extended(str_normal),
        (
            "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO",
            "Negociação after-hours (pregão D+1) / Início",
        ),
        ("NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM", "Negociação after-hours (pregão D+1) / Fim"),
    )


CRYPTO_COLUMNS = _through_extended("Negociação normal")
DERIVATIVES_COLUMNS = _with_after_hours("Negociação normal")
USDOLLAR_INTEREST_COLUMNS = _with_after_hours("Negociação Normal")
