"""A message that reads the same in every locale."""

from __future__ import annotations

from xtr_translation_contracts import TranslatableInterface

from xtr_translation.loader.array_loader import ArrayLoader
from xtr_translation.static_message import StaticMessage
from xtr_translation.translator import Translator


def test_it_is_never_translated() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource(
        "array", {"The library is great!": "La bibliothèque est super !"}, "fr", ""
    )

    assert StaticMessage("The library is great!").trans(translator, "fr") == "The library is great!"


def test_it_keeps_its_message() -> None:
    assert StaticMessage("Order #42").get_message() == "Order #42"


def test_it_is_translatable() -> None:
    assert isinstance(StaticMessage("Order #42"), TranslatableInterface)
