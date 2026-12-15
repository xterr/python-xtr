from __future__ import annotations

from xtr_gotenberg.builder import BodyBag, HeadersBag
from xtr_gotenberg.builder._bag import Bag


def test_it_is_a_bag() -> None:
    assert isinstance(HeadersBag(), Bag)


def test_it_is_not_a_body_bag() -> None:
    assert not isinstance(HeadersBag(), BodyBag)
