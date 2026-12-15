from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import InitialView


@pytest.mark.parametrize("view", list(InitialView))
def test_a_view_is_sent_as_the_value_gotenberg_reads(view: InitialView) -> None:
    assert f"{view}" == view.value


def test_a_view_is_read_back_from_its_value() -> None:
    assert InitialView("thumbnails") is InitialView.THUMBNAILS
