from __future__ import annotations

from dataclasses import dataclass

from xtr_gotenberg.enumeration import PaperSizeInterface, Unit


@dataclass(frozen=True, slots=True)
class _Receipt:
    width: float = 80
    height: float = 200
    unit: Unit = Unit.MILLIMETERS


@dataclass(frozen=True, slots=True)
class _Unitless:
    width: float = 80
    height: float = 200


def test_a_size_with_a_width_a_height_and_a_unit_is_one() -> None:
    assert isinstance(_Receipt(), PaperSizeInterface)


def test_a_size_without_a_unit_is_not_one() -> None:
    assert not isinstance(_Unitless(), PaperSizeInterface)
