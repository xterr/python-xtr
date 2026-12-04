"""Messages read from a YAML mapping."""

from __future__ import annotations

import re
import sys
from importlib.util import find_spec
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, LogicError, NotFoundResourceError
from xtr_translation.loader.yaml_file_loader import YamlFileLoader

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.skipif(find_spec("yaml") is None, reason='needs the "yaml" extra')


def _write(directory: Path, text: str) -> Path:
    resource = directory / "messages.en.yml"
    _ = resource.write_text(text, encoding="utf-8")
    return resource


def _repeats(times: int) -> str:
    """Return a list of a thousand texts, then a list repeating it ``times`` times by alias.

    Each repeat brings in the thousand texts beyond the alias itself.
    """
    texts = ", ".join(f"t{index}" for index in range(1000))
    aliases = ", ".join(["*texts"] * times)
    return f"texts: &texts [{texts}]\nrepeats: [{aliases}]\n"


def test_load() -> None:
    resource = FIXTURES / "resources.yml"

    catalogue = YamlFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_non_string_messages() -> None:
    catalogue = YamlFileLoader().load(FIXTURES / "non-string.yml", "en", "domain1")

    assert catalogue.all("domain1") == {"root.foo2": "", "root.bar": "bar"}


def test_load_does_nothing_if_empty() -> None:
    resource = FIXTURES / "empty.yml"

    catalogue = YamlFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


@pytest.mark.parametrize("text", ["# nothing yet\n", "~\n", "null\n", "---\n"])
def test_a_document_holding_nothing_loads_no_messages(tmp_path: Path, text: str) -> None:
    catalogue = YamlFileLoader().load(_write(tmp_path, text), "en")

    assert catalogue.all("messages") == {}


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = YamlFileLoader().load(FIXTURES / "non-existing.yml", "en", "domain1")


def test_load_non_local_resource() -> None:
    with pytest.raises(InvalidResourceError, match="not a local file"):
        _ = YamlFileLoader().load("http://example.com/resources.yml", "en", "domain1")


def test_load_throws_an_exception_if_not_a_mapping() -> None:
    resource = FIXTURES / "non-valid.yml"

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load file "{resource}"')):
        _ = YamlFileLoader().load(resource, "en", "domain1")


def test_nested_mappings_load_as_dotted_ids(tmp_path: Path) -> None:
    resource = _write(tmp_path, "form:\n  submit: Send\n  errors:\n    blank: Required\nsize: 5\n")

    catalogue = YamlFileLoader().load(resource, "en")

    assert catalogue.all("messages") == {
        "form.submit": "Send",
        "form.errors.blank": "Required",
        "size": "5",
    }


def test_a_list_at_the_root_cannot_be_loaded(tmp_path: Path) -> None:
    resource = _write(tmp_path, "- foo\n- bar\n")

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load file "{resource}"')):
        _ = YamlFileLoader().load(resource, "en")


def test_text_that_is_no_yaml_cannot_be_loaded(tmp_path: Path) -> None:
    resource = _write(tmp_path, "foo: bar: baz\n")

    with pytest.raises(
        InvalidResourceError,
        match=re.escape(f'The file "{resource}" does not contain valid YAML: '),
    ):
        _ = YamlFileLoader().load(resource, "en")


@pytest.mark.parametrize(
    "value",
    [
        "!!python/object/apply:builtins.list [[1]]",
        "!!python/object:builtins.object {}",
        "!!python/name:builtins.print",
    ],
)
def test_a_tag_building_a_python_object_is_refused(tmp_path: Path, value: str) -> None:
    resource = _write(tmp_path, f"foo: {value}\n")

    with pytest.raises(InvalidResourceError, match=re.escape("tag:yaml.org,2002:python/")):
        _ = YamlFileLoader().load(resource, "en")


def test_a_second_document_is_refused(tmp_path: Path) -> None:
    resource = _write(tmp_path, "foo: bar\n---\nbaz: qux\n")

    with pytest.raises(InvalidResourceError, match="single document"):
        _ = YamlFileLoader().load(resource, "en")


def test_a_control_character_is_refused(tmp_path: Path) -> None:
    resource = _write(tmp_path, "foo: b\x00r\n")

    with pytest.raises(InvalidResourceError, match="unacceptable character"):
        _ = YamlFileLoader().load(resource, "en")


def test_text_that_is_not_utf8_cannot_be_loaded(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.yml"
    _ = resource.write_bytes("foo: caf\u00e9\n".encode("latin-1"))

    with pytest.raises(InvalidResourceError, match="UTF-8"):
        _ = YamlFileLoader().load(resource, "fr")


def test_nesting_too_deep_to_read_cannot_be_loaded(tmp_path: Path) -> None:
    depth = 10_000
    resource = _write(tmp_path, "foo: " + "[" * depth + "]" * depth + "\n")

    with pytest.raises(InvalidResourceError, match="too deep"):
        _ = YamlFileLoader().load(resource, "en")


def test_aliases_share_texts_and_merge_mappings(tmp_path: Path) -> None:
    resource = _write(
        tmp_path,
        "save: &save Save\n"
        "form:\n"
        "  submit: *save\n"
        "defaults: &defaults\n"
        "  cancel: Cancel\n"
        "dialog:\n"
        "  <<: *defaults\n"
        "  title: Dialog\n",
    )

    catalogue = YamlFileLoader().load(resource, "en")

    assert catalogue.all("messages") == {
        "save": "Save",
        "form.submit": "Save",
        "defaults.cancel": "Cancel",
        "dialog.cancel": "Cancel",
        "dialog.title": "Dialog",
    }


@pytest.mark.parametrize("text", ["foo: &a [*a]\n", "foo: &a {bar: *a}\n"])
def test_an_alias_inside_the_node_it_stands_for_is_refused(tmp_path: Path, text: str) -> None:
    resource = _write(tmp_path, text)

    with pytest.raises(InvalidResourceError, match="inside the node it stands for"):
        _ = YamlFileLoader().load(resource, "en")


def test_aliases_may_bring_in_a_hundred_thousand_nodes(tmp_path: Path) -> None:
    resource = _write(tmp_path, _repeats(100))

    catalogue = YamlFileLoader().load(resource, "en")

    assert len(catalogue.all("messages")) == 1000 + 100 * 1000


def test_aliases_bringing_in_more_than_a_hundred_thousand_nodes_are_refused(
    tmp_path: Path,
) -> None:
    resource = _write(tmp_path, _repeats(101))

    with pytest.raises(InvalidResourceError, match="more than 100000 nodes"):
        _ = YamlFileLoader().load(resource, "en")


def test_aliases_each_repeating_the_one_before_are_refused(tmp_path: Path) -> None:
    lines = ["l0: &l0 [lol, lol, lol, lol, lol, lol, lol, lol, lol, lol]"]
    lines.extend(
        f"l{level}: &l{level} [{', '.join([f'*l{level - 1}'] * 10)}]" for level in range(1, 7)
    )
    resource = _write(tmp_path, "\n".join(lines) + "\n")

    with pytest.raises(InvalidResourceError, match="more than 100000 nodes"):
        _ = YamlFileLoader().load(resource, "en")


def test_merged_mappings_each_merging_the_one_before_are_refused(tmp_path: Path) -> None:
    lines = ["m0: &m0 {k0: v, k1: v}"]
    lines.extend(
        f"m{level}: &m{level} {{<<: [{', '.join([f'*m{level - 1}'] * 10)}]}}"
        for level in range(1, 7)
    )
    resource = _write(tmp_path, "\n".join(lines) + "\n")

    with pytest.raises(InvalidResourceError, match="more than 100000 nodes"):
        _ = YamlFileLoader().load(resource, "en")


def test_reading_yaml_needs_the_yaml_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)

    with pytest.raises(LogicError, match=re.escape('"xtr-translation[yaml]"')):
        _ = YamlFileLoader().load(FIXTURES / "resources.yml", "en")
