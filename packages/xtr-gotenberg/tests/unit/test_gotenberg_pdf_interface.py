from __future__ import annotations

from typing import TYPE_CHECKING, get_protocol_members

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import GotenbergPdfInterface

if TYPE_CHECKING:
    from xtr_gotenberg.builder.pdf import HtmlPdfBuilder, MergePdfBuilder

METHODS = frozenset(
    {
        "html",
        "url",
        "markdown",
        "office",
        "merge",
        "split",
        "select",
        "delete",
        "insert",
        "compose",
        "rotate",
        "stamp_text",
        "stamp_image",
        "stamp_pdf",
        "set_metadata",
        "clear_metadata",
        "set_bookmarks",
        "set_form",
        "flatten_form",
        "flatten_transparency",
        "convert_colors",
        "redact",
        "autotag",
        "attach",
        "detach",
        "optimize",
        "encrypt",
        "decrypt",
        "remediate",
        "sign",
        "timestamp",
        "render",
        "extract_attachments",
        "extract_text",
        "pipe",
        "info",
        "read_metadata",
        "read_bookmarks",
        "list_attachments",
        "read_form",
        "validate",
    }
)
"""One method per route making or reading a PDF."""


def test_it_offers_one_method_per_pdf_route() -> None:
    assert get_protocol_members(GotenbergPdfInterface) == METHODS


def test_the_pdf_facade_satisfies_the_interface() -> None:
    assert isinstance(FacadeServices().gotenberg_pdf(), GotenbergPdfInterface)


def test_a_class_offering_some_routes_only_does_not_satisfy_the_interface() -> None:
    class _TwoRoutes:
        def html(self) -> HtmlPdfBuilder:
            return FacadeServices().gotenberg_pdf().html()

        def merge(self) -> MergePdfBuilder:
            return FacadeServices().gotenberg_pdf().merge()

    assert not isinstance(_TwoRoutes(), GotenbergPdfInterface)
