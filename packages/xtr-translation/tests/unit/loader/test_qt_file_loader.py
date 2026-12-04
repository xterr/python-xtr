"""Messages read from a Qt TS document."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader.qt_file_loader import QtFileLoader

if TYPE_CHECKING:
    from pathlib import Path


def _write(tmp_path: Path, body: str) -> Path:
    resource = tmp_path / "messages.en.ts"
    _ = resource.write_text(f'<?xml version="1.0" encoding="utf-8"?>\n{body}', encoding="utf-8")
    return resource


def test_load() -> None:
    resource = FIXTURES / "resources.ts"

    catalogue = QtFileLoader().load(resource, "en", "resources")

    assert catalogue.all("resources") == {"foo": "bar", "foo_bar": "foobar", "bar_foo": "barfoo"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = QtFileLoader().load(FIXTURES / "non-existing.ts", "en", "domain1")


def test_load_non_local_resource() -> None:
    with pytest.raises(InvalidResourceError, match="This is not a local file"):
        _ = QtFileLoader().load("http://domain1.com/resources.ts", "en", "domain1")


def test_a_resource_that_is_not_a_path_is_refused() -> None:
    with pytest.raises(InvalidResourceError, match="This is not a local file"):
        _ = QtFileLoader().load({"foo": "bar"}, "en")


def test_load_invalid_resource() -> None:
    with pytest.raises(InvalidResourceError):
        _ = QtFileLoader().load(FIXTURES / "malformed.ts", "en", "domain1")


def test_load_empty_resource() -> None:
    resource = FIXTURES / "empty.ts"

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load "{resource}".')):
        _ = QtFileLoader().load(resource, "en", "domain1")


def test_a_domain_the_file_has_no_context_for_loads_nothing() -> None:
    resource = FIXTURES / "resources.ts"

    catalogue = QtFileLoader().load(resource, "en", "domain1")

    assert catalogue.all() == {}
    assert catalogue.get_resources() == [resource.resolve()]


def test_only_the_context_named_after_the_domain_is_read(tmp_path: Path) -> None:
    resource = _write(
        tmp_path,
        "<TS>"
        "<context><name>other</name><message><source>a</source><translation>x</translation>"
        "</message></context>"
        "<context><name>messages</name><message><source>b</source><translation>y</translation>"
        "</message></context>"
        "</TS>",
    )

    catalogue = QtFileLoader().load(resource, "en")

    assert catalogue.all() == {"messages": {"b": "y"}}


def test_a_message_without_a_translation_is_skipped(tmp_path: Path) -> None:
    resource = _write(
        tmp_path,
        "<TS><context><name>messages</name>"
        "<message><source>none</source></message>"
        "<message><source>empty</source><translation/></message>"
        '<message><source>zero</source><translation type="unfinished">0</translation></message>'
        "<message><translation>no source</translation></message>"
        "</context></TS>",
    )

    catalogue = QtFileLoader().load(resource, "en")

    assert catalogue.all("messages") == {"zero": "0"}


def test_text_is_read_unescaped_and_line_endings_kept(tmp_path: Path) -> None:
    resource = _write(
        tmp_path,
        "<TS><context><name>messages</name><message>"
        "<source>a &amp; &lt;b&gt;</source><translation>one&#13;\ntwo</translation>"
        "</message></context></TS>",
    )

    catalogue = QtFileLoader().load(resource, "en")

    assert catalogue.all("messages") == {"a & <b>": "one\r\ntwo"}


def test_a_document_in_another_encoding_is_decoded_as_it_declares(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.ts"
    _ = resource.write_bytes(
        b'<?xml version="1.0" encoding="iso-8859-1"?>'
        b"<TS><context><name>messages</name><message>"
        b"<source>cafe</source><translation>caf\xe9</translation>"
        b"</message></context></TS>"
    )

    catalogue = QtFileLoader().load(resource, "fr")

    assert catalogue.all("messages") == {"cafe": "caf\u00e9"}


@pytest.mark.parametrize(
    "doctype",
    [
        '<!DOCTYPE TS [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>',
        '<!DOCTYPE TS [<!ENTITY secret SYSTEM "file:///etc/passwd">]>',
        "<!DOCTYPE TS>",
    ],
    ids=["entity-expansion", "external-entity", "bare"],
)
def test_a_document_type_declaration_is_refused(tmp_path: Path, doctype: str) -> None:
    resource = _write(
        tmp_path,
        f"{doctype}<TS><context><name>messages</name><message>"
        "<source>foo</source><translation>bar</translation></message></context></TS>",
    )

    with pytest.raises(InvalidResourceError, match="document type declaration"):
        _ = QtFileLoader().load(resource, "en")


def test_an_undeclared_entity_is_refused(tmp_path: Path) -> None:
    resource = _write(tmp_path, "<TS>&secret;</TS>")

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load "{resource}".')):
        _ = QtFileLoader().load(resource, "en")


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions")
def test_a_file_that_cannot_be_read_is_not_found(tmp_path: Path) -> None:
    resource = _write(tmp_path, "<TS/>")
    resource.chmod(0)

    try:
        with pytest.raises(NotFoundResourceError, match="Error opening file"):
            _ = QtFileLoader().load(resource, "en")
    finally:
        resource.chmod(0o600)
