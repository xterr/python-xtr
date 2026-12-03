from __future__ import annotations

import ast
from pathlib import Path

import pytest

from xtr_translation.extractor.visitor import AbstractVisitor, TranslatableMessageVisitor
from xtr_translation.message_catalogue import MessageCatalogue


def _messages(
    source: str, visitor: TranslatableMessageVisitor | None = None
) -> dict[str, dict[str, str]]:
    catalogue = MessageCatalogue("en")
    visitor = visitor or TranslatableMessageVisitor()
    tree = ast.parse(source)
    visitor.initialize(catalogue, Path("view.py"), "")
    visitor.before_traverse(tree)
    for node in ast.walk(tree):
        visitor.visit_node(node)
    return catalogue.all()


def test_it_is_a_visitor() -> None:
    assert isinstance(TranslatableMessageVisitor(), AbstractVisitor)


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            'from xtr_translation import TranslatableMessage\nTranslatableMessage("hello")',
            id="imported from the library",
        ),
        pytest.param(
            "from xtr_translation.translatable_message import TranslatableMessage\n"
            'TranslatableMessage("hello")',
            id="imported from its module",
        ),
        pytest.param(
            'from xtr_translation import TranslatableMessage as Message\nMessage("hello")',
            id="imported under another name",
        ),
        pytest.param(
            'import xtr_translation\nxtr_translation.TranslatableMessage("hello")',
            id="through the library",
        ),
        pytest.param(
            'import xtr_translation as translation\ntranslation.TranslatableMessage("hello")',
            id="through the library under another name",
        ),
        pytest.param(
            "import xtr_translation.translatable_message\n"
            'xtr_translation.translatable_message.TranslatableMessage("hello")',
            id="through its module",
        ),
        pytest.param('TranslatableMessage("hello")', id="not imported"),
        pytest.param('TranslatableMessage(message="hello")', id="message keyword"),
        pytest.param(
            "from xtr_translation import TranslatableMessage\n"
            "from xtr_translation import TranslatableMessage\n"
            'TranslatableMessage("hello")',
            id="imported twice from the library",
        ),
    ],
)
def test_the_library_class_records_its_message(source: str) -> None:
    assert _messages(source) == {"messages": {"hello": "hello"}}


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            'from app.model import TranslatableMessage\nTranslatableMessage("hello")',
            id="imported from elsewhere",
        ),
        pytest.param(
            'from .model import TranslatableMessage\nTranslatableMessage("hello")',
            id="imported relatively",
        ),
        pytest.param(
            'from . import TranslatableMessage\nTranslatableMessage("hello")',
            id="imported from the package",
        ),
        pytest.param(
            'import app.model\napp.model.TranslatableMessage("hello")', id="through another module"
        ),
        pytest.param(
            "from xtr_translation import TranslatableMessage\n"
            "from app.model import TranslatableMessage\n"
            'TranslatableMessage("hello")',
            id="imported from two places",
        ),
        pytest.param(
            'import other as xtr_translation\nxtr_translation.TranslatableMessage("hello")',
            id="another module under the library name",
        ),
        pytest.param('messages[0]("hello")', id="subscript"),
        pytest.param('factory().TranslatableMessage("hello")', id="attribute of a result"),
        pytest.param('TranslatableMessage(text="hello")', id="unknown keyword"),
        pytest.param('t("hello")', id="t function"),
    ],
)
def test_another_class_records_nothing(source: str) -> None:
    assert _messages(source) == {}


@pytest.mark.parametrize(
    "call",
    [
        pytest.param('TranslatableMessage("hello", {}, "admin")', id="third argument"),
        pytest.param('TranslatableMessage("hello", domain="admin")', id="domain keyword"),
    ],
)
def test_the_domain_given_is_used(call: str) -> None:
    assert _messages(call) == {"admin": {"hello": "hello"}}


def test_the_imports_of_one_file_are_unknown_in_the_next() -> None:
    visitor = TranslatableMessageVisitor()
    _ = _messages("from app.model import TranslatableMessage", visitor)

    assert _messages('TranslatableMessage("hello")', visitor) == {"messages": {"hello": "hello"}}
