from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_gotenberg.builder import BodyBag, HeadersBag

if TYPE_CHECKING:
    from xtr_gotenberg.builder._bag import Bag

pytestmark = pytest.mark.parametrize("kind", [BodyBag, HeadersBag])


def test_it_starts_empty(kind: type[Bag]) -> None:
    assert kind().all() == {}


def test_a_value_set_is_read_back(kind: type[Bag]) -> None:
    bag = kind()

    bag.set("nativePages", "1-3")

    assert bag.get("nativePages") == "1-3"


def test_a_name_never_set_reads_as_none(kind: type[Bag]) -> None:
    assert kind().get("nativePages") is None


def test_a_name_never_set_reads_as_the_default_given(kind: type[Bag]) -> None:
    assert kind().get("cookies", ()) == ()


def test_the_default_is_not_read_for_a_name_that_was_set(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("scale", 0.5)

    assert bag.get("scale", 1.0) == 0.5


def test_names_are_kept_in_the_order_they_were_first_set(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("scale", 0.5)
    bag.set("nativePages", "1-3")
    bag.set("marginTop", "1in")

    assert list(bag.all()) == ["scale", "nativePages", "marginTop"]


def test_setting_a_name_again_replaces_its_value_and_keeps_its_place(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("scale", 0.5)
    bag.set("nativePages", "1-3")

    bag.set("scale", 2.0)

    assert list(bag.all().items()) == [("scale", 2.0), ("nativePages", "1-3")]


def test_a_name_unset_is_gone(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("scale", 0.5)
    bag.set("nativePages", "1-3")

    bag.unset("scale")

    assert bag.all() == {"nativePages": "1-3"}


def test_unsetting_a_name_never_set_changes_nothing(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("nativePages", "1-3")

    bag.unset("scale")

    assert bag.all() == {"nativePages": "1-3"}


def test_what_all_hands_back_is_a_copy(kind: type[Bag]) -> None:
    bag = kind()
    bag.set("nativePages", "1-3")

    bag.all()["scale"] = 0.5

    assert bag.all() == {"nativePages": "1-3"}
