from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import PageLayout


@pytest.mark.parametrize("layout", list(PageLayout))
def test_a_layout_is_sent_as_the_value_gotenberg_reads(layout: PageLayout) -> None:
    assert f"{layout}" == layout.value


def test_a_layout_is_read_back_from_its_value() -> None:
    assert PageLayout("twoColumnRight") is PageLayout.TWO_COLUMN_RIGHT
