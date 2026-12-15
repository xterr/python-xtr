"""PDFs and screenshots made by a Gotenberg 9 server, and every PDF operation it runs.

A builder per Gotenberg route collects what one request sends — the files, the form fields,
the headers — starting from the defaults the application configured, and hands the result
back as a stream a processor reads: into memory, a file, a storage, or an HTTP response.

An application reaches the builders through :class:`Gotenberg`: :meth:`Gotenberg.pdf` makes
those of the routes making or reading a PDF, :meth:`Gotenberg.screenshot` those taking a
screenshot, each a new one per call.
"""

from __future__ import annotations

from .gotenberg import Gotenberg
from .gotenberg_interface import GotenbergInterface
from .gotenberg_pdf import GotenbergPdf
from .gotenberg_pdf_interface import GotenbergPdfInterface
from .gotenberg_screenshot import GotenbergScreenshot
from .gotenberg_screenshot_interface import GotenbergScreenshotInterface

__all__ = [
    "Gotenberg",
    "GotenbergInterface",
    "GotenbergPdf",
    "GotenbergPdfInterface",
    "GotenbergScreenshot",
    "GotenbergScreenshotInterface",
]
