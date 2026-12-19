"""Telling a violation report that is noise from one worth reading."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

__all__ = ["NoiseDetectorInterface"]


@runtime_checkable
class NoiseDetectorInterface(Protocol):
    """Tells whether a violation report is noise, to be dropped unread.

    Most reports a policy draws are not the page's doing: a browser extension
    injecting a script, a browser loading a page of its own. A detector names
    one such cause. One registered under the ``csp.report_filter`` tag is asked
    about every report the endpoint receives.
    """

    def match(self, report: Report, request: ServerRequestInterface) -> bool:
        """Tell whether ``report``, posted with ``request``, is noise.

        Args:
            report: The report, read from the request's body.
            request: The request that carried it, for a detector that reads
                its headers.
        """
        ...
