from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from xtr_gotenberg.builder.behavior.office import ExportBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_TOGGLES: Final[Mapping[str, str]] = {
    "export_form_fields": "exportFormFields",
    "allow_duplicate_field_names": "allowDuplicateFieldNames",
    "native_bookmarks": "nativeBookmarks",
    "export_bookmarks_to_pdf_destination": "exportBookmarksToPdfDestination",
    "export_placeholders": "exportPlaceholders",
    "export_notes": "exportNotes",
    "export_notes_in_margin": "exportNotesInMargin",
    "export_notes_pages": "exportNotesPages",
    "export_only_notes_pages": "exportOnlyNotesPages",
    "export_hidden_slides": "exportHiddenSlides",
    "use_transition_effects": "useTransitionEffects",
    "convert_ooo_target_to_pdf_target": "convertOooTargetToPdfTarget",
    "export_links_relative_fsys": "exportLinksRelativeFsys",
    "add_original_document_as_stream": "addOriginalDocumentAsStream",
}
"""Each export option, by its setter, with the field Gotenberg reads it from."""


def _setter(name: str) -> Callable[..., object]:
    """Return the setter ``name`` as its class declares it, called with the builder first."""
    return OfficePdfBuilder.configuration_nodes()[name].setter


@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_export_option_is_turned_on_by_its_bare_call(
    builder: OfficePdfBuilder, name: str, field: str
) -> None:
    _ = _setter(name)(builder)

    assert builder.build_payload().body == {field: "true"}


@pytest.mark.parametrize(("enabled", "sent"), [(True, "true"), (False, "false")])
@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_export_option_is_sent_as_given(
    builder: OfficePdfBuilder, name: str, field: str, enabled: bool, sent: str
) -> None:
    _ = _setter(name)(builder, enabled)

    assert builder.build_payload().body == {field: sent}


@pytest.mark.parametrize("name", _TOGGLES)
def test_an_export_option_hands_back_the_builder(builder: OfficePdfBuilder, name: str) -> None:
    assert _setter(name)(builder) is builder


def test_every_export_option_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()

    assert {name: nodes[name].value_type for name in _TOGGLES} == dict.fromkeys(_TOGGLES, bool)


def test_it_declares_no_other_option() -> None:
    declared = {name for name in vars(ExportBehavior) if not name.startswith("_")}

    assert declared == set(_TOGGLES)
