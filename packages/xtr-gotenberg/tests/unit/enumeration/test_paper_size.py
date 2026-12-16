from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import PaperSize, PaperSizeInterface, Unit


@pytest.mark.parametrize(
    ("size", "width", "height"),
    [
        (PaperSize.A4, 210, 297),
        (PaperSize.LETTER, 215.9, 279.4),
        (PaperSize.TABLOID, 279.4, 431.8),
    ],
)
def test_it_gives_the_sides_gotenberg_defines_for_it_in_millimetres(
    size: PaperSize, width: float, height: float
) -> None:
    assert (size.width, size.height, size.unit) == (width, height, Unit.MILLIMETERS)


@pytest.mark.parametrize("size", list(PaperSize))
def test_every_size_is_given_portrait(size: PaperSize) -> None:
    assert 0 < size.width < size.height


@pytest.mark.parametrize("size", list(PaperSize))
def test_every_size_is_a_paper_size_a_builder_takes(size: PaperSize) -> None:
    assert isinstance(size, PaperSizeInterface)


def test_a_size_is_sent_as_the_name_gotenberg_knows_it_by() -> None:
    assert f"{PaperSize.LETTER}" == "Letter"
