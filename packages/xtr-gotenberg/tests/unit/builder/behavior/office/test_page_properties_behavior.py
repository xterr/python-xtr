from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from xtr_gotenberg.builder.behavior.office import PagePropertiesBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_TOGGLES: Final[Mapping[str, str]] = {
    "landscape": "landscape",
    "single_page": "singlePage",
    "skip_empty_pages": "skipEmptyPages",
    "update_indexes": "updateIndexes",
    "show_tracked_changes": "showTrackedChanges",
    "fail_on_missing_fonts": "failOnMissingFonts",
}
"""Each option turned on or off, by its setter, with the field Gotenberg reads it from."""

type _Give = Callable[[OfficePdfBuilder], OfficePdfBuilder]

_ACCEPTED_PAPER: Final[Mapping[str, _Give]] = {
    "none": lambda builder: builder,
    "both sides": lambda builder: builder.paper_width("210mm").paper_height("297mm"),
    "a size": lambda builder: builder.paper_size(PaperSize.A4),
    "a size and its width": lambda builder: builder.paper_size(PaperSize.A4).paper_width(8),
    "a size and its height": lambda builder: builder.paper_size(PaperSize.A4).paper_height(11),
}
"""Each way of giving the paper Gotenberg takes."""

_ONE_PAPER_SIDE: Final[Mapping[str, tuple[_Give, str]]] = {
    "width alone": (lambda builder: builder.paper_width("210mm"), "no height"),
    "height alone": (lambda builder: builder.paper_height("297mm"), "no width"),
}
"""Each side of the paper Gotenberg refuses alone, with what the refusal says is missing."""


def _setter(name: str) -> Callable[..., object]:
    """Return the setter ``name`` as its class declares it, called with the builder first."""
    return OfficePdfBuilder.configuration_nodes()[name].setter


def test_password_is_sent_to_open_a_protected_document(builder: OfficePdfBuilder) -> None:
    assert builder.password("s3cret").build_payload().body == {"password": "s3cret"}


@pytest.mark.parametrize("locale", ["fr", "en-AU", "es-419", "zh-Hans-CN", "DE-de"])
def test_locale_is_sent_as_the_language_tag_given(builder: OfficePdfBuilder, locale: str) -> None:
    assert builder.locale(locale).build_payload().body == {"locale": locale}


@pytest.mark.parametrize(
    "locale", ["", "english", "en_AU", "en-AU-x-private", "en-A", "en-AU\n", "de-DE-1996"]
)
def test_locale_refuses_what_gotenberg_does_not_take_as_a_language_tag(
    builder: OfficePdfBuilder, locale: str
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="language tag"):
        _ = builder.locale(locale)


def test_paper_size_names_a_standard_size_as_gotenberg_reads_it(builder: OfficePdfBuilder) -> None:
    assert builder.paper_size(PaperSize.LETTER).build_payload().body == {"paperSize": "Letter"}


@pytest.mark.parametrize(
    ("length", "sent"),
    [("210mm", "210mm"), ("21.5cm", "21.5cm"), ("8.5in", "8.5in"), ("8.5", "8.5in"), (11, "11in")],
)
def test_a_paper_side_is_sent_as_a_number_and_its_unit(
    builder: OfficePdfBuilder, length: str | float, sent: str
) -> None:
    body = builder.paper_width(length).paper_height(length).build_payload().body

    assert body == {"paperWidth": sent, "paperHeight": sent}


@pytest.mark.parametrize("length", ["8.5xx", "wide", "infin"])
def test_a_paper_width_gotenberg_cannot_read_is_refused(
    builder: OfficePdfBuilder, length: str
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="not a length"):
        _ = builder.paper_width(length)


def test_a_paper_height_gotenberg_cannot_read_is_refused(builder: OfficePdfBuilder) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="not a length"):
        _ = builder.paper_height("tall")


@pytest.mark.parametrize("give", _ACCEPTED_PAPER.values(), ids=list(_ACCEPTED_PAPER))
def test_paper_gotenberg_takes_passes_the_check(builder: OfficePdfBuilder, give: _Give) -> None:
    give(builder)._check_paper_sides()


@pytest.mark.parametrize(("give", "missing"), _ONE_PAPER_SIDE.values(), ids=list(_ONE_PAPER_SIDE))
def test_one_paper_side_without_the_other_or_a_size_is_refused_naming_the_missing_side(
    builder: OfficePdfBuilder, give: _Give, missing: str
) -> None:
    with pytest.raises(MissingRequiredFieldError, match=missing):
        give(builder)._check_paper_sides()


def test_native_pages_names_the_pages_libreoffice_exports(builder: OfficePdfBuilder) -> None:
    assert builder.native_pages("1-4,7").build_payload().body == {"nativePages": "1-4,7"}


@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_option_is_turned_on_by_its_bare_call(
    builder: OfficePdfBuilder, name: str, field: str
) -> None:
    _ = _setter(name)(builder)

    assert builder.build_payload().body == {field: "true"}


@pytest.mark.parametrize(("enabled", "sent"), [(True, "true"), (False, "false")])
@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_option_is_sent_as_given(
    builder: OfficePdfBuilder, name: str, field: str, enabled: bool, sent: str
) -> None:
    _ = _setter(name)(builder, enabled)

    assert builder.build_payload().body == {field: sent}


def test_every_setter_hands_back_the_builder(builder: OfficePdfBuilder) -> None:
    returned = [
        builder.password("s3cret"),
        builder.locale("fr"),
        builder.paper_size(PaperSize.A4),
        builder.paper_width(8),
        builder.paper_height(11),
        builder.native_pages("1"),
        *(_setter(name)(builder) for name in _TOGGLES),
    ]

    assert all(setter is builder for setter in returned)


def test_every_option_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()
    expected: dict[str, object] = {
        "password": str,
        "locale": str,
        "paper_size": PaperSize,
        "paper_width": str | float,
        "paper_height": str | float,
        "native_pages": str,
        **dict.fromkeys(_TOGGLES, bool),
    }

    assert {name: nodes[name].value_type for name in expected} == expected


def test_it_declares_no_other_option() -> None:
    declared = {name for name in vars(PagePropertiesBehavior) if not name.startswith("_")}

    assert declared == {
        "password",
        "locale",
        "paper_size",
        "paper_width",
        "paper_height",
        "native_pages",
        *_TOGGLES,
    }
