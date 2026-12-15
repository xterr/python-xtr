"""The LibreOffice route: an office document converted to PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.live.answers import REFUSED_UNKNOWN_FIELD, PdfAnswer, check_answer, with_unknown_field
from tests.live.marks import LIVE
from xtr_gotenberg.exception import ClientError

if TYPE_CHECKING:
    from tests.live.samples import Samples
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)


async def test_a_document_is_converted_to_pdf(
    gotenberg: GotenbergInterface, samples: Samples
) -> None:
    result = await gotenberg.pdf().office().files(samples.letter).generate()

    await check_answer(gotenberg.pdf(), result, PdfAnswer(pages=1))


async def test_a_field_the_route_does_not_know_is_refused(
    gotenberg: GotenbergInterface, samples: Samples
) -> None:
    builder = with_unknown_field(gotenberg.pdf().office().files(samples.letter))

    with pytest.raises(ClientError, match=REFUSED_UNKNOWN_FIELD):
        # Read whole, should it come: an answer left unread holds its connection.
        _ = await (await builder.generate()).process()
