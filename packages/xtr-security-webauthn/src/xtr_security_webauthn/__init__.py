"""Passkeys and security keys for xtr security.

A passkey is a key pair a user's device or password manager holds for one site.
The package runs the two ceremonies of the W3C WebAuthn recommendation over it:
registering a passkey for a signed-in user, and signing in with one.

CBOR, COSE keys and the attestation formats are read by python-fido2 behind one
private module; everything the package hands out is its own typed value.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__"]

try:
    __version__ = version("xtr-security-webauthn")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree with no installed metadata to read; having no
    # version is better than refusing to import.
    __version__ = "0+unknown"
