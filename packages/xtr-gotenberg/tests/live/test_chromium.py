"""The Chromium routes: an HTML page, a URL or Markdown printed to PDF, or captured as an image."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from tests.live.answers import (
    JPEG,
    PNG,
    REFUSED_UNKNOWN_FIELD,
    WEBP,
    FileAnswer,
    FileRoute,
    PdfAnswer,
    check_answer,
    with_unknown_field,
)
from tests.live.marks import LIVE
from tests.live.samples import MARKDOWN_PAGE, PAGE
from xtr_gotenberg.enumeration import ScreenshotFormat
from xtr_gotenberg.exception import ClientError

if TYPE_CHECKING:
    from tests.live.samples import Samples
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)

_ROUTES: Final = {
    "pdf-html": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().html().content_raw(PAGE),
        PdfAnswer(pages=1),
    ),
    "pdf-url": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().url().url(samples.page_url),
        PdfAnswer(pages=1),
    ),
    "pdf-markdown": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().markdown().content_raw(MARKDOWN_PAGE).files(samples.notes)
        ),
        PdfAnswer(pages=1),
    ),
    "screenshot-html": FileRoute(
        lambda gotenberg, samples: gotenberg.screenshot().html().content_raw(PAGE),
        FileAnswer("image/png", PNG),
    ),
    "screenshot-url": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.screenshot().url().url(samples.page_url).format(ScreenshotFormat.WEBP)
        ),
        FileAnswer("image/webp", WEBP),
    ),
    "screenshot-markdown": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.screenshot()
            .markdown()
            .content_raw(MARKDOWN_PAGE)
            .files(samples.notes)
            .format(ScreenshotFormat.JPEG)
        ),
        FileAnswer("image/jpeg", JPEG),
    ),
}


@pytest.mark.parametrize("route", _ROUTES.values(), ids=list(_ROUTES))
async def test_each_route_answers_with_its_file(
    route: FileRoute, gotenberg: GotenbergInterface, samples: Samples
) -> None:
    result = await route.build(gotenberg, samples).generate()

    await check_answer(gotenberg.pdf(), result, route.answer)


@pytest.mark.parametrize("route", _ROUTES.values(), ids=list(_ROUTES))
async def test_each_route_refuses_a_field_it_does_not_know(
    route: FileRoute, gotenberg: GotenbergInterface, samples: Samples
) -> None:
    builder = with_unknown_field(route.build(gotenberg, samples))

    with pytest.raises(ClientError, match=REFUSED_UNKNOWN_FIELD):
        # Read whole, should it come: an answer left unread holds its connection.
        _ = await (await builder.generate()).process()
