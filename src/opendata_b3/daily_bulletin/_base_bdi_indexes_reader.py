"""Private base of the three ``INDEXES`` readers: one leaf layout out of every index child."""

from __future__ import annotations

from typing import cast

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_closing_evolution import (
    BDI_INDEXES_CLOSING_EVOLUTION,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader, _Table


_LABEL_DAY: str = "Comportamento no Dia"
_LABEL_SHARES: str = "Comportamento das Ações"
_LABEL_CLOSING: str = "Evolução dos Fechamentos"


class _BaseBdiIndexesReader(_BaseBdiReader):
    """Read one of the three leaf layouts of ``INDEXES``, chosen by :attr:`str_leaf_label`."""

    str_source_key = "bdi_indexes"
    str_endpoint = "INDEXES"
    cls_contract = BDI_INDEXES_CLOSING_EVOLUTION
    dict_dtypes: dict[str, str] = {}  # noqa: RUF012 - declarative class-level config
    tuple_child_cols = ("INDEX_CODE",)
    str_leaf_label: str

    def _list_leaves(
        self, dict_node: _Table, *, tuple_path: tuple[str, ...] = ()
    ) -> list[tuple[tuple[str, ...], _Table]]:
        """List this reader's leaf of every index.

        Parameters
        ----------
        dict_node : _Table
            The ``table`` object, or one of its index children.
        tuple_path : tuple of str, optional
            The index's ``friendlyName`` when ``dict_node`` is an index child.

        Returns
        -------
        list[tuple[tuple[str, ...], _Table]]
            ``((index,), leaf)`` pairs.

        Raises
        ------
        ValueError
            When an index does not hold exactly the three known leaves, so that no leaf is
            dropped in silence, or as in the base.
        """
        if len(tuple_path) < len(self.tuple_child_cols):
            return super()._list_leaves(dict_node, tuple_path=tuple_path)
        dict_leaf = self._pick_leaf(dict_node, tuple_path=tuple_path)
        return super()._list_leaves(cast("_Table", dict_leaf), tuple_path=tuple_path)

    def _pick_leaf(self, dict_node: _Table, *, tuple_path: tuple[str, ...]) -> object:
        """Return this reader's table among the three an index carries.

        Parameters
        ----------
        dict_node : _Table
            The index's node.
        tuple_path : tuple of str
            The labels leading to it.

        Returns
        -------
        object
            The table labelled ``str_leaf_label``.

        Raises
        ------
        ValueError
            If the node has rows, or does not hold exactly the three known tables.
        """
        list_children = dict_node.get("children") or []
        list_labels = [(dict_c.get("friendlyName") or "").strip() for dict_c in list_children]
        if dict_node.get("values") or sorted(list_labels) != sorted(
            (_LABEL_DAY, _LABEL_SHARES, _LABEL_CLOSING)
        ):
            raise ValueError(
                f"{self.str_source_key}: {tuple_path} does not hold exactly the three known "
                f"tables: {list_labels}"
            )
        return list_children[list_labels.index(self.str_leaf_label)]
