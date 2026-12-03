"""The shorthand that builds a message to translate later."""

from __future__ import annotations

from xtr_translation.loader.array_loader import ArrayLoader
from xtr_translation.t import t
from xtr_translation.translatable_message import TranslatableMessage
from xtr_translation.translator import Translator


def test_it_builds_a_translatable_message() -> None:
    message = t("Hello %name%", {"%name%": "Ana"}, "greetings")

    assert isinstance(message, TranslatableMessage)
    assert message.get_message() == "Hello %name%"
    assert message.get_parameters() == {"%name%": "Ana"}
    assert message.get_domain() == "greetings"


def test_what_it_builds_translates_itself() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"Hello %name%": "Bonjour %name%"}, "fr")

    assert t("Hello %name%", {"%name%": "Ana"}).trans(translator, "fr") == "Bonjour Ana"
