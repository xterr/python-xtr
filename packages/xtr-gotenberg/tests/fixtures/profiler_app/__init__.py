"""An application served in development with the web profiler, making documents with Gotenberg.

The kernel scans this package for its configuration and its routes files; the tests serve the
routes that make documents — Gotenberg answered by the mock HTTP transport — then read the
``gotenberg`` panel of each request's profile.
"""

from __future__ import annotations
