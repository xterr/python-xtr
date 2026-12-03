"""A domain written as YAML."""

from __future__ import annotations

import re
import sys
from importlib.util import find_spec
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.yaml_file_dumper import YamlFileDumper
from xtr_translation.exception import InvalidArgumentError, LogicError
from xtr_translation.loader.yaml_file_loader import YamlFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.skipif(find_spec("yaml") is None, reason='needs the "yaml" extra')


def _catalogue() -> MessageCatalogue:
    return MessageCatalogue("en", {"messages": {"foo.bar1": "value1", "foo.bar2": "value2"}})


def _nested() -> MessageCatalogue:
    return MessageCatalogue("en", {"messages": {"a.b.c": "x", "a.d": "y"}})


def test_tree_format_catalogue() -> None:
    formatted = YamlFileDumper().format_catalogue(
        _catalogue(), "messages", {"as_tree": True, "inline": 999}
    )

    assert formatted == (FIXTURES / "messages.yml").read_text(encoding="utf-8")


def test_linear_format_catalogue() -> None:
    formatted = YamlFileDumper().format_catalogue(_catalogue(), "messages")

    assert formatted == (FIXTURES / "messages_linear.yml").read_text(encoding="utf-8")


def test_a_tree_is_written_inline_below_two_levels_by_default() -> None:
    formatted = YamlFileDumper().format_catalogue(_nested(), "messages", {"as_tree": True})

    assert formatted == "a:\n    b: {c: x}\n    d: y\n"


def test_inline_sets_how_many_levels_are_written_as_blocks() -> None:
    formatted = YamlFileDumper().format_catalogue(
        _nested(), "messages", {"as_tree": True, "inline": 1}
    )

    assert formatted == "a: {b: {c: x}, d: y}\n"


def test_text_beyond_ascii_is_written_as_is() -> None:
    catalogue = MessageCatalogue("fr", {"messages": {"caf\u00e9": "th\u00e9"}})

    formatted = YamlFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == "caf\u00e9: th\u00e9\n"


@pytest.mark.parametrize(
    ("text", "written"),
    [
        ("one\ntwo", '"one\\ntwo"'),
        ("one\r\ntwo", '"one\\r\\ntwo"'),
        ("one\x85two", '"one\\Ntwo"'),
        ("one\u2028two", '"one\\Ltwo"'),
        ("one\u2029two", '"one\\Ptwo"'),
    ],
)
def test_a_message_of_several_lines_is_written_on_one(text: str, written: str) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"multi": text}})

    formatted = YamlFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == f"multi: {written}\n"


def test_a_long_message_is_not_wrapped() -> None:
    text = " ".join(["word"] * 50)
    catalogue = MessageCatalogue("en", {"messages": {"long": text}})

    formatted = YamlFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == f"long: {text}\n"


def test_dump_writes_yml_files_by_default(tmp_path: Path) -> None:
    YamlFileDumper().dump(_catalogue(), {"path": tmp_path})

    assert (tmp_path / "messages.en.yml").read_text(encoding="utf-8") == (
        "foo.bar1: value1\nfoo.bar2: value2\n"
    )


def test_dump_writes_the_extension_it_is_given(tmp_path: Path) -> None:
    YamlFileDumper("yaml").dump(_catalogue(), {"path": tmp_path})

    assert (tmp_path / "messages.en.yaml").is_file()


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {
        "a.b": "c",
        "yes": "no",
        "time": "12:30",
        "zero": "010",
        "nothing": "~",
        "colon": "a: b",
        "hash": "#x",
        "quote": 'say "hi"',
        "multi": "one\ntwo",
        "next line": "one\x85two",
        "caf\u00e9": "th\u00e9",
        "empty": "",
        " padded ": " x ",
        "k" * 200: "long id",
    }
    catalogue = MessageCatalogue("fr", {"messages": messages})

    YamlFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = YamlFileLoader().load(tmp_path / "messages.fr.yml", "fr")
    assert loaded.all("messages") == messages


def test_a_dumped_tree_loads_back_as_dotted_ids(tmp_path: Path) -> None:
    YamlFileDumper().dump(_nested(), {"path": tmp_path, "as_tree": True})

    loaded = YamlFileLoader().load(tmp_path / "messages.en.yml", "en")
    assert loaded.all("messages") == {"a.b.c": "x", "a.d": "y"}


@pytest.mark.parametrize(
    "options",
    [
        {"as_tree": 1},
        {"as_tree": None},
        {"inline": "3"},
        {"inline": True},
        {"inline": 0},
        {"inline": None},
    ],
)
def test_an_option_of_the_wrong_type_is_refused(options: dict[str, object]) -> None:
    with pytest.raises(InvalidArgumentError, match=next(iter(options))):
        _ = YamlFileDumper().format_catalogue(_catalogue(), "messages", options)


def test_writing_yaml_needs_the_yaml_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)

    with pytest.raises(LogicError, match=re.escape('"xtr-translation[yaml]"')):
        _ = YamlFileDumper().format_catalogue(_catalogue(), "messages")
