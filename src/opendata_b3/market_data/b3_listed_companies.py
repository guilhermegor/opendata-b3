"""B3 listed companies (``listedCompaniesProxy`` ``GetInitialCompanies``).

One row per listed company (CVM code, issuer prefix, names, CNPJ, market, segment). Pages from 1
to ``totalPages``; ``DATE_LISTING`` ``31/12/9999`` (B3's "no date") becomes null.

Usage::

    from opendata_b3.market_data import B3ListedCompaniesReader

    df = B3ListedCompaniesReader().read()
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_listed_companies import (
    B3_LISTED_COMPANIES,
)
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3.market_data._base_listed_companies_reader import (
    _BaseListedCompaniesReader,
    br_date_text,
)


_COLUMNS: dict[str, str] = {
    "codeCVM": "CODE_CVM",
    "issuingCompany": "ISSUING_COMPANY",
    "companyName": "COMPANY_NAME",
    "tradingName": "TRADING_NAME",
    "cnpj": "CNPJ",
    "marketIndicator": "MARKET_INDICATOR",
    "typeBDR": "TYPE_BDR",
    "dateListing": "DATE_LISTING",
    "status": "STATUS",
    "segment": "SEGMENT",
    "segmentEng": "SEGMENT_ENG",
    "type": "TYPE",
    "market": "MARKET",
}


class B3ListedCompaniesReader(_BaseListedCompaniesReader):
    """Reader for B3's listed-companies register.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        ``GetInitialCompanies``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    """

    str_source_key = "b3_listed_companies"
    str_route = "GetInitialCompanies"
    cls_contract: FileContract = B3_LISTED_COMPANIES
    set_fields = frozenset(_COLUMNS)

    def read(self) -> pd.DataFrame:
        """Fetch every page and return one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per company, provenance columns appended.

        Raises
        ------
        ValueError
            If the source refuses the page size, a page is empty, the totals disagree or a row
            carries an unknown field.
        """
        from opendata_b3._internal.utils.http_downloader import downloader_for

        fn_download = downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            list_rows, list_pages, str_url = self._read_pages(
                fn_download, path_dir=path_dir, dict_extra={}, str_tag=self.str_source_key
            )
            self._check_fields(list_rows)
            df_raw = pd.DataFrame(
                {col: [row.get(key) for row in list_rows] for key, col in _COLUMNS.items()},
                dtype=object,
            )
            df_raw["DATE_LISTING"] = df_raw["DATE_LISTING"].map(br_date_text)
            return self._finish(
                df_raw,
                str_first_url=str_url,
                list_pages=list_pages,
                fn_type=lambda df: apply_dtypes(
                    df,
                    dict_dtypes={col: "str" for col in _COLUMNS.values() if col != "DATE_LISTING"},
                    list_date_cols=["DATE_LISTING"],
                ),
            )
