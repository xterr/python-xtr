"""The routes reading PDFs, each answering with JSON keyed by the name of each PDF read."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

import pytest

from tests.live.answers import REFUSED_UNKNOWN_FIELD, entry, with_unknown_field
from tests.live.marks import LIVE
from tests.live.samples import Samples
from xtr_gotenberg import GotenbergPdfInterface
from xtr_gotenberg.builder import AbstractJsonBuilder
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import ClientError

if TYPE_CHECKING:
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)


@final
@dataclass(frozen=True, slots=True)
class _ReadRoute:
    """How to ask one route to read a PDF, and one thing it finds there."""

    build: Callable[[GotenbergPdfInterface, Samples], AbstractJsonBuilder]
    at: tuple[str | int, ...]
    """Where the answer holds what is found: the PDF's name, then a key or an index."""
    found: object


_ROUTES: Final = {
    "info": _ReadRoute(
        lambda pdf, samples: pdf.info().files(samples.document),
        at=("document.pdf", "pages"),
        found=2,
    ),
    "metadata": _ReadRoute(
        lambda pdf, samples: pdf.read_metadata().files(samples.document),
        at=("document.pdf", "title"),
        found="Live document",
    ),
    "bookmarks": _ReadRoute(
        lambda pdf, samples: pdf.read_bookmarks().files(samples.document),
        at=("document.pdf", 0, "title"),
        found="Hello",
    ),
    "attachments": _ReadRoute(
        lambda pdf, samples: pdf.list_attachments().files(samples.attached),
        at=("attached.pdf", 0, "name"),
        found="notes.txt",
    ),
    "form": _ReadRoute(
        lambda pdf, samples: pdf.read_form().files(samples.form),
        at=("form.pdf", 0, "name"),
        found="customer",
    ),
    "validate": _ReadRoute(
        lambda pdf, samples: (
            pdf.validate().files(samples.document).profile(RemediationProfile.PDF_A_2B)
        ),
        at=("document.pdf", "compliant"),
        found=False,
    ),
}


@pytest.mark.parametrize("route", _ROUTES.values(), ids=list(_ROUTES))
async def test_each_route_answers_with_what_it_found(
    route: _ReadRoute, gotenberg: GotenbergInterface, samples: Samples
) -> None:
    result = await route.build(gotenberg.pdf(), samples).generate()

    assert entry(await result.json(), *route.at) == route.found


@pytest.mark.parametrize("route", _ROUTES.values(), ids=list(_ROUTES))
async def test_each_route_refuses_a_field_it_does_not_know(
    route: _ReadRoute, gotenberg: GotenbergInterface, samples: Samples
) -> None:
    builder = with_unknown_field(route.build(gotenberg.pdf(), samples))

    with pytest.raises(ClientError, match=REFUSED_UNKNOWN_FIELD):
        # Read whole, should it come: an answer left unread holds its connection.
        _ = await (await builder.generate()).json()
