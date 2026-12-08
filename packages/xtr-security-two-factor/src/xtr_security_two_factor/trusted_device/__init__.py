"""Browsers a user trusted to skip the second step, on a record the server keeps.

- :class:`TrustedDeviceManagerInterface` — trusts a browser, tells a trusted
  one, forgets them; :class:`TrustedDeviceManager` is the one shipped.
- :class:`FactorGeneration` — the generation of a user's second factors a
  trusted browser is bound to.
- :class:`TrustedDeviceCookie` — the cookie a browser is given, staged on the
  request; :class:`TrustedDeviceCookieListener` writes it onto the response.
"""

from __future__ import annotations

from .factor_generation import FactorGeneration
from .trusted_device_cookie import TrustedDeviceCookie
from .trusted_device_cookie_listener import TrustedDeviceCookieListener
from .trusted_device_manager import TrustedDeviceManager
from .trusted_device_manager_interface import TrustedDeviceManagerInterface

__all__ = [
    "FactorGeneration",
    "TrustedDeviceCookie",
    "TrustedDeviceCookieListener",
    "TrustedDeviceManager",
    "TrustedDeviceManagerInterface",
]
