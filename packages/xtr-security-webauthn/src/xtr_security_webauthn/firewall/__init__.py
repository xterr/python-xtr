"""The step a passkey firewall adds to its chain.

:class:`AssertionOptionsListener` answers a script asking the firewall's
options path for the options of a passkey sign-in.
"""

from __future__ import annotations

from .assertion_options_listener import AssertionOptionsListener

__all__ = ["AssertionOptionsListener"]
