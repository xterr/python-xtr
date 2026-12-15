from __future__ import annotations

from xtr_gotenberg.enumeration import FileOrder


def test_files_are_ordered_by_name_or_by_call() -> None:
    assert [order.value for order in FileOrder] == ["by_name", "by_call"]


def test_an_order_is_read_back_from_its_value() -> None:
    assert FileOrder("by_call") is FileOrder.BY_CALL
