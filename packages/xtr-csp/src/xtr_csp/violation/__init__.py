"""The violation reports browsers send back, and what is done with them.

A browser breaching a page's policy may report it — to the ``report-uri`` the
policy names, or to the ``report-to`` group a ``Reporting-Endpoints`` header
maps to a URL. :class:`Report` reads either format; the filters in
:mod:`xtr_csp.violation.filter` drop the noise browser extensions cause; the
event in :mod:`xtr_csp.violation.event` hands what is left to the application.
"""

from __future__ import annotations

from .report import Report

__all__ = ["Report"]
