"""The report endpoint, contributed to the application's routes files.

- :func:`csp_report_routes` — resource ``"csp_report"``: ``POST /_csp/report``,
  where browsers post the violation reports of the policy.

An application includes it from one of its routes files —
``app.include_router(resources["csp_report"])`` — and points the policy's
``report-uri``, or a ``reporting_endpoints`` group its ``report-to`` names, at
``/_csp/report``.
"""

from __future__ import annotations

from ._endpoints import csp_report_routes

__all__ = ["csp_report_routes"]
