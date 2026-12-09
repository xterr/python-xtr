"""The key an id the store lacks is checked against, so every rejection does the same work."""

from __future__ import annotations

from functools import cache

from cryptography.hazmat.primitives.asymmetric import ec

from xtr_security_webauthn._fido2 import cose_es256_key

__all__ = ["dummy_public_key"]


@cache
def dummy_public_key() -> bytes:
    """Return a P-256 public key, as a credential stores one, made once per process.

    A sign-in naming an id the store lacks still has its signature checked —
    against this key — so that it reaches its refusal after the work a real
    id's refusal does. The key pair is made in memory the first time this is
    asked for, its private half let go of at once: no signature ever verifies
    against it, and it is never configured, logged or stored.
    """
    return cose_es256_key(ec.generate_private_key(ec.SECP256R1()).public_key())
