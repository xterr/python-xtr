"""What an application reaches Gotenberg through."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .gotenberg_interface import GotenbergInterface

if TYPE_CHECKING:
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.value_object.health_status import HealthStatus
    from xtr_gotenberg.value_object.version import Version

    from .gotenberg_pdf_interface import GotenbergPdfInterface
    from .gotenberg_screenshot_interface import GotenbergScreenshotInterface

__all__ = ["Gotenberg"]


@final
class Gotenberg(GotenbergInterface):
    """Reaches the Gotenberg server: the builders of its routes, and the server's own state.

    It hands out the two facades it was given, and asks the server through the client that
    sends every builder's request, so the server whose health and version it reports is the
    one the documents are made by.
    """

    __slots__ = ("_client", "_gotenberg_pdf", "_gotenberg_screenshot")

    def __init__(
        self,
        gotenberg_pdf: GotenbergPdfInterface,
        gotenberg_screenshot: GotenbergScreenshotInterface,
        client: GotenbergClientInterface,
    ) -> None:
        """Reach Gotenberg through these; nothing is asked of the server yet.

        Args:
            gotenberg_pdf: Makes the builders of the routes making or reading a PDF.
            gotenberg_screenshot: Makes the builders of the routes taking a screenshot.
            client: Asks the server for its health and its version.
        """
        self._gotenberg_pdf: GotenbergPdfInterface = gotenberg_pdf
        self._gotenberg_screenshot: GotenbergScreenshotInterface = gotenberg_screenshot
        self._client: GotenbergClientInterface = client

    @override
    def pdf(self) -> GotenbergPdfInterface:
        """Return what makes the builders of the routes making or reading a PDF."""
        return self._gotenberg_pdf

    @override
    def screenshot(self) -> GotenbergScreenshotInterface:
        """Return what makes the builders of the routes taking a screenshot."""
        return self._gotenberg_screenshot

    @override
    async def health(self) -> HealthStatus:
        """Ask the server whether it can make documents; down is an answer, not a failure."""
        return await self._client.health()

    @override
    async def version(self) -> Version:
        """Ask the server which Gotenberg release it runs."""
        return await self._client.version()
