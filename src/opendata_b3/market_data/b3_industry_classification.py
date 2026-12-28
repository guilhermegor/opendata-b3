"""B3 industry classification (``listedCompaniesProxy`` ``GetIndustryClassification``).

The sector -> sub-sector -> segment tree flattened to one row per segment (``SECTOR``,
``DESCRIBLE``, ``SEGMENT``). One unpaged call.

Usage::

    from opendata_b3.market_data import B3IndustryClassificationReader

    df = B3IndustryClassificationReader().read()
"""

from __future__ import annotations

import json
from typing import cast

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_industry_classification import (
    B3_INDUSTRY_CLASSIFICATION,
)
from opendata_b3._internal.utils import http_downloader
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
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            str_url = self.build_url({})
            path_page = fn_download(str_url, path_dest=path_dir / "industry_classification.json")
            list_tree = json.loads(path_page.read_text(encoding="utf-8"))
            self._check_tree(list_tree)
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
                str_first_url=str_url,
                list_pages=[path_page],
                fn_type=lambda df: apply_dtypes(
                    df, dict_dtypes={col: "str" for col in df.columns}
                ),
            )

    def _check_tree(self, list_tree: object) -> None:
        """Raise unless the payload is a non-empty tree of sector -> sub-sector -> segments.

        Parameters
        ----------
        list_tree : object
            The decoded response.

        Raises
        ------
        ValueError
            If the tree is empty or any level has a different shape than the source's.
        """
        for dict_sector in self._require_sectors(list_tree):
            self._check_sector(dict_sector)

    def _require_sectors(self, list_tree: object) -> list[object]:
        """Refuse a payload that is not a non-empty list.

        Parameters
        ----------
        list_tree : object
            The payload.

        Returns
        -------
        list
            The payload.

        Raises
        ------
        ValueError
            If it is not.
        """
        if not isinstance(list_tree, list) or not list_tree:
            raise ValueError(f"{self.str_source_key}: expected a non-empty list of sectors")
        return list_tree

    def _check_sector(self, dict_sector: object) -> None:
        """Refuse a sector of another shape, then check its sub-sectors.

        Parameters
        ----------
        dict_sector : object
            One sector.

        Raises
        ------
        ValueError
            If it lacks ``sector`` or a list of ``subSectors``.
        """
        list_subs = dict_sector.get("subSectors") if isinstance(dict_sector, dict) else None
        dict_fields = cast("dict[str, object]", dict_sector)
        if "sector" not in dict_fields or not isinstance(list_subs, list):
            raise ValueError(f"{self.str_source_key}: unexpected sector shape")
        self._check_sub_sectors(list_subs)

    def _check_sub_sectors(self, list_subs: list[object]) -> None:
        """Check every sub-sector of a sector.

        Parameters
        ----------
        list_subs : list
            The sub-sectors.
        """
        for dict_sub in list_subs:
            self._check_sub_sector(dict_sub)

    def _check_sub_sector(self, dict_sub: object) -> None:
        """Refuse a sub-sector of another shape.

        Parameters
        ----------
        dict_sub : object
            One sub-sector.

        Raises
        ------
        ValueError
            If it lacks ``describle`` or a list of ``segment``.
        """
        dict_fields = cast("dict[str, object]", dict_sub)
        if "describle" not in dict_fields or not isinstance(dict_fields.get("segment"), list):
            raise ValueError(f"{self.str_source_key}: unexpected sub-sector shape")
