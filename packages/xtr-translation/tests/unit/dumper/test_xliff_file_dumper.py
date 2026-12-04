"""A domain written as an XLIFF 1.2 or 2.0 document."""

from __future__ import annotations

import base64
import hashlib
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.catalogue_without_metadata import CatalogueWithoutMetadata
from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.xliff_file_dumper import XliffFileDumper
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.loader.xliff_file_loader import XliffFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX

if TYPE_CHECKING:
    from pathlib import Path

_LONG_ID = "translation.key.that.is.longer.than.eighty.characters.should.not.have.name.attribute"


def _expected(fixture: str) -> str:
    return (FIXTURES / fixture).read_text(encoding="utf-8")


def _cdata_catalogue() -> MessageCatalogue:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar", "key": "", "key.with.cdata": "<source> & <target>"})
    catalogue.set_metadata("foo", {"notes": [{"priority": 1, "from": "bar", "content": "baz"}]})
    catalogue.set_metadata("key", {"notes": [{"content": "baz"}, {"content": "qux"}]})
    return catalogue


def test_format_catalogue() -> None:
    formatted = XliffFileDumper().format_catalogue(
        _cdata_catalogue(), "messages", {"default_locale": "fr_FR"}
    )

    assert formatted == _expected("resources-clean.xlf")


def test_format_catalogue_xliff2() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.set_catalogue_metadata("key", "value")
    catalogue.add(
        {
            "foo": "bar",
            "key": "",
            "key.with.cdata": "<source> & <target>",
            _LONG_ID: "value",
        }
    )
    catalogue.set_metadata("key", {"target-attributes": {"order": 1}})

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR", "xliff_version": "2.0"}
    )

    assert formatted == _expected("resources-2.0-clean.xlf")


def test_format_icu_catalogue_xliff2() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar"}, "messages" + INTL_DOMAIN_SUFFIX)

    formatted = XliffFileDumper().format_catalogue(
        catalogue,
        "messages" + INTL_DOMAIN_SUFFIX,
        {"default_locale": "fr_FR", "xliff_version": "2.0"},
    )

    assert formatted == _expected("resources-2.0+intl-icu.xlf")


def test_format_catalogue_with_custom_tool_info() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar"})
    options = {
        "default_locale": "en_US",
        "tool_info": {
            "tool-id": "foo",
            "tool-name": "foo",
            "tool-version": "0.0",
            "tool-company": "Foo",
        },
    }

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", options)

    assert formatted == _expected("resources-tool-info.xlf")


def test_format_catalogue_with_target_attributes_metadata() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar"})
    catalogue.set_metadata("foo", {"target-attributes": {"state": "needs-translation"}})

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR"}
    )

    assert formatted == _expected("resources-target-attributes.xlf")


def test_format_catalogue_with_notes_metadata() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar", "baz": "biz"})
    catalogue.set_metadata(
        "foo",
        {
            "notes": [
                {"category": "state", "content": "new"},
                {"category": "approved", "content": "true"},
                {"category": "section", "content": "user login", "priority": "1"},
            ]
        },
    )
    catalogue.set_metadata(
        "baz",
        {
            "notes": [
                {"id": "x", "content": "x_content"},
                {"appliesTo": "target", "category": "quality", "content": "Fuzzy"},
            ]
        },
    )

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR", "xliff_version": "2.0"}
    )

    assert formatted == _expected("resources-notes-meta.xlf")


def test_dump_catalogue_with_xliff_extension(tmp_path: Path) -> None:
    dumper = XliffFileDumper("xliff")

    dumper.dump(_cdata_catalogue(), {"path": tmp_path, "default_locale": "fr_FR"})

    written = (tmp_path / "messages.en_US.xliff").read_text(encoding="utf-8")
    assert written == _expected("resources-clean.xlf")


def test_empty_metadata_notes() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"empty": "notes", "full": "notes"})
    catalogue.set_metadata("empty", {"notes": []})
    catalogue.set_metadata(
        "full",
        {
            "notes": [
                {
                    "category": "file-source",
                    "priority": 1,
                    "content": "test/path/to/translation/Example.1.html.twig:27",
                }
            ]
        },
    )

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR", "xliff_version": "2.0"}
    )

    assert formatted == _expected("resources-2.0-empty-notes.xlf")


def test_format_catalogue_xliff2_with_segment_attributes() -> None:
    catalogue = MessageCatalogue("en_US")
    catalogue.add({"foo": "bar", "key": ""})
    catalogue.set_metadata("foo", {"segment-attributes": {"state": "translated"}})
    catalogue.set_metadata(
        "key", {"segment-attributes": {"state": "translated", "subState": "My Value"}}
    )

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR", "xliff_version": "2.0"}
    )

    assert formatted == _expected("resources-2.0-segment-attributes.xlf")


@pytest.mark.parametrize("source", ["foo", "", "caf\u00e9 \u4e2d", "a" * 500])
def test_a_unit_id_is_the_start_of_the_digest_of_its_source(source: str) -> None:
    digest = hashlib.blake2b(source.encode(), digest_size=16).digest()
    expected = base64.b64encode(digest).decode()[:7].replace("/", ".").replace("+", "_")
    catalogue = MessageCatalogue("en", {"messages": {source: "x"}})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert f'<trans-unit id="{expected}" ' in formatted


def test_the_source_locale_is_english_by_default() -> None:
    catalogue = MessageCatalogue("fr", {"messages": {"foo": "bar"}})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"xliff_version": "2.0"})

    assert 'srcLang="en" trgLang="fr"' in formatted


def test_an_unsupported_version_is_refused() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    with pytest.raises(InvalidArgumentError, match=r'dumping XLIFF version "3\.0"'):
        _ = XliffFileDumper().format_catalogue(catalogue, "messages", {"xliff_version": "3.0"})


@pytest.mark.parametrize(
    "options",
    [
        {"xliff_version": 2.0},
        {"default_locale": 1},
        {"tool_info": "foo"},
        {"tool_info": {"tool-id": 1}},
    ],
)
def test_an_option_of_the_wrong_type_is_refused(options: dict[str, object]) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    with pytest.raises(InvalidArgumentError, match=next(iter(options))):
        _ = XliffFileDumper().format_catalogue(catalogue, "messages", options)


def test_a_catalogue_without_metadata_is_written_without_any() -> None:
    catalogue = CatalogueWithoutMetadata("en_US", {"messages": {"foo": "bar"}})

    formatted = XliffFileDumper().format_catalogue(
        catalogue, "messages", {"default_locale": "fr_FR"}
    )

    assert formatted == _expected("resources-clean.xlf").split("<trans-unit")[0] + (
        '<trans-unit id="BBNuJPh" resname="foo">\n'
        "        <source>foo</source>\n"
        "        <target>bar</target>\n"
        "      </trans-unit>\n"
        "    </body>\n"
        "  </file>\n"
        "</xliff>\n"
    )


_TRICKY = {
    "a & b": "1 < 2 > 0",
    'quote "x"': "end ]]> here",
    "line\nbreak\ttab": "carriage\rreturn",
    "caf\u00e9": "th\u00e9 \u4e2d",
    "plain": "text",
}


@pytest.mark.parametrize("version", ["1.2", "2.0"])
def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path, version: str) -> None:
    catalogue = MessageCatalogue("fr", {"messages": _TRICKY})
    catalogue.set_catalogue_metadata("key", "value")

    XliffFileDumper().dump(catalogue, {"path": tmp_path, "xliff_version": version})

    loaded = XliffFileLoader().load(tmp_path / "messages.fr.xlf", "fr")
    assert loaded.all("messages") == _TRICKY
    assert loaded.get_catalogue_metadata() == {"key": "value"}


def test_a_target_holding_the_end_of_a_cdata_section_is_split() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"k": "a]]>b"}})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert re.search(r"<target><!\[CDATA\[a\]\]\]\]><!\[CDATA\[>b\]\]></target>", formatted)


def test_an_empty_domain_is_an_empty_body() -> None:
    formatted = XliffFileDumper().format_catalogue(
        MessageCatalogue("en"), "messages", {"default_locale": "en"}
    )

    assert "    </header>\n    <body/>\n  </file>\n" in formatted


def test_an_empty_domain_is_an_empty_file_in_xliff2() -> None:
    formatted = XliffFileDumper().format_catalogue(
        MessageCatalogue("en"), "messages", {"default_locale": "en", "xliff_version": "2.0"}
    )

    assert formatted.endswith('trgLang="en">\n  <file id="messages.en"/>\n</xliff>\n')


def test_an_empty_domain_loads_back_empty(tmp_path: Path) -> None:
    # A 2.0 file must hold a unit, so only a 1.2 document can carry an empty domain.
    XliffFileDumper().dump(MessageCatalogue("en", {"messages": {}}), {"path": tmp_path})

    loaded = XliffFileLoader().load(tmp_path / "messages.en.xlf", "en")

    assert loaded.all("messages") == {}


def test_a_note_without_content_is_left_out_of_xliff1() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})
    catalogue.set_metadata("foo", {"notes": [{"priority": 1}, {"content": "kept"}, "odd"]})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert re.findall(r"<note[^>]*>[^<]*</note>", formatted) == ["<note>kept</note>"]


def _navbar_catalogue() -> MessageCatalogue:
    catalogue = MessageCatalogue(
        "fr", {"messages": {"navbar.home": "Accueil", "navbar.about": "À propos"}}
    )
    catalogue.set_metadata("navbar.home", {"source": "Home"})
    catalogue.set_metadata("navbar.about", {"source": "About"})
    return catalogue


def test_a_source_metadata_is_written_as_the_source_in_xliff1() -> None:
    formatted = XliffFileDumper().format_catalogue(
        _navbar_catalogue(), "messages", {"default_locale": "en"}
    )

    assert re.findall(r"<source>[^<]*</source>", formatted) == [
        "<source>Home</source>",
        "<source>About</source>",
    ]
    assert re.findall(r'resname="[^"]*"', formatted) == [
        'resname="navbar.home"',
        'resname="navbar.about"',
    ]
    assert "<target>Accueil</target>" in formatted


def test_a_source_metadata_is_written_as_the_source_in_xliff2() -> None:
    formatted = XliffFileDumper().format_catalogue(
        _navbar_catalogue(), "messages", {"default_locale": "en", "xliff_version": "2.0"}
    )

    assert re.findall(r"<source>[^<]*</source>", formatted) == [
        "<source>Home</source>",
        "<source>About</source>",
    ]
    assert re.findall(r' name="[^"]*"', formatted) == [
        ' name="navbar.home"',
        ' name="navbar.about"',
    ]


def test_a_message_without_source_metadata_has_its_id_as_source() -> None:
    catalogue = MessageCatalogue("fr", {"messages": {"navbar.home": "Accueil"}})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert "<source>navbar.home</source>" in formatted


def test_an_unnamed_xliff2_unit_keeps_its_id_as_source(tmp_path: Path) -> None:
    # The loader reads the id of an unnamed unit from its source, so the id must stay there.
    key = "a" * 101
    catalogue = MessageCatalogue("fr", {"messages": {key: "Accueil"}})
    catalogue.set_metadata(key, {"source": "Home"})
    XliffFileDumper().dump(catalogue, {"path": tmp_path, "xliff_version": "2.0"})

    formatted = (tmp_path / "messages.fr.xlf").read_text(encoding="utf-8")

    assert "name=" not in formatted
    assert f"<source>{key}</source>" in formatted
    assert list(XliffFileLoader().load(tmp_path / "messages.fr.xlf", "fr").all("messages")) == [key]


def test_a_source_metadata_that_is_not_text_is_ignored() -> None:
    catalogue = MessageCatalogue("fr", {"messages": {"navbar.home": "Accueil"}})
    catalogue.set_metadata("navbar.home", {"source": ["not", "a", "string"]})

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert "<source>navbar.home</source>" in formatted


def test_a_source_survives_a_load_dump_round_trip() -> None:
    document = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">\n'
        '  <file source-language="en" target-language="fr" datatype="plaintext"'
        ' original="file.ext">\n'
        "    <body>\n"
        '      <trans-unit id="1" resname="navbar.home">\n'
        "        <source>Home</source>\n"
        "        <target>Accueil</target>\n"
        "      </trans-unit>\n"
        "    </body>\n"
        "  </file>\n"
        "</xliff>\n"
    )
    catalogue = XliffFileLoader().load(document, "fr")

    formatted = XliffFileDumper().format_catalogue(catalogue, "messages", {"default_locale": "en"})

    assert catalogue.all("messages") == {"navbar.home": "Accueil"}
    assert 'resname="navbar.home"' in formatted
    assert "<source>Home</source>" in formatted
