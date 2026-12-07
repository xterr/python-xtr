"""What an application's own models implement for the second step to read.

:class:`PreferredProviderInterface` — a user naming the second factor they
would rather be asked for first.
"""

from __future__ import annotations

from .preferred_provider_interface import PreferredProviderInterface

__all__ = ["PreferredProviderInterface"]
