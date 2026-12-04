from __future__ import annotations

import ast
from pathlib import Path

import pytest

from xtr_translation.extractor.visitor import AbstractVisitor, TransMethodVisitor
from xtr_translation.message_catalogue import MessageCatalogue


def _messages(source: str) -> dict[str, dict[str, str]]:
    catalogue = MessageCatalogue("en")
    visitor = TransMethodVisitor()
    tree = ast.parse(source)
    visitor.initialize(catalogue, Path("view.py"), "")
    visitor.before_traverse(tree)
    for node in ast.walk(tree):
        visitor.visit_node(node)
    return catalogue.all()


def test_it_is_a_visitor() -> None:
    assert isinstance(TransMethodVisitor(), AbstractVisitor)


@pytest.mark.parametrize(
    "call",
    [
        pytest.param('translator.trans("hello")', id="trans method"),
        pytest.param('self.translator.trans("hello")', id="trans method of an attribute"),
        pytest.param('get_translator().trans("hello")', id="trans method of a result"),
        pytest.param('trans("hello")', id="trans function"),
        pytest.param('t("hello")', id="t function"),
        pytest.param('xtr_translation.t("hello")', id="t of a module"),
        pytest.param('translator.trans(id="hello")', id="id keyword"),
        pytest.param('t(message="hello")', id="message keyword"),
    ],
)
def test_a_call_named_trans_or_t_records_its_message(call: str) -> None:
    assert _messages(call) == {"messages": {"hello": "hello"}}


@pytest.mark.parametrize(
    "call",
    [
        pytest.param('translator.translate("hello")', id="other method"),
        pytest.param('tt("hello")', id="other function"),
        pytest.param('TranslatableMessage("hello")', id="translatable message"),
        pytest.param('translators["fr"]("hello")', id="subscript"),
        pytest.param('translator.trans(text="hello")', id="unknown keyword"),
        pytest.param("translator.trans", id="no call"),
    ],
)
def test_other_calls_record_nothing(call: str) -> None:
    assert _messages(call) == {}


@pytest.mark.parametrize(
    "call",
    [
        pytest.param('translator.trans("hello", {}, "admin")', id="third argument"),
        pytest.param('translator.trans("hello", domain="admin")', id="domain keyword"),
        pytest.param('t("hello", {"n": 1}, "admin")', id="t third argument"),
    ],
)
def test_the_domain_given_is_used(call: str) -> None:
    assert _messages(call) == {"admin": {"hello": "hello"}}
