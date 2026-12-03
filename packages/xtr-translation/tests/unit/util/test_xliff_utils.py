"""Reading, versioning and checking XLIFF documents."""

from __future__ import annotations

import sys
from xml.etree.ElementTree import Element, SubElement

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidArgumentError, InvalidResourceError, LogicError
from xtr_translation.util.xliff_utils import (
    get_errors_as_string,
    get_version_number,
    parse_document,
    validate_schema,
)

_V12 = "urn:oasis:names:tc:xliff:document:1.2"
_V20 = "urn:oasis:names:tc:xliff:document:2.0"


def test_a_document_is_parsed_into_namespaced_elements() -> None:
    document = parse_document((FIXTURES / "resources.xlf").read_bytes())

    assert document.tag == f"{{{_V12}}}xliff"
    assert [unit.get("id") for unit in document.iter(f"{{{_V12}}}trans-unit")] == [
        "1",
        "2",
        "3",
        "4",
        "5",
    ]


def test_text_is_decoded_from_the_declared_encoding() -> None:
    document = parse_document((FIXTURES / "encoding.xlf").read_bytes())

    targets = [target.text for target in document.iter(f"{{{_V12}}}target")]
    assert targets == ["b\u00e4r", "f\u00f6\u00f6"]


def test_a_string_is_read_as_unicode_whatever_encoding_it_declares() -> None:
    content = '<?xml version="1.0" encoding="ISO-8859-1"?><xliff><t>b\u00e4r \u4e2d</t></xliff>'

    document = parse_document(content)

    assert document.findtext("t") == "b\u00e4r \u4e2d"


def test_a_document_type_is_refused() -> None:
    with pytest.raises(InvalidResourceError, match=r"^Document types are not allowed\.$"):
        _ = parse_document((FIXTURES / "withdoctype.xlf").read_bytes())


def test_entity_expansion_is_refused_before_any_entity_is_expanded() -> None:
    laughs = "".join(f'<!ENTITY l{level} "{f"&l{level - 1};" * 10}">' for level in range(1, 10))
    content = f'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY l0 "lol">{laughs}]><x>&l9;</x>'

    with pytest.raises(InvalidResourceError, match="Document types are not allowed"):
        _ = parse_document(content)


def test_an_external_entity_is_never_read() -> None:
    content = (
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY secret SYSTEM "file:///etc/passwd">]>'
        "<x>&secret;</x>"
    )

    with pytest.raises(InvalidResourceError, match="Document types are not allowed"):
        _ = parse_document(content)


def test_an_undeclared_entity_is_a_parse_error() -> None:
    with pytest.raises(InvalidResourceError, match="undefined entity"):
        _ = parse_document("<x>&secret;</x>")


@pytest.mark.parametrize("content", [b"", b"<x>", b"<x></y>", b"not xml"])
def test_malformed_content_is_refused(content: bytes) -> None:
    with pytest.raises(InvalidResourceError):
        _ = parse_document(content)


def test_every_element_knows_where_it_starts() -> None:
    document = parse_document(b"<a>\n  <b/>\n</a>")

    child = document[0]
    assert getattr(child, "sourceline", None) == 2
    assert getattr(child, "sourcecolumn", None) == 3


@pytest.mark.parametrize(
    ("content", "version"),
    [
        (f'<xliff xmlns="{_V12}" version="1.2"/>', "1.2"),
        (f'<xliff xmlns="{_V20}" version="2.0"/>', "2.0"),
        (f'<xliff xmlns="{_V20}"/>', "2.0"),
        ('<xliff version="2.0"/>', "2.0"),
        ("<xliff/>", "1.2"),
        ("<other/>", "1.2"),
        (f'<root><xliff xmlns="{_V20}"/></root>', "2.0"),
    ],
)
def test_the_version_is_read_from_the_root_attribute_or_the_namespace(
    content: str, version: str
) -> None:
    assert get_version_number(parse_document(content)) == version


def test_a_foreign_namespace_without_a_version_is_refused() -> None:
    document = parse_document('<xliff xmlns="urn:example:other"/>')

    with pytest.raises(
        InvalidArgumentError, match='Not a valid XLIFF namespace "urn:example:other"'
    ):
        _ = get_version_number(document)


@pytest.mark.parametrize(
    "fixture",
    ["resources.xlf", "resources-2.0.xlf", "resources-clean.xlf", "resources-notes-meta.xlf"],
)
def test_a_valid_document_has_no_errors(fixture: str) -> None:
    document = parse_document((FIXTURES / fixture).read_bytes())

    assert validate_schema(document) == []


def test_a_document_breaking_the_schema_lists_its_errors() -> None:
    document = parse_document((FIXTURES / "non-valid.xlf").read_bytes())

    errors = validate_schema(document)

    assert errors
    assert errors[0]["level"] == "ERROR"
    assert errors[0]["line"] == 5
    assert errors[0]["column"] == 13
    assert "missing required attribute 'id'" in str(errors[0]["message"])


def test_a_document_built_elsewhere_reports_no_position() -> None:
    document = Element(f"{{{_V12}}}xliff", version="1.2")
    file = SubElement(
        document,
        f"{{{_V12}}}file",
        {"datatype": "x", "original": "o", "source-language": "en"},
    )
    unit = SubElement(SubElement(file, f"{{{_V12}}}body"), f"{{{_V12}}}trans-unit")
    SubElement(unit, f"{{{_V12}}}source").text = "a"

    errors = validate_schema(document)

    assert errors[0]["line"] == -1
    assert errors[0]["column"] == -1


def test_a_root_in_a_foreign_namespace_breaks_the_schema() -> None:
    document = parse_document('<xliff xmlns="urn:example:other" version="1.2"/>')

    assert validate_schema(document)


def test_an_unsupported_version_is_refused() -> None:
    document = parse_document(f'<xliff xmlns="{_V20}" version="3.0"/>')

    with pytest.raises(InvalidArgumentError, match=r'loading XLIFF version "3\.0"'):
        _ = validate_schema(document)


def test_checking_without_the_extra_installed_names_the_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = parse_document((FIXTURES / "resources.xlf").read_bytes())
    monkeypatch.setitem(sys.modules, "xmlschema", None)

    with pytest.raises(LogicError, match=r"xtr-translation\[xliff\]"):
        _ = validate_schema(document)


def test_errors_read_one_per_line() -> None:
    errors: list[dict[str, str | int]] = [
        {"level": "ERROR", "message": "first", "line": 3, "column": 7},
        {"level": "WARNING", "message": "second", "line": -1, "column": -1},
    ]

    assert get_errors_as_string(errors) == (
        "[ERROR] first (line 3, column 7)\n[WARNING] second (line -1, column -1)\n"
    )
