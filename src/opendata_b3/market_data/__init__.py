"""Dados de mercado — datasets served by B3's listed-systems proxies.

Today: the theoretical portfolios of the Ibovespa, IBrA and IBrX 50 indices, read from
``sistemaswebb3-listados.b3.com.br/indexProxy``. Import a reader from this section path only.
"""

from opendata_b3.market_data.theoretical_portfolio_ibov import IbovTheoreticalPortfolioReader
from opendata_b3.market_data.theoretical_portfolio_ibra import IbraTheoreticalPortfolioReader
from opendata_b3.market_data.theoretical_portfolio_ibxl import Ibrx50TheoreticalPortfolioReader


__all__ = [
    "IbovTheoreticalPortfolioReader",
    "IbraTheoreticalPortfolioReader",
    "Ibrx50TheoreticalPortfolioReader",
]
