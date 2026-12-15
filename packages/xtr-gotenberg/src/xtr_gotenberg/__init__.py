"""PDFs and screenshots made by a Gotenberg 9 server, and every PDF operation it runs.

A builder per Gotenberg route collects what one request sends — the files, the form fields,
the headers — starting from the defaults the application configured, and hands the result
back as a stream a processor reads: into memory, a file, a storage, or an HTTP response.
"""

from __future__ import annotations

__all__: list[str] = []
