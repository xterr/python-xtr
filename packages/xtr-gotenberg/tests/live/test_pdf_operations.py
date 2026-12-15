"""The PDF operation routes, each running one operation, and the pipe route running several."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from tests.live.answers import (
    PNG,
    REFUSED_UNKNOWN_FIELD,
    ZIP,
    FileAnswer,
    FileRoute,
    PdfAnswer,
    check_answer,
    with_unknown_field,
)
from tests.live.marks import LIVE
from tests.live.samples import NOTES, PASSWORD
from xtr_gotenberg.enumeration import ColorTarget, PaperSize, RemediationProfile
from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.stage import DeleteStage, RotateStage
from xtr_gotenberg.value_object import Bookmark, Placement, RedactionRegion

if TYPE_CHECKING:
    from tests.live.samples import Samples
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)

_TEXT: Final = "text/plain; charset=utf-8"
# Never reached: the request is refused, or its answer not checked, before Gotenberg calls it.
_TIMESTAMP_AUTHORITY: Final = "http://timestamp.invalid/"

_ROUTES: Final = {
    "merge": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().merge().files(samples.document, samples.form),
        PdfAnswer(pages=3),
    ),
    "split": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().split().files(samples.document).every(1),
        FileAnswer("application/zip", ZIP),
    ),
    "select": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().select().files(samples.document).pages("2"),
        PdfAnswer(pages=1),
    ),
    "delete": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().delete().files(samples.document).pages("1"),
        PdfAnswer(pages=1),
    ),
    "insert": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().insert().files(samples.document).source(samples.form).at(2)
        ),
        PdfAnswer(pages=3),
    ),
    "compose": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf()
            .compose()
            .files(samples.document)
            .paper_size(PaperSize.A4)
            .placements(Placement(source_page=1), Placement(source_page=2, x=300))
        ),
        PdfAnswer(pages=1),
    ),
    "rotate": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().rotate().files(samples.document).angle(90),
        PdfAnswer(pages=2),
    ),
    "stamp-text": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().stamp_text().files(samples.document).text("X"),
        PdfAnswer(pages=2),
    ),
    "stamp-image": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().stamp_image().files(samples.document).image(samples.logo)
        ),
        PdfAnswer(pages=2),
    ),
    "stamp-pdf": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().stamp_pdf().files(samples.document).source(samples.form)
        ),
        PdfAnswer(pages=2),
    ),
    "set-form": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().set_form().files(samples.form).fields({"customer": "Ada"})
        ),
        PdfAnswer(pages=1),
    ),
    "flatten-form": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().flatten_form().files(samples.form),
        PdfAnswer(pages=1),
    ),
    "flatten-transparency": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().flatten_transparency().files(samples.document),
        PdfAnswer(pages=2),
    ),
    "convert-colors": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().convert_colors().files(samples.document).target(ColorTarget.GRAY)
        ),
        PdfAnswer(pages=2),
    ),
    "redact": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf()
            .redact()
            .files(samples.document)
            .regions(RedactionRegion(page=1, x=0, y=0, width=200, height=200))
        ),
        PdfAnswer(pages=2),
    ),
    "autotag": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().autotag().files(samples.document),
        PdfAnswer(pages=2),
    ),
    "set-metadata": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().set_metadata().files(samples.document).title("Live")
        ),
        PdfAnswer(pages=2),
    ),
    "clear-metadata": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().clear_metadata().files(samples.document),
        PdfAnswer(pages=2),
    ),
    "set-bookmarks": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf()
            .set_bookmarks()
            .files(samples.document)
            .bookmarks(Bookmark("One", 1), Bookmark("Two", 2))
        ),
        PdfAnswer(pages=2),
    ),
    "attach": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().attach().files(samples.document).file(("notes.txt", NOTES))
        ),
        PdfAnswer(pages=2),
    ),
    "detach": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().detach().files(samples.attached).name("notes.txt")
        ),
        PdfAnswer(pages=2),
    ),
    "render": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().render().files(samples.document).pages("1"),
        FileAnswer("image/png", PNG),
    ),
    "extract-attachments": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().extract_attachments().files(samples.attached),
        FileAnswer(_TEXT, NOTES),
    ),
    "extract-text": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().extract_text().files(samples.document),
        FileAnswer(_TEXT, b"Hello"),
    ),
    "optimize": FileRoute(
        lambda gotenberg, samples: gotenberg.pdf().optimize().files(samples.document),
        PdfAnswer(pages=2),
    ),
    "encrypt": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().encrypt().files(samples.document).user_password(PASSWORD)
        ),
        PdfAnswer(pages=2, password=PASSWORD),
    ),
    "decrypt": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().decrypt().files(samples.encrypted).password(PASSWORD)
        ),
        PdfAnswer(pages=2),
    ),
    "remediate": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().remediate().files(samples.document).profile(RemediationProfile.PDF_A_2B)
        ),
        PdfAnswer(pages=2),
    ),
    "sign": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf()
            .sign()
            .files(samples.document)
            .certificate(samples.certificate)
            .certificate_password(PASSWORD)
        ),
        PdfAnswer(pages=2),
    ),
    "timestamp": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf().timestamp().files(samples.document).timestamp_url(_TIMESTAMP_AUTHORITY)
        ),
        PdfAnswer(pages=2),
    ),
    "pipe": FileRoute(
        lambda gotenberg, samples: (
            gotenberg.pdf()
            .pipe()
            .files(samples.document)
            .stages(DeleteStage(pages="1"), RotateStage(angle=90))
        ),
        PdfAnswer(pages=1),
    ),
}

_SKIPPED: Final = {
    "timestamp": pytest.mark.skip(
        reason="timestamping needs an RFC 3161 timestamp authority the Gotenberg container "
        "reaches, and none runs beside the suite"
    ),
}


@pytest.mark.parametrize(
    "route",
    [pytest.param(route, id=name, marks=_SKIPPED.get(name, ())) for name, route in _ROUTES.items()],
)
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
