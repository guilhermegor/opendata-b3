"""Unit tests for the fixed-width ``.ex_`` base (``_base_pregao_fixed_width_reader``).

The fixture is built here from text lines: an inner ZIP behind a DOS ``MZ`` stub (what B3's
self-extracting member is), wrapped in the outer ZIP B3 serves. Nothing binary is committed and
nothing is executed.
"""

from __future__ import annotations

from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)


_CONTRACT = FileContract("Sample FW", "sample_fw", ("CODE", "RATE", "LABEL"), ())
# Layout: CODE 1-3, sign 4, RATE 5-11 (3 implied decimals), LABEL 12-17.
_FIELDS = (("CODE", 1, 3), ("SIGN", 4, 4), ("RATE", 5, 11), ("LABEL", 12, 17))
# Real-shape rows: zero-padded code, negative rate, accent (latin-1) in the label.
_LINES = ["001+0071600LFT   ", "002-0000050IPCA É", "003+0000000ZERO  "]


def _build_ex(list_lines: list[str], *, str_name: str = "T.txt") -> bytes:
    """Return the bytes of an outer ZIP wrapping an ``MZ``-stubbed inner ZIP of ``list_lines``.

    Parameters
    ----------
    list_lines : list of str
        The text records.
    str_name : str
        The text member name.

    Returns
    -------
    bytes
        The downloadable artifact.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr(str_name, "\r\n".join(list_lines).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("X.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())
    return buf_outer.getvalue()


class _Reader(_BasePregaoFixedWidthReader):
    """Concrete test reader."""

    str_source_key = "sample_fw"
    cls_contract = _CONTRACT
    tuple_fields = _FIELDS
    dict_implied_decimals = {"RATE": 3}
    dict_signs = {"RATE": "SIGN"}
    dict_dtypes = {"CODE": "string", "LABEL": "string"}
    list_decimal_cols = ("RATE",)

    @staticmethod
    def build_url() -> str:
        """Return a fake URL.

        Returns
        -------
        str
            The URL.
        """
        return "https://www.b3.com.br/x?filelist=X.ex_"


def _patch(monkeypatch: pytest.MonkeyPatch, *, bytes_artifact: bytes) -> None:
    """Make ``download_file`` write ``bytes_artifact``.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher.
    bytes_artifact : bytes
        What the "download" contains.
    """

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(bytes_artifact)
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_read_orders_columns_by_the_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fields come out by the declared positions; the sign column is not emitted."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    df_out = _Reader().read()
    assert list(df_out.columns[:3]) == ["CODE", "RATE", "LABEL"]


def test_read_keeps_leading_zeros_in_codes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fields come out by the declared positions; the sign column is not emitted."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    df_out = _Reader().read()
    assert df_out["CODE"].tolist() == ["001", "002", "003"]


def test_read_slices_each_label_by_position(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fields come out by the declared positions; the sign column is not emitted."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    df_out = _Reader().read()
    assert df_out["LABEL"].tolist() == ["LFT", "IPCA É", "ZERO"]


def test_read_folds_the_sign_into_the_rate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rates are Decimal with the implied places and the sign applied; zero keeps its places."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    list_rates = _Reader().read()["RATE"].tolist()
    assert list_rates == [Decimal("71.600"), Decimal("-0.050"), Decimal("0.000")]


def test_read_returns_rates_as_decimals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rates are Decimal with the implied places and the sign applied; zero keeps its places."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    list_rates = _Reader().read()["RATE"].tolist()
    assert all(isinstance(rate, Decimal) for rate in list_rates)


def test_read_keeps_the_implied_decimal_places(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rates are Decimal with the implied places and the sign applied; zero keeps its places."""
    _patch(monkeypatch, bytes_artifact=_build_ex(_LINES))
    list_rates = _Reader().read()["RATE"].tolist()
    assert [str(rate) for rate in list_rates] == ["71.600", "-0.050", "0.000"]


def test_read_rejects_short_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """A truncated record fails loudly instead of shifting columns."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001+00716"]))
    with pytest.raises(ValueError, match="layout needs 17"):
        _Reader().read()


def test_read_rejects_bad_sign(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sign other than + or - is an error, not a silent positive."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001?0071600LFT   "]))
    with pytest.raises(ValueError, match="bad sign"):
        _Reader().read()


def test_read_rejects_non_numeric_rate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Letters in an implied-decimal field are an error."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001+00X1600LFT   "]))
    with pytest.raises(ValueError, match="not numeric"):
        _Reader().read()


def test_subclass_with_undeclared_sign_column_fails_at_definition() -> None:
    """A sign column missing from ``tuple_fields`` is caught when the class is defined."""
    with pytest.raises(ValueError, match="undeclared"):

        class _Bad(_BasePregaoFixedWidthReader):
            str_source_key = "bad"
            cls_contract = _CONTRACT
            dict_dtypes = {"CODE": "string"}
            tuple_fields = (("CODE", 1, 3), ("RATE", 5, 11))
            dict_implied_decimals = {"RATE": 3}
            dict_signs = {"RATE": "NOPE"}

            @staticmethod
            def build_url() -> str:
                """Return a URL.

                Returns
                -------
                str
                    The URL.
                """
                return "x"


def test_read_rejects_line_longer_than_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    """Extra trailing text is layout drift, not something to drop silently."""
    _patch(monkeypatch, bytes_artifact=_build_ex([_LINES[0] + "X"]))
    with pytest.raises(ValueError, match="layout needs 17"):
        _Reader().read()


def test_a_control_character_does_not_split_the_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """Latin-1 x85 inside a field is data; it must not end the record."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001+0071600A\x85B   ", "002-0000050IPCA  "]))
    df_out = _Reader().read()
    assert len(df_out) == 2


def test_read_keeps_the_control_character_in_the_label(monkeypatch: pytest.MonkeyPatch) -> None:
    """Latin-1 x85 inside a field is data; it must not end the record."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001+0071600A\x85B   ", "002-0000050IPCA  "]))
    df_out = _Reader().read()
    assert df_out["LABEL"].tolist()[0] == "A\x85B"


def test_read_rejects_non_ascii_digits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Superscript or other Unicode digits are not numeric source text."""
    _patch(monkeypatch, bytes_artifact=_build_ex(["001+00716²0LFT   "]))
    with pytest.raises(ValueError, match="not numeric"):
        _Reader().read()


def test_read_keeps_all_digits_of_a_long_implied_decimal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """More than 28 digits survive: the point is inserted in the text, not by Decimal."""
    str_digits = "1" * 35

    class _Wide(_Reader):
        tuple_fields = (("CODE", 1, 3), ("SIGN", 4, 4), ("RATE", 5, 39), ("LABEL", 40, 42))

    _patch(monkeypatch, bytes_artifact=_build_ex([f"001+{str_digits}LFT"]))
    assert str(_Wide().read()["RATE"].iloc[0]) == "1" * 32 + "." + "111"


def test_sign_for_a_column_without_implied_decimals_fails_at_definition() -> None:
    """A ``dict_signs`` entry that nothing consumes would be silently ignored."""
    with pytest.raises(ValueError, match="dict_signs"):

        class _Bad(_Reader):
            dict_implied_decimals = {}
