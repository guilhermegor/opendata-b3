"""B3 industry classification (``listedCompaniesProxy`` ``GetIndustryClassification``).

The sector -> sub-sector -> segment tree flattened to one row per segment (``SECTOR``,
``DESCRIBLE``, ``SEGMENT``). One unpaged call.

Usage::

    from opendata_b3.market_data import B3IndustryClassificationReader

    df = B3IndustryClassificationReader().read()
"""

from __future__ import annotations

import json

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_industry_classification import (
    B3_INDUSTRY_CLASSIFICATION,
)
from opendata_b3._internal.utils.dtypes import apply_dtypes
from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3.market_data._base_listed_companies_reader import _BaseListedCompaniesReader


class B3IndustryClassificationReader(_BaseListedCompaniesReader):
    """Reader for B3's sector / sub-sector / segment reference table.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        ``GetIndustryClassification``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    """

    str_source_key = "b3_industry_classification"
    str_route = "GetIndustryClassification"
    cls_contract: FileContract = B3_INDUSTRY_CLASSIFICATION

    def read(self) -> pd.DataFrame:
        """Fetch the tree and return it flattened, typed and stamped.

        Returns
        -------
        pd.DataFrame
            One row per segment, provenance columns appended.
        """
        from opendata_b3._internal.utils.http_downloader import downloader_for

        fn_download = downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            str_url = self.build_url({})
            path_page = fn_download(str_url, path_dir / "industry_classification.json")
            list_tree = json.loads(path_page.read_text(encoding="utf-8"))
            df_raw = pd.DataFrame(
                [
                    {
                        "SECTOR": dict_sector["sector"],
                        "DESCRIBLE": dict_sub["describle"],
                        "SEGMENT": str_segment,
                    }
                    for dict_sector in list_tree
                    for dict_sub in dict_sector["subSectors"]
                    for str_segment in dict_sub["segment"]
                ],
                columns=["SECTOR", "DESCRIBLE", "SEGMENT"],
                dtype=object,
            )
            return self._finish(
                df_raw,
                str_url,
                [path_page],
                lambda df: apply_dtypes(df, dict_dtypes={col: "str" for col in df.columns}),
            )
