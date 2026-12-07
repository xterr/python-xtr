"""A second sign-in step for xtr security, after the first factor.

A user who enrolled a second factor signs in in two steps. The first factor — a
password, an OpenID Connect login — leaves a pending token that can do nothing
but finish the second step or abandon it, and a code from an authenticator app,
a backup code or a trusted device finishes it.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__"]

try:
    __version__ = version("xtr-security-two-factor")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree with no installed metadata to read; having no
    # version is better than refusing to import.
    __version__ = "0+unknown"
