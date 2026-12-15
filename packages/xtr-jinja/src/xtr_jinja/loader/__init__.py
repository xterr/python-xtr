"""Where templates are read from.

Templates live in directories grouped into namespaces, so every bundle ships its templates
under its own name and the application overrides any of them by listing its own directory
first.
"""

from __future__ import annotations

from .filesystem_loader import FilesystemLoader

__all__ = ["FilesystemLoader"]
