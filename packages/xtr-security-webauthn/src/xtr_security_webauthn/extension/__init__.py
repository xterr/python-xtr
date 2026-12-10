"""How a ceremony's extension outputs are checked.

An :class:`ExtensionOutputCheckerInterface` checks what the client and the
authenticator answered the extensions asked for.
"""

from __future__ import annotations

from .extension_output_checker_interface import ExtensionOutputCheckerInterface

__all__ = ["ExtensionOutputCheckerInterface"]
