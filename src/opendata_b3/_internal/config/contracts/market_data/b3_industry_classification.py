"""Data contract — B3 industry classification (``CompanyCall/GetIndustryClassification``).

The source is a sector -> sub-sector -> segment tree; the reader flattens it to one row per
segment. ``DESCRIBLE`` keeps the source's own (misspelled) key.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


B3_INDUSTRY_CLASSIFICATION = FileContract(
    "B3 Industry Classification",
    "b3_industry_classification",
    ("SECTOR", "DESCRIBLE", "SEGMENT"),
    (),
)
