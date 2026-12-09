"""Decoy credentials, offered for a username that holds no passkey.

A username-first sign-in answers every username alike: one that holds passkeys
with their ids, any other with decoys — a :class:`FakeCredentialGeneratorInterface`
makes them, and :class:`SimpleFakeCredentialGenerator` is the one shipped.
"""

from __future__ import annotations

from .fake_credential_generator_interface import FakeCredentialGeneratorInterface
from .simple_fake_credential_generator import SimpleFakeCredentialGenerator

__all__ = ["FakeCredentialGeneratorInterface", "SimpleFakeCredentialGenerator"]
