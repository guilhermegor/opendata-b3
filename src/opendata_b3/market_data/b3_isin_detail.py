"""B3 ISIN detail (``isinProxy`` ``IsinCall/GetDetail``).

The registration data of each asked ISIN, one request and one row per ISIN, every field B3
answers. A field that does not apply to the security is null, as are an empty text and the date
``31/12/9999`` (B3's "no date"). Money, rates and prices are exact ``Decimal``.

Usage::

    from opendata_b3.market_data import B3IsinDetailReader

    df = B3IsinDetailReader(isins=["BRPETRACNPR6", "BRSTNCNTB4F7"]).read()
"""

from __future__ import annotations

import base64
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
import json
from operator import methodcaller
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import pandas as pd

from opendata_b3._internal.config.contracts.market_data.b3_isin_detail import B3_ISIN_DETAIL
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import apply_dtypes, convert_columns
from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy
from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.market_data._base_listed_companies_reader import _BaseListedCompaniesReader


_URL_BASE: str = "https://sistemaswebb3-listados.b3.com.br/isinProxy/IsinCall/GetDetail"
_RE_ISIN: re.Pattern[str] = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")

_NO_DATE_YEAR: int = 9999
_COLUMNS: tuple[str, ...] = (
    *B3_ISIN_DETAIL.tuple_required[:18],  # ISIN, CFI, FISN, EMISSOR_*, SIGLA_*, ESPECIE_*
    "INDEXADOR_CODIGO",
    "INDEXADOR_DESCRICAO",
    "MOEDA",
    "VALOR_NOMINAL",
    "SITUACAO_ATIVA",
    "DATA_EMISSAO",
    "DATA_VENCIMENTO",
    "FORMA",
    "DESCRICAO_PT",
    "DESCRICAO_EN",
    "PATROCINADO",
    "TIPO_EMISSAO",
    "TAXA_JUROS",
    "PROTECAO",
    "GARANTIA",
    "FREQUENCIA",
    "TIPO_JUROS",
    "TIPO_VENCIMENTO",
    "PERCENTUAL_INDEXADOR",
    "DATA_PRIMEIRO_PAGAMENTO_JUROS",
    "EMISSAO",
    "SERIE",
    "CODIGO_SELIC",
    "PRECO_EXERCICIO",
    "ESTILO_OPCAO",
    "SERIE_OPCAO",
    "ENTREGA",
    "ATIVO_OBJETO",
    "MERCADO",
    "PRAZO_EXERCICIO",
    "TIPO_ATIVO_SUBSCRICAO",
    "COMBINACAO_INSTRUMENTO",
    "LASTRO",
    "TIPO_FUNDO",
    "TIPO_FUNDO_FUNDO",
    "TIPO_CONDOMINIO",
    "TIPO_INVESTIDOR",
    "POLITICA_DISTRIBUICAO",
    "POLITICA_INVESTIMENTO",
    "TIPO_INSTRUMENTO",
    "COMPOSICAO_CARTEIRA",
    "PARTICIPACAO_ATIVOS",
    "RETORNO",
)
_BOOL_COLS: tuple[str, ...] = ("EMISSOR_SITUACAO_ATIVA", "SITUACAO_ATIVA", "PATROCINADO")
_DATE_COLS: tuple[str, ...] = (
    "DATA_EMISSAO",
    "DATA_VENCIMENTO",
    "DATA_PRIMEIRO_PAGAMENTO_JUROS",
)
_DECIMAL_COLS: tuple[str, ...] = (
    "VALOR_NOMINAL",
    "TAXA_JUROS",
    "PERCENTUAL_INDEXADOR",
    "PRECO_EXERCICIO",
)


@type_checker
def _is_isin(str_isin: str) -> bool:
    """Tell whether a text has the ISIN shape and a right check digit (ISO 6166).

    Parameters
    ----------
    str_isin : str
        The candidate.

    Returns
    -------
    bool
        Whether it is a valid ISIN.
    """
    if not _RE_ISIN.fullmatch(str_isin):
        return False
    str_digits = "".join(str(int(char, 36)) for char in str_isin)
    return (
        sum(
            sum(divmod(int(char) * (1 + int_idx % 2), 10))
            for int_idx, char in enumerate(reversed(str_digits))
        )
        % 10
        == 0
    )


@type_checker
def _flatten_item(str_key: str, *, value: object, str_prefix: str) -> dict[str, object]:
    """Flatten one field: a nested object becomes its own columns, an empty text ``None``.

    Parameters
    ----------
    str_key : str
        The source key.
    value : object
        Its value.
    str_prefix : str
        Column prefix of the enclosing object.

    Returns
    -------
    dict of {str: object}
        Column to value.
    """
    str_col = str_prefix + pascal_to_upper_snake(str_key)
    if isinstance(value, dict):
        return _flatten(value, str_prefix=f"{str_col}_")
    return {str_col: None if isinstance(value, str) and not value else value}


@type_checker
def _flatten(dict_source: dict[str, object], *, str_prefix: str = "") -> dict[str, object]:
    """Flatten the JSON object into upper-snake columns; an empty text becomes ``None``.

    Parameters
    ----------
    dict_source : dict
        The JSON object.
    str_prefix : str, optional
        The column prefix of the object's parent.

    Returns
    -------
    dict
        Column name to value.
    """
    dict_flat: dict[str, object] = {}
    for str_key, value in dict_source.items():
        dict_flat.update(_flatten_item(str_key, value=value, str_prefix=str_prefix))
    return dict_flat


@type_checker
def _require_isin_list(isins: Sequence[str]) -> None:
    """Refuse one ISIN passed as a string, or none at all.

    Parameters
    ----------
    isins : sequence of str
        What the caller passed.
    """
    _require_not_text(isins)
    _require_some(isins)


@type_checker
def _require_not_text(isins: Sequence[str]) -> None:
    """Refuse a single string.

    Parameters
    ----------
    isins : sequence of str
        What the caller passed.

    Raises
    ------
    ValueError
        If it is a string.
    """
    if isinstance(isins, str):
        raise ValueError("isins must be a list of ISINs, not a single string")


@type_checker
def _require_some(isins: Sequence[str]) -> None:
    """Refuse an empty request.

    Parameters
    ----------
    isins : sequence of str
        What the caller passed.

    Raises
    ------
    ValueError
        If it holds nothing.
    """
    if not isins:
        raise ValueError("isins must hold at least one ISIN")


@type_checker
def _require_valid_isins(isins: Sequence[str]) -> None:
    """Refuse text that is not an ISIN.

    Parameters
    ----------
    isins : sequence of str
        What the caller passed.

    Raises
    ------
    ValueError
        Listing the invalid ones.
    """
    list_invalid = [str_isin for str_isin in isins if not _is_isin(str_isin)]
    if list_invalid:
        raise ValueError(f"invalid ISIN(s) (12 characters and check digit): {list_invalid}")


@type_checker
def _sao_paulo_date_text(value: object) -> str | None:
    """Turn epoch milliseconds into the São Paulo ISO date.

    Parameters
    ----------
    value : object
        The source cell, or ``None``.

    Returns
    -------
    str or None
        ``aaaa-mm-dd``; ``None`` when missing or in year 9999 ("no date").
    """
    if value is None:
        return None
    dt_utc = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=int(str(value)))
    dt_local = dt_utc.astimezone(ZoneInfo("America/Sao_Paulo"))
    return None if dt_local.year == _NO_DATE_YEAR else dt_local.date().isoformat()


class B3IsinDetailReader(_BaseListedCompaniesReader):
    """Reader for the registration data of the given ISINs.

    Parameters
    ----------
    isins : sequence of str
        ISINs, e.g. ``["BRPETRACNPR6"]``.
    path_raw : pathlib.Path, optional
        Directory in which to keep each raw JSON answer.
    cls_logger : LogEmitter, optional
        Injected log sink.
    cls_retry_policy : RetryPolicy, optional
        Injected retry schedule.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_route : str
        ``GetDetail``.
    cls_contract : FileContract
        The columns a consumer may rely on.

    Raises
    ------
    ValueError
        If ``isins`` is a bare string, empty, or holds an invalid ISIN.
    """

    str_source_key = "b3_isin_detail"
    str_route = "GetDetail"
    cls_contract: FileContract = B3_ISIN_DETAIL

    def __init__(
        self,
        isins: Sequence[str],
        *,
        path_raw: Path | None = None,
        cls_logger: LogEmitter | None = None,
        cls_retry_policy: RetryPolicy | None = None,
    ) -> None:
        """Initialize the reader.

        Parameters
        ----------
        isins : sequence of str
            ISINs, e.g. ``["BRPETRACNPR6"]``.
        path_raw : pathlib.Path, optional
            Directory in which to keep each raw JSON answer.
        cls_logger : LogEmitter, optional
            Injected log sink.
        cls_retry_policy : RetryPolicy, optional
            Injected retry schedule.

        Raises
        ------
        ValueError
            If ``isins`` is a bare string, empty, or holds an invalid ISIN.
        """
        _require_isin_list(isins)
        _require_valid_isins(isins)
        super().__init__(path_raw, cls_logger=cls_logger, cls_retry_policy=cls_retry_policy)
        self.isins = list(isins)

    @staticmethod
    def build_url(dict_payload: dict[str, object]) -> str:
        """Return the lookup URL with ``dict_payload`` base64-encoded into the path.

        Parameters
        ----------
        dict_payload : dict
            The request JSON.

        Returns
        -------
        str
            The URL.
        """
        str_json = json.dumps(dict_payload, separators=(",", ":"))
        return f"{_URL_BASE}/{base64.b64encode(str_json.encode()).decode()}"

    def read(self) -> pd.DataFrame:
        """Fetch every ISIN and return one typed, stamped frame.

        Returns
        -------
        pd.DataFrame
            One row per asked ISIN, in the asked order, provenance columns appended. A key B3
            adds later comes as one more text column.

        Raises
        ------
        ValueError
            If B3 does not know an ISIN, answers another one, or drops a required field.
        """
        fn_download = http_downloader.downloader_for(self._cls_retry_policy)
        with self._workspace() as path_dir:
            list_rows, list_files = self._fetch_all(fn_download, path_dir=path_dir)
            list_extra = [
                col
                for col in dict.fromkeys(k for row in list_rows for k in row)
                if col not in _COLUMNS
            ]
            list_cols = [*_COLUMNS, *list_extra]
            df_raw = pd.DataFrame(
                {col: [row.get(col) for row in list_rows] for col in list_cols}, dtype=object
            )
            convert_columns(
                df_raw,
                list_cols=list(_DATE_COLS),
                fn_convert=methodcaller("map", _sao_paulo_date_text),
            )
            set_typed = {*_BOOL_COLS, *_DATE_COLS, *_DECIMAL_COLS}
            return self._finish(
                df_raw,
                str_first_url=self.build_url({"isin": self.isins[0]}),
                list_pages=list_files,
                fn_type=lambda df: apply_dtypes(
                    df,
                    dict_dtypes={
                        **{col: "str" for col in list_cols if col not in set_typed},
                        **{col: "boolean" for col in _BOOL_COLS},
                    },
                    list_date_cols=_DATE_COLS,
                    list_decimal_cols=_DECIMAL_COLS,
                ),
            )

    def _fetch_all(
        self, fn_download: http_downloader.DownloadFn, *, path_dir: Path
    ) -> tuple[list[dict[str, object]], list[Path]]:
        """Download and check one row per requested ISIN.

        Parameters
        ----------
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where the answers are written.

        Returns
        -------
        tuple
            Rows and files, in request order.
        """
        list_rows: list[dict[str, object]] = []
        list_files: list[Path] = []
        for int_idx, str_isin in enumerate(self.isins):
            path_file = self._fetch_isin(int_idx, fn_download=fn_download, path_dir=path_dir)
            list_rows.append(self._read_row(path_file, str_isin=str_isin))
            list_files.append(path_file)
            self._cls_logger.log_message(
                f"{self.str_source_key}: {str_isin} fetched", str_level="info"
            )
        return list_rows, list_files

    def _fetch_isin(
        self, int_idx: int, *, fn_download: http_downloader.DownloadFn, path_dir: Path
    ) -> Path:
        """Download one ISIN's answer. An ISIN listed twice gets ``+1`` on its second file.

        Parameters
        ----------
        int_idx : int
            Position in the request.
        fn_download : DownloadFn
            The download function.
        path_dir : pathlib.Path
            Where the answer is written.

        Returns
        -------
        pathlib.Path
            The written file.
        """
        str_isin = self.isins[int_idx]
        int_repeat = self.isins[:int_idx].count(str_isin)
        str_name = f"{self.str_source_key}_{str_isin}"
        str_name += f"+{int_repeat}" if int_repeat else ""
        return fn_download(
            self.build_url({"isin": str_isin}), path_dest=path_dir / f"{str_name}.json"
        )

    def _read_row(self, path_file: Path, *, str_isin: str) -> dict[str, object]:
        """Parse one answer into a flat row, refusing an empty, foreign or incomplete one.

        Parameters
        ----------
        path_file : pathlib.Path
            The raw answer.
        str_isin : str
            The asked ISIN.

        Returns
        -------
        dict
            Column name to value.

        Raises
        ------
        ValueError
            If the answer is empty, is for another ISIN or lacks a required field.
        """
        str_body = path_file.read_text(encoding="utf-8")
        self._require_known_isin(str_body, str_isin=str_isin)
        dict_row = _flatten(json.loads(str_body, parse_float=Decimal))
        self._require_same_isin(dict_row, str_isin=str_isin)
        self._require_fields(dict_row, str_isin=str_isin)
        return dict_row

    def _require_known_isin(self, str_body: str, *, str_isin: str) -> None:
        """Refuse an empty answer, B3's way of saying it does not know the ISIN.

        Parameters
        ----------
        str_body : str
            The answer.
        str_isin : str
            The ISIN asked for.

        Raises
        ------
        ValueError
            If the answer is blank.
        """
        if not str_body.strip():
            raise ValueError(f"{self.str_source_key}: B3 does not know the ISIN {str_isin}")

    def _require_same_isin(self, dict_row: dict[str, object], *, str_isin: str) -> None:
        """Refuse an answer about another ISIN.

        Parameters
        ----------
        dict_row : dict of {str: object}
            The flattened answer.
        str_isin : str
            The ISIN asked for.

        Raises
        ------
        ValueError
            If they differ.
        """
        if dict_row.get("ISIN") != str_isin:
            raise ValueError(
                f"{self.str_source_key}: asked {str_isin}, B3 answered {dict_row.get('ISIN')}"
            )

    def _require_fields(self, dict_row: dict[str, object], *, str_isin: str) -> None:
        """Refuse an answer that lacks a required field.

        Parameters
        ----------
        dict_row : dict of {str: object}
            The flattened answer.
        str_isin : str
            The ISIN asked for.

        Raises
        ------
        ValueError
            Listing the missing fields.
        """
        set_missing = set(self.cls_contract.tuple_required) - set(dict_row)
        if set_missing:
            raise ValueError(
                f"{self.str_source_key}: {str_isin} lacks field(s) {sorted(set_missing)}"
            )
