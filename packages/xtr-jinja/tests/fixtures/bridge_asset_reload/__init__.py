"""An application whose asset manifest the ``ASSET_MANIFEST`` environment variable names.

A test writes the manifest, renders, rewrites it as a build would, and renders the same template
again.
"""

from __future__ import annotations
