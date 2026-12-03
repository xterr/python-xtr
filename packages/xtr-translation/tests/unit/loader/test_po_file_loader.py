"""Messages read from a gettext PO file."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader.po_file_loader import PoFileLoader

if TYPE_CHECKING:
    from pathlib import Path


def _load_text(tmp_path: Path, content: str) -> dict[str, str]:
    resource = tmp_path / "messages.en.po"
    _ = resource.write_text(content, encoding="utf-8")
    return PoFileLoader().load(resource, "en").all("messages")


def test_load() -> None:
    resource = FIXTURES / "resources.po"

    catalogue = PoFileLoader().load(resource, "en", "domain1")

    # The other two entries of the file are flagged fuzzy.
    assert catalogue.all("domain1") == {"foo": "bar", "bar": "foo"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_plurals() -> None:
    resource = FIXTURES / "plurals.po"

    catalogue = PoFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {
        "foo|foos": "bar|bars",
        "{0} no foos|one foo|%count% foos": "{0} no bars|one bar|%count% bars",
    }
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_does_nothing_if_empty() -> None:
    resource = FIXTURES / "empty.po"

    catalogue = PoFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {}
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = PoFileLoader().load(FIXTURES / "non-existing.po", "en", "domain1")


def test_load_zero_messages(tmp_path: Path) -> None:
    content = (
        'msgid ""\nmsgstr "header"\n\n'
        'msgid "0"\nmsgstr "zero"\n\n'
        'msgid "count"\nmsgstr "0"\n\n'
        'msgid "empty"\nmsgstr ""\n\n'
        'msgid "normal"\nmsgstr "text"\n'
    )

    messages = _load_text(tmp_path, content)

    assert messages == {"0": "zero", "count": "0", "empty": "", "normal": "text"}


def test_load_empty_translation() -> None:
    catalogue = PoFileLoader().load(FIXTURES / "empty-translation.po", "en", "domain1")

    assert catalogue.all("domain1") == {"foo": ""}


def test_escaped_id() -> None:
    messages = PoFileLoader().load(FIXTURES / "escaped-id.po", "en", "domain1").all("domain1")

    assert messages['escaped "foo"'] == 'escaped "bar"'


def test_escaped_id_plurals() -> None:
    resource = FIXTURES / "escaped-id-plurals.po"

    messages = PoFileLoader().load(resource, "en", "domain1").all("domain1")

    assert messages['escaped "foo"|escaped "foos"'] == 'escaped "bar"|escaped "bars"'


def test_skip_fuzzy_translations() -> None:
    resource = FIXTURES / "fuzzy-translations.po"

    messages = PoFileLoader().load(resource, "en", "domain1").all("domain1")

    assert set(messages) == {"foo1", "foo3"}


def test_skip_fuzzy_translations_without_blank_lines() -> None:
    resource = FIXTURES / "fuzzy-translations-no-blank-lines.po"

    catalogue = PoFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo2": "bar2", "foo3": "bar3"}


def test_contexts_are_discarded() -> None:
    catalogue = PoFileLoader().load(FIXTURES / "contexts.po", "en", "domain1")

    assert catalogue.all("domain1") == {"foo1": "bar1", "foo2": "bar2", "foo3": "bar3"}


def test_missing_plurals() -> None:
    catalogue = PoFileLoader().load(FIXTURES / "missing-plurals.po", "en", "domain1")

    assert catalogue.all("domain1") == {"foo|foos": "-|bar|-|bars"}


def test_multi_line_strings_are_joined(tmp_path: Path) -> None:
    content = (
        'msgid ""\n"long "\n"id"\nmsgid_plural "ids"\nmsgstr[0] "one "\n"form"\nmsgstr[1] "many"\n'
    )

    messages = _load_text(tmp_path, content)

    assert messages == {"long id|ids": "one form|many"}


def test_c_escapes_are_read(tmp_path: Path) -> None:
    content = 'msgid "tab\\tid"\nmsgstr "line\\nnext \\303\\251 \\x41 \\\\ \\q"\n'

    messages = _load_text(tmp_path, content)

    assert messages == {"tab\tid": "line\nnext \u00e9 A \\ q"}


def test_a_plural_index_of_two_digits_is_read_whole(tmp_path: Path) -> None:
    content = 'msgid "a"\nmsgid_plural "b"\nmsgstr[10] "ten"\n'

    messages = _load_text(tmp_path, content)

    assert messages == {"a|b": "-|-|-|-|-|-|-|-|-|-|ten"}


@pytest.mark.parametrize(
    "line",
    ['msgid "foo', 'msgstr "bar', 'msgctxt "', '"continued', 'msgstr[0] "x', 'msgstr[100] "x"'],
)
def test_a_line_whose_string_is_not_closed_cannot_be_loaded(tmp_path: Path, line: str) -> None:
    content = f'msgid "id"\n{line}\n'

    with pytest.raises(InvalidResourceError, match=r"line 2"):
        _ = _load_text(tmp_path, content)


def test_text_that_is_not_utf8_once_unescaped_cannot_be_loaded(tmp_path: Path) -> None:
    with pytest.raises(InvalidResourceError, match="UTF-8"):
        _ = _load_text(tmp_path, 'msgid "id"\nmsgstr "\\377"\n')


def test_crlf_line_endings_are_read(tmp_path: Path) -> None:
    resource = tmp_path / "messages.en.po"
    _ = resource.write_bytes(b'msgid "foo"\r\nmsgstr "bar"\r\n')

    assert PoFileLoader().load(resource, "en").all("messages") == {"foo": "bar"}
