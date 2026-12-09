"""Arquivos de mercado — datasets served by B3's listed-systems volatility proxy.

Today: the historical sigma (volatility) of the Ibovespa and listed securities, read from
``sistemaswebb3-listados.b3.com.br/securitiesVolatilityProxy``. Import a reader from this section
path only.
"""

from opendata_b3.market_files.historical_sigma import HistoricalSigmaReader


__all__ = ["HistoricalSigmaReader"]
