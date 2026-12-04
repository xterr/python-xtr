from __future__ import annotations

import ast
from pathlib import Path
from typing import final, override

import pytest

from xtr_translation.exception import LogicError
from xtr_translation.extractor.visitor import AbstractVisitor
from xtr_translation.message_catalogue import MessageCatalogue


@final
class _RecordVisitor(AbstractVisitor):
    """Records the message of every call to ``record``."""

    __slots__: tuple[str, ...] = ()

    @override
    def visit_node(self, node: ast.AST) -> None:
        match node:
            case ast.Call(func=ast.Name(id="record")):
                self._add_call_to_catalogue(node, ("text",))
            case _:
                pass


def _visit(source: str, catalogue: MessageCatalogue | None = None) -> MessageCatalogue:
    catalogue = catalogue or MessageCatalogue("en")
    visitor = _RecordVisitor()
    tree = ast.parse(source)
    visitor.initialize(catalogue, Path("app") / "view.py", "")
    visitor.before_traverse(tree)
    for node in ast.walk(tree):
        visitor.visit_node(node)
    return catalogue


def _messages(source: str) -> dict[str, dict[str, str]]:
    return _visit(source).all()


@pytest.mark.parametrize(
    ("argument", "message"),
    [
        pytest.param('"plain"', "plain", id="literal"),
        pytest.param('"con" + "cat" + "enated"', "concatenated", id="concatenation"),
        pytest.param('"con" + ("cat" + "enated")', "concatenated", id="grouped concatenation"),
        pytest.param('(key := "assigned")', "assigned", id="assignment expression"),
        pytest.param('"a" + (key := "b")', "ab", id="assignment expression concatenated"),
    ],
)
def test_text_known_without_running_the_code_is_a_message(argument: str, message: str) -> None:
    assert _messages(f"record({argument})") == {"messages": {message: message}}


@pytest.mark.parametrize(
    "argument",
    [
        pytest.param('f"{name}"', id="f-string"),
        pytest.param('f"no placeholder"', id="f-string without placeholders"),
        pytest.param('"a" + f"{name}"', id="f-string concatenated"),
        pytest.param("name", id="variable"),
        pytest.param('"a" + name', id="variable concatenated"),
        pytest.param('"a" * 2', id="other operator"),
        pytest.param('"%s" % name', id="formatting"),
        pytest.param('"{}".format(name)', id="format call"),
        pytest.param('b"bytes"', id="bytes"),
        pytest.param("1", id="number"),
        pytest.param("None", id="none"),
        pytest.param('""', id="empty text"),
        pytest.param("*names", id="unpacked sequence"),
    ],
)
def test_text_known_only_when_the_code_runs_is_no_message(argument: str) -> None:
    assert _messages(f"record({argument})") == {}


def test_a_message_passed_by_keyword_is_recorded() -> None:
    assert _messages('record(text="by keyword", domain="admin")') == {
        "admin": {"by keyword": "by keyword"}
    }


def test_a_keyword_the_visitor_does_not_know_is_ignored() -> None:
    assert _messages('record(other="unknown")') == {}


def test_a_dictionary_unpacked_as_keywords_is_ignored() -> None:
    assert _messages('record(**options, text="kept")') == {"messages": {"kept": "kept"}}


def test_an_unpacked_sequence_before_the_domain_leaves_it_unknown() -> None:
    assert _messages('record("hello", *rest, "admin")') == {"messages": {"hello": "hello"}}


def test_a_domain_not_known_as_text_leaves_the_message_in_the_default_domain() -> None:
    assert _messages('record("hello", {}, domain_for("hello"))') == {"messages": {"hello": "hello"}}


def test_a_domain_passed_by_keyword_is_used() -> None:
    assert _messages('record("hello", domain="admin")') == {"admin": {"hello": "hello"}}


def test_the_domain_passed_third_wins_over_none_given_by_keyword() -> None:
    assert _messages('record("hello", {}, "admin")') == {"admin": {"hello": "hello"}}


@pytest.mark.parametrize(
    "assignment",
    [
        pytest.param('DOMAIN = "admin"', id="assignment"),
        pytest.param('DOMAIN: str = "admin"', id="annotated assignment"),
        pytest.param('OTHER = DOMAIN = "admin"', id="chained assignment"),
        pytest.param('PREFIX = "ad"\nDOMAIN = PREFIX + "min"', id="built from a constant"),
    ],
)
def test_a_module_level_constant_stands_for_its_text(assignment: str) -> None:
    source = f'{assignment}\nrecord("hello", {{}}, DOMAIN)\n'

    assert _messages(source) == {"admin": {"hello": "hello"}}


def test_a_constant_may_be_used_before_the_line_assigning_it() -> None:
    source = 'def view():\n    record(MESSAGE)\n\n\nMESSAGE = "hello"\n'

    assert _messages(source) == {"messages": {"hello": "hello"}}


def test_a_constant_cannot_be_built_from_one_assigned_after_it() -> None:
    assert _messages('MESSAGE = LATER + "!"\nLATER = "hello"\nrecord(MESSAGE)\n') == {}


@pytest.mark.parametrize(
    "rebinding",
    [
        pytest.param('MESSAGE = "again"', id="assigned again"),
        pytest.param('MESSAGE += "!"', id="augmented"),
        pytest.param("del MESSAGE", id="deleted"),
        pytest.param("def f(MESSAGE): pass", id="parameter"),
        pytest.param("def MESSAGE(): pass", id="function"),
        pytest.param("async def MESSAGE(): pass", id="coroutine"),
        pytest.param("class MESSAGE: pass", id="class"),
        pytest.param("import MESSAGE", id="import"),
        pytest.param("import MESSAGE.sub", id="dotted import"),
        pytest.param("from module import MESSAGE", id="from import"),
        pytest.param("from module import other as MESSAGE", id="aliased import"),
        pytest.param("for MESSAGE in []: pass", id="loop"),
        pytest.param("try:\n    pass\nexcept Exception as MESSAGE:\n    pass", id="exception"),
        pytest.param("match x:\n    case [*MESSAGE]: pass", id="match star"),
        pytest.param("match x:\n    case {**MESSAGE}: pass", id="match rest"),
        pytest.param("match x:\n    case MESSAGE: pass", id="match capture"),
        pytest.param('def f():\n    MESSAGE = "local"', id="local assignment"),
        pytest.param('def f():\n    (MESSAGE := "local")', id="local assignment expression"),
    ],
)
def test_a_name_bound_anywhere_else_in_the_file_is_no_constant(rebinding: str) -> None:
    source = f'MESSAGE = "hello"\n{rebinding}\nrecord(MESSAGE)\n'

    assert _messages(source) == {}


def test_names_assigned_by_unpacking_are_no_constants() -> None:
    assert _messages('FIRST, SECOND = "a", "b"\nrecord(FIRST)\n') == {}


def test_a_constant_not_holding_text_stands_for_nothing() -> None:
    assert _messages("MESSAGE = 1\nrecord(MESSAGE)\n") == {}


def test_a_constant_of_one_file_is_unknown_in_the_next() -> None:
    visitor = _RecordVisitor()
    catalogue = MessageCatalogue("en")
    for source in ('MESSAGE = "hello"', "record(MESSAGE)"):
        tree = ast.parse(source)
        visitor.initialize(catalogue, Path("view.py"), "")
        visitor.before_traverse(tree)
        for node in ast.walk(tree):
            visitor.visit_node(node)

    assert catalogue.all() == {}


def test_each_message_notes_the_file_and_line_it_was_found_at() -> None:
    catalogue = _visit('\n\nrecord("hello")\n')

    assert catalogue.get_metadata("hello") == {"sources": ["app/view.py:3"]}


def test_metadata_that_is_not_a_mapping_is_replaced() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("hello", "unexpected")

    _ = _visit('record("hello")', catalogue)

    assert catalogue.get_metadata("hello") == {"sources": ["app/view.py:1"]}


def test_sources_that_are_not_a_list_are_replaced() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("hello", {"sources": "unexpected"})

    _ = _visit('record("hello")', catalogue)

    assert catalogue.get_metadata("hello") == {"sources": ["app/view.py:1"]}


def test_the_prefix_is_the_start_of_each_translation() -> None:
    visitor = _RecordVisitor()
    catalogue = MessageCatalogue("en")
    tree = ast.parse('record("hello")')
    visitor.initialize(catalogue, Path("view.py"), "__")
    visitor.before_traverse(tree)
    for node in ast.walk(tree):
        visitor.visit_node(node)

    assert catalogue.all() == {"messages": {"hello": "__hello"}}


def test_a_visitor_not_initialized_refuses_to_record() -> None:
    visitor = _RecordVisitor()
    tree = ast.parse('record("hello")')
    visitor.before_traverse(tree)
    call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call))

    with pytest.raises(LogicError, match="initialized"):
        visitor.visit_node(call)
