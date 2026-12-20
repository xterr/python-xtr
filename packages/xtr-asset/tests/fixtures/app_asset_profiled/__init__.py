"""An application served in development with the web profiler, loading a Vite build's entry.

The kernel scans this package for its configuration, its routes file and nothing else; the
tests serve pages writing the entry's tags — through the renderer, and through a template —
then read the ``asset`` panel of each request's profile.
"""

from __future__ import annotations
