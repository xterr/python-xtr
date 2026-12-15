from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from xtr_gotenberg.builder.behavior.office import ViewerPreferencesBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.enumeration import InitialView, Magnification, PageLayout
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_TOGGLES: Final[Mapping[str, str]] = {
    "resize_window_to_initial_page": "resizeWindowToInitialPage",
    "center_window": "centerWindow",
    "open_in_full_screen_mode": "openInFullScreenMode",
    "display_pdf_document_title": "displayPDFDocumentTitle",
    "hide_viewer_menubar": "hideViewerMenubar",
    "hide_viewer_toolbar": "hideViewerToolbar",
    "hide_viewer_window_controls": "hideViewerWindowControls",
}
"""Each preference turned on or off, by its setter, with the field Gotenberg reads it from."""


def _setter(name: str) -> Callable[..., object]:
    """Return the setter ``name`` as its class declares it, called with the builder first."""
    return OfficePdfBuilder.configuration_nodes()[name].setter


def test_initial_view_is_sent_as_gotenberg_names_it(builder: OfficePdfBuilder) -> None:
    body = builder.initial_view(InitialView.THUMBNAILS).build_payload().body

    assert body == {"initialView": "thumbnails"}


def test_magnification_is_sent_as_gotenberg_names_it(builder: OfficePdfBuilder) -> None:
    body = builder.magnification(Magnification.FIT_WIDTH).build_payload().body

    assert body == {"magnification": "fitWidth"}


def test_page_layout_is_sent_as_gotenberg_names_it(builder: OfficePdfBuilder) -> None:
    body = builder.page_layout(PageLayout.TWO_COLUMN_RIGHT).build_payload().body

    assert body == {"pageLayout": "twoColumnRight"}


@pytest.mark.parametrize("page", [1, 12])
def test_initial_page_is_sent_as_its_number(builder: OfficePdfBuilder, page: int) -> None:
    assert builder.initial_page(page).build_payload().body == {"initialPage": str(page)}


@pytest.mark.parametrize("page", [0, -1])
def test_initial_page_below_1_is_refused(builder: OfficePdfBuilder, page: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="1 or more"):
        _ = builder.initial_page(page)


@pytest.mark.parametrize("zoom", [1, 250])
def test_zoom_is_sent_in_percent(builder: OfficePdfBuilder, zoom: int) -> None:
    assert builder.zoom(zoom).build_payload().body == {"zoom": str(zoom)}


@pytest.mark.parametrize("zoom", [0, -100])
def test_zoom_below_1_is_refused(builder: OfficePdfBuilder, zoom: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="1 or more"):
        _ = builder.zoom(zoom)


@pytest.mark.parametrize("levels", [-1, 1, 10])
def test_open_bookmark_levels_is_sent_as_its_number(builder: OfficePdfBuilder, levels: int) -> None:
    body = builder.open_bookmark_levels(levels).build_payload().body

    assert body == {"openBookmarkLevels": str(levels)}


@pytest.mark.parametrize("levels", [0, 11, -2])
def test_open_bookmark_levels_other_than_minus_1_or_1_to_10_is_refused(
    builder: OfficePdfBuilder, levels: int
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="-1, or from 1 to 10"):
        _ = builder.open_bookmark_levels(levels)


@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_a_preference_is_turned_on_by_its_bare_call(
    builder: OfficePdfBuilder, name: str, field: str
) -> None:
    _ = _setter(name)(builder)

    assert builder.build_payload().body == {field: "true"}


@pytest.mark.parametrize(("enabled", "sent"), [(True, "true"), (False, "false")])
@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_a_preference_is_sent_as_given(
    builder: OfficePdfBuilder, name: str, field: str, enabled: bool, sent: str
) -> None:
    _ = _setter(name)(builder, enabled)

    assert builder.build_payload().body == {field: sent}


def test_every_setter_hands_back_the_builder(builder: OfficePdfBuilder) -> None:
    returned = [
        builder.initial_view(InitialView.OUTLINE),
        builder.initial_page(2),
        builder.magnification(Magnification.ZOOM),
        builder.zoom(150),
        builder.page_layout(PageLayout.ONE_COLUMN),
        builder.open_bookmark_levels(2),
        *(_setter(name)(builder) for name in _TOGGLES),
    ]

    assert all(setter is builder for setter in returned)


def test_every_preference_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()
    expected: dict[str, object] = {
        "initial_view": InitialView,
        "initial_page": int,
        "magnification": Magnification,
        "zoom": int,
        "page_layout": PageLayout,
        "open_bookmark_levels": int,
        **dict.fromkeys(_TOGGLES, bool),
    }

    assert {name: nodes[name].value_type for name in expected} == expected


def test_it_declares_no_other_preference() -> None:
    declared = {name for name in vars(ViewerPreferencesBehavior) if not name.startswith("_")}

    assert declared == {
        "initial_view",
        "initial_page",
        "magnification",
        "zoom",
        "page_layout",
        "open_bookmark_levels",
        *_TOGGLES,
    }
