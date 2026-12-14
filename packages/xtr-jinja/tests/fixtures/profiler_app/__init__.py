"""An application served in development with the web profiler, rendering templates.

The kernel scans this package for its configuration and its routes files; the tests serve the
routes rendering its templates, then read the ``jinja`` panel of each request's profile.
"""

from __future__ import annotations
