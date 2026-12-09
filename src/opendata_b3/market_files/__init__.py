"""Arquivos de mercado — calendars and snapshots read from B3's institutional pages.

Today: the options settlement calendar. Import a reader from this section path only.
"""

from opendata_b3.market_files.options_settlement_calendar import OptionsSettlementCalendarReader


__all__ = ["OptionsSettlementCalendarReader"]
