"""Requests answered later: Gotenberg delivers the file, and how it went, to a webhook.

The webhook is the test process's own server, which Gotenberg reaches from its container.
"""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING

import pytest

from tests.live.answers import PDF, entry, with_unknown_field
from tests.live.marks import LIVE
from tests.live.samples import PAGE

if TYPE_CHECKING:
    from tests.live.callback_server import CallbackServer
    from xtr_gotenberg import GotenbergInterface
    from xtr_gotenberg.builder.pdf import HtmlPdfBuilder

pytestmark = list(LIVE)


@pytest.fixture
def webhook() -> str:
    """The path this test's webhook URLs are under, which no other test's are."""
    return f"/webhooks/{secrets.token_hex(8)}"


def _delivered(
    gotenberg: GotenbergInterface, callback_server: CallbackServer, webhook: str
) -> HtmlPdfBuilder:
    """A page printed to PDF, delivered to the webhook under ``webhook``."""
    return (
        gotenberg.pdf()
        .html()
        .content_raw(PAGE)
        .webhook_url(
            callback_server.url(f"{webhook}/success"), callback_server.url(f"{webhook}/events")
        )
    )


async def test_the_file_is_uploaded_to_the_success_url(
    gotenberg: GotenbergInterface, callback_server: CallbackServer, webhook: str
) -> None:
    _ = await _delivered(gotenberg, callback_server, webhook).generate_async()

    upload = await callback_server.delivery(f"{webhook}/success")

    assert (upload.method, upload.headers["content-type"], upload.body[: len(PDF)]) == (
        "POST",
        "application/pdf",
        PDF,
    )


async def test_the_success_is_posted_to_the_events_url_under_the_trace(
    gotenberg: GotenbergInterface, callback_server: CallbackServer, webhook: str
) -> None:
    _ = await _delivered(gotenberg, callback_server, webhook).trace("live-success").generate_async()

    event = (await callback_server.delivery(f"{webhook}/events")).json()

    assert (entry(event, "correlationId"), entry(event, "event")) == (
        "live-success",
        "webhook.success",
    )


async def test_a_request_gotenberg_cannot_read_is_reported_to_the_events_url(
    gotenberg: GotenbergInterface, callback_server: CallbackServer, webhook: str
) -> None:
    _ = await with_unknown_field(_delivered(gotenberg, callback_server, webhook)).generate_async()

    event = (await callback_server.delivery(f"{webhook}/events")).json()

    assert (entry(event, "event"), entry(event, "error", "status")) == ("webhook.error", 400)
