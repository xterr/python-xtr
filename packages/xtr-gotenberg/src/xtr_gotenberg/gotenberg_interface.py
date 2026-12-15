"""What an application reaches Gotenberg through."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_gotenberg.value_object.health_status import HealthStatus
    from xtr_gotenberg.value_object.version import Version

    from .gotenberg_pdf_interface import GotenbergPdfInterface
    from .gotenberg_screenshot_interface import GotenbergScreenshotInterface

__all__ = ["GotenbergInterface"]


@runtime_checkable
class GotenbergInterface(Protocol):
    """Reaches the Gotenberg server: the builders of its routes, and the server's own state.

    The builders are grouped by what they make — :meth:`pdf` for PDFs, :meth:`screenshot`
    for images — and each is new per call. :meth:`health` and :meth:`version` ask the server
    itself.
    """

    def pdf(self) -> GotenbergPdfInterface:
        """Return what makes the builders of the routes making or reading a PDF."""
        ...

    def screenshot(self) -> GotenbergScreenshotInterface:
        """Return what makes the builders of the routes taking a screenshot."""
        ...

    async def health(self) -> HealthStatus:
        """Ask the server whether it can make documents.

        A server that is down says so, and that is an answer rather than a failure.

        Returns:
            The health the server reports.
        """
        ...

    async def version(self) -> Version:
        """Ask the server which Gotenberg release it runs.

        Returns:
            The release the server reports.
        """
        ...
