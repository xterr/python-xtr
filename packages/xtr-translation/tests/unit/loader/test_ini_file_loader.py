"""Messages read from INI keys, a section adding its name as a prefix."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader import IniFileLoader

if TYPE_CHECKING:
    from pathlib import Path


def _load(tmp_path: Path, contents: str) -> dict[str, str]:
    resource = tmp_path / "messages.en.ini"
    _ = resource.write_text(contents, encoding="utf-8")
    return IniFileLoader().load(resource, "en").all("messages")


def test_load() -> None:
    resource = FIXTURES / "resources.ini"

    catalogue = IniFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_does_nothing_if_empty() -> None:
    resource = FIXTURES / "empty.ini"

    catalogue = IniFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


@pytest.mark.parametrize("contents", ["[invalid\nfoo=bar", 'foo="unterminated', 'foo="'])
def test_load_invalid_resource(tmp_path: Path, contents: str) -> None:
    resource = tmp_path / "translation.ini"
    _ = resource.write_text(contents, encoding="utf-8")

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load file "{resource}"')):
        _ = IniFileLoader().load(resource, "en")


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = IniFileLoader().load(FIXTURES / "non-existing.ini", "en", "domain1")


def test_a_section_prefixes_its_keys(tmp_path: Path) -> None:
    assert _load(tmp_path, 'top="t"\n[form]\nsubmit="Send"\n') == {
        "top": "t",
        "form.submit": "Send",
    }


def test_keys_keep_their_case(tmp_path: Path) -> None:
    assert _load(tmp_path, "Hello=Hi\nhello=hi\n") == {"Hello": "Hi", "hello": "hi"}


def test_percent_signs_are_kept_as_written(tmp_path: Path) -> None:
    assert _load(tmp_path, 'rate="100% of %(name)s"\n') == {"rate": "100% of %(name)s"}


def test_an_escaped_quote_inside_quotes_is_a_quote(tmp_path: Path) -> None:
    assert _load(tmp_path, 'say="He said \\"hi\\""\nraw=plain text\n') == {
        "say": 'He said "hi"',
        "raw": "plain text",
    }


def test_the_last_of_duplicate_keys_wins(tmp_path: Path) -> None:
    assert _load(tmp_path, "a=1\na=2\n[s]\nb=1\n[s]\nb=2\n") == {"a": "2", "s.b": "2"}


def test_comment_lines_are_skipped(tmp_path: Path) -> None:
    assert _load(tmp_path, "; a comment\n# another\nfoo=bar\n") == {"foo": "bar"}


def test_a_default_named_section_is_an_ordinary_section(tmp_path: Path) -> None:
    assert _load(tmp_path, "[DEFAULT]\na=1\n[other]\nb=2\n") == {"DEFAULT.a": "1", "other.b": "2"}
