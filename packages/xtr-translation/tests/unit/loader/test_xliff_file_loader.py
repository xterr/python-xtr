"""Messages and their metadata read from XLIFF 1.2 and 2.0 documents."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader.xliff_file_loader import XliffFileLoader

if TYPE_CHECKING:
    from pathlib import Path

_RAW = """<?xml version="1.0" encoding="utf-8"?>
<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">
  <file source-language="en" datatype="plaintext" original="file.ext">
    <body>
      <trans-unit id="1">
        <source>foo</source>
        <target>bar</target>
      </trans-unit>
      <trans-unit id="2">
        <source>extra</source>
      </trans-unit>
      <trans-unit id="3">
        <source>key</source>
        <target></target>
      </trans-unit>
      <trans-unit id="4">
        <source>test</source>
        <target state="needs-translation">with</target>
        <note>note</note>
      </trans-unit>
      <trans-unit id="5">
        <source>baz</source>
        <target state="needs-translation">baz</target>
      </trans-unit>
      <trans-unit id="6" resname="buz">
        <source>baz</source>
        <target state="needs-translation">buz</target>
      </trans-unit>
    </body>
  </file>
</xliff>
"""


def _xliff12(body: str, root: str = 'version="1.2"') -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" {root}>'
        '<file source-language="en" datatype="plaintext" original="file.ext">'
        f"<body>{body}</body></file></xliff>"
    )


def test_load_file() -> None:
    resource = FIXTURES / "resources.xlf"

    catalogue = XliffFileLoader().load(resource, "en", "domain1")

    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]
    assert all(isinstance(text, str) for text in catalogue.all("domain1").values())


def test_load_raw_xliff() -> None:
    catalogue = XliffFileLoader().load(_RAW, "en", "domain1")

    assert catalogue.get_locale() == "en"
    assert list(catalogue.all("domain1")) == ["foo", "extra", "key", "test"]


def test_a_raw_document_is_recorded_as_no_file() -> None:
    catalogue = XliffFileLoader().load(_RAW, "en", "domain1")

    assert catalogue.get_resources() == []
    assert not catalogue.is_cacheable()


def test_load_with_resname() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "resname.xlf", "en", "domain1")

    assert catalogue.all("domain1") == {
        "foo": "bar",
        "bar": "baz",
        "baz": "foo",
        "qux": "qux source",
    }


def test_incomplete_resource() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "resources.xlf", "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar", "extra": "extra", "key": "", "test": "with"}


def test_encoding() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "encoding.xlf", "en", "domain1")

    assert catalogue.get("bar", "domain1") == "f\u00f6\u00f6"
    assert catalogue.get("foo", "domain1") == "b\u00e4r"
    assert catalogue.get_metadata("foo", "domain1") == {
        "source": "foo",
        "notes": [{"content": "b\u00e4z"}],
        "id": "1",
        "file": {"original": "file.ext"},
    }


def test_target_attributes_are_stored_correctly() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "with-attributes.xlf", "en", "domain1")

    assert catalogue.get_metadata("foo", "domain1") == {
        "source": "foo",
        "file": {"original": "file.ext"},
        "target-attributes": {"state": "translated"},
        "id": "1",
    }


def test_load_invalid_resource() -> None:
    with pytest.raises(InvalidResourceError, match=r"^Unable to load "):
        _ = XliffFileLoader().load(FIXTURES / "resources.json", "en", "domain1")


def test_load_resource_does_not_validate() -> None:
    resource = FIXTURES / "non-valid.xlf"

    with pytest.raises(
        InvalidResourceError,
        match=re.escape(f'Invalid resource provided: "{resource}"; Errors: [ERROR] '),
    ):
        _ = XliffFileLoader().load(resource, "en", "domain1")


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = XliffFileLoader().load(FIXTURES / "non-existing.xlf", "en", "domain1")


def test_load_throws_an_exception_if_file_not_local() -> None:
    with pytest.raises(InvalidResourceError, match="This is not a local file"):
        _ = XliffFileLoader().load("http://example.com/resources.xlf", "en", "domain1")


def test_a_directory_is_neither_a_file_nor_a_document(tmp_path: Path) -> None:
    with pytest.raises(InvalidResourceError, match="neither a file nor an XLIFF string"):
        _ = XliffFileLoader().load(tmp_path, "en", "domain1")


def test_an_unreadable_file_is_not_found(tmp_path: Path) -> None:
    resource = tmp_path / "locked.xlf"
    _ = resource.write_text(_RAW, encoding="utf-8")
    resource.chmod(0)
    try:
        if os.access(resource, os.R_OK):
            pytest.skip("this user reads any file")
        with pytest.raises(NotFoundResourceError, match="Error opening file"):
            _ = XliffFileLoader().load(resource, "en")
    finally:
        resource.chmod(0o600)


@pytest.mark.parametrize("resource", [42, None, b"<?xml version='1.0'?><xliff/>"])
def test_a_resource_that_is_no_path_nor_document_is_refused(resource: object) -> None:
    with pytest.raises(InvalidResourceError, match="This is not a local file"):
        _ = XliffFileLoader().load(resource, "en", "domain1")


def test_doc_type_is_not_allowed() -> None:
    with pytest.raises(InvalidResourceError, match=r"Document types are not allowed\."):
        _ = XliffFileLoader().load(FIXTURES / "withdoctype.xlf", "en", "domain1")


def test_a_billion_laughs_document_is_refused(tmp_path: Path) -> None:
    entities = "".join(f'<!ENTITY l{n} "{f"&l{n - 1};" * 10}">' for n in range(1, 10))
    resource = tmp_path / "laughs.xlf"
    _ = resource.write_text(
        f'<?xml version="1.0"?><!DOCTYPE xliff [<!ENTITY l0 "lol">{entities}]>'
        + _xliff12('<trans-unit id="1"><source>&l9;</source></trans-unit>').split("?>", 1)[1],
        encoding="utf-8",
    )

    with pytest.raises(InvalidResourceError, match=r"Document types are not allowed\."):
        _ = XliffFileLoader().load(resource, "en")


def test_an_external_entity_is_refused_without_reading_its_file(tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    _ = secret.write_text("top secret", encoding="utf-8")
    document = (
        f'<?xml version="1.0"?><!DOCTYPE xliff [<!ENTITY s SYSTEM "{secret.as_uri()}">]>'
        + _xliff12('<trans-unit id="1"><source>k</source><target>&s;</target></trans-unit>').split(
            "?>", 1
        )[1]
    )

    with pytest.raises(InvalidResourceError, match=r"Document types are not allowed\.") as error:
        _ = XliffFileLoader().load(document, "en")

    assert "top secret" not in str(error.value)


def test_parse_empty_file() -> None:
    resource = FIXTURES / "empty.xlf"

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load "{resource}":')):
        _ = XliffFileLoader().load(resource, "en", "domain1")


def test_a_root_in_a_foreign_namespace_is_refused() -> None:
    document = _xliff12("").replace("urn:oasis:names:tc:xliff:document:1.2", "urn:example:x")

    with pytest.raises(InvalidResourceError, match="Invalid resource provided"):
        _ = XliffFileLoader().load(document, "en")


def test_a_foreign_namespace_without_a_version_is_refused() -> None:
    document = '<?xml version="1.0"?><xliff xmlns="urn:example:x"/>'

    with pytest.raises(InvalidResourceError, match="Not a valid XLIFF namespace"):
        _ = XliffFileLoader().load(document, "en")


def test_an_unsupported_version_is_refused() -> None:
    document = '<?xml version="1.0"?><xliff xmlns="urn:oasis:names:tc:xliff:document:3.0"/>'

    with pytest.raises(InvalidResourceError, match=r'loading XLIFF version "3\.0"'):
        _ = XliffFileLoader().load(document, "en")


def test_load_notes() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "withnote.xlf", "en", "domain1")

    assert catalogue.get_metadata("foo", "domain1") == {
        "source": "foo",
        "notes": [{"priority": 1, "content": "foo"}],
        "id": "1",
        "file": {"original": "file.ext"},
    }
    # message without target
    assert catalogue.get_metadata("extra", "domain1") == {
        "source": "extrasource",
        "notes": [{"content": "bar", "from": "foo"}],
        "id": "2",
        "file": {"original": "file.ext"},
    }
    # message with empty target
    assert catalogue.get_metadata("key", "domain1") == {
        "source": "key",
        "notes": [{"content": "baz"}, {"priority": 2, "from": "bar", "content": "qux"}],
        "id": "123",
        "file": {"original": "file.ext"},
    }


def test_text_of_inline_elements_is_left_out() -> None:
    document = _xliff12(
        '<trans-unit id="1"><source>k</source><target>a<g id="g1">b</g>c</target></trans-unit>'
    )

    catalogue = XliffFileLoader().load(document, "en")

    assert catalogue.get("k") == "ac"


def test_catalogue_metadata_is_read_from_properties() -> None:
    document = _xliff12('<trans-unit id="1"><source>k</source></trans-unit>').replace(
        "<body>",
        '<header><prop-group><prop prop-type="key">value</prop></prop-group></header><body>',
    )

    catalogue = XliffFileLoader().load(document, "en", "domain1")

    assert catalogue.get_catalogue_metadata("", "domain1") == {"key": "value"}


def test_load_version2() -> None:
    resource = FIXTURES / "resources-2.0.xlf"

    catalogue = XliffFileLoader().load(resource, "en", "domain1")

    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]
    assert len(catalogue.all()["domain1"]) == 3
    assert all(isinstance(text, str) for text in catalogue.all("domain1").values())
    # target attributes
    assert catalogue.get_metadata("bar", "domain1") == {"target-attributes": {"order": "1"}}


def test_load_version2_with_catalog_meta() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "resources-catalog-meta.xlf", "en")

    assert catalogue.get_catalogue_metadata() == {"key": "value"}


def test_load_version2_with_note_meta() -> None:
    resource = FIXTURES / "resources-notes-meta.xlf"

    catalogue = XliffFileLoader().load(resource, "en", "domain1")

    assert catalogue.get_resources() == [resource.resolve()]
    assert catalogue.defines("foo", "domain1")
    assert catalogue.get_metadata("foo", "domain1") == {
        "notes": [
            {"category": "state", "content": "new"},
            {"category": "approved", "content": "true"},
            {"category": "section", "priority": "1", "content": "user login"},
        ]
    }
    assert catalogue.defines("baz", "domain1")
    assert catalogue.get_metadata("baz", "domain1") == {
        "notes": [
            {"id": "x", "content": "x_content"},
            {"appliesTo": "target", "category": "quality", "content": "Fuzzy"},
        ]
    }


def test_load_version2_with_multi_segment_unit() -> None:
    resource = FIXTURES / "resources-2.0-multi-segment-unit.xlf"

    catalogue = XliffFileLoader().load(resource, "en", "domain1")

    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]
    for source in ("foo", "bar"):
        assert catalogue.get(source, "domain1") == f"{source} (translated)"
        metadata = catalogue.get_metadata(source, "domain1")
        assert metadata == {
            "segment-attributes": {"id": f"id-{source}"},
            "notes": [{"category": "processed", "content": "true"}],
        }


def test_load_with_multiple_file_nodes() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "resources-multi-files.xlf", "en", "domain1")

    assert catalogue.get_metadata("foo", "domain1") == {
        "source": "foo",
        "id": "1",
        "file": {"original": "file.ext"},
    }
    assert catalogue.get_metadata("test", "domain1") == {
        "source": "test",
        "notes": [{"content": "note"}],
        "id": "4",
        "file": {"original": "otherfile.ext"},
    }


def test_load_version2_with_name() -> None:
    catalogue = XliffFileLoader().load(FIXTURES / "resources-2.0-name.xlf", "en", "domain1")

    assert catalogue.all("domain1") == {
        "foo": "bar",
        "bar": "baz",
        "baz": "foo",
        "qux": "qux source",
    }


def test_load_version2_with_segment_attributes() -> None:
    catalogue = XliffFileLoader().load(
        FIXTURES / "resources-2.0-segment-attributes.xlf", "en", "domain1"
    )

    assert catalogue.get_metadata("foo", "domain1") == {
        "segment-attributes": {"state": "translated"}
    }
    assert catalogue.get_metadata("key", "domain1") == {
        "segment-attributes": {"state": "translated", "subState": "My Value"}
    }


def test_a_large_document_loads(tmp_path: Path) -> None:
    units = "".join(
        f'<trans-unit id="{n}"><source>k{n}</source><target>v{n}</target></trans-unit>'
        for n in range(2_000)
    )
    resource = tmp_path / "large.xlf"
    _ = resource.write_text(_xliff12(units), encoding="utf-8")

    catalogue = XliffFileLoader().load(resource, "en")

    assert len(catalogue.all("messages")) == 2_000
    assert catalogue.get("k1999") == "v1999"
