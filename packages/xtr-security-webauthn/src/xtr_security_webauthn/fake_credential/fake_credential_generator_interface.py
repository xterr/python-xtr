"""What makes the decoy credentials a username-first sign-in offers for a user holding none."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )

__all__ = ["FakeCredentialGeneratorInterface"]


@runtime_checkable
class FakeCredentialGeneratorInterface(Protocol):
    """Makes decoy credentials for a username, and recognises one from its id alone.

    A username-first sign-in that answered a username holding no passkey with
    an empty list would tell anyone who asks which usernames hold passkeys.
    Decoys close that: the same username always gets the same ones, shaped as
    real credentials, so asking twice tells nothing. The server recognises a
    decoy posted back from its id alone, with nothing stored, and answers it
    as it answers any credential it does not hold — never telling the browser
    to forget it.
    """

    def generate(self, normalised_username: str) -> Sequence[PublicKeyCredentialDescriptor]:
        """Return the decoys of ``normalised_username``, the same ones every time.

        Raises:
            InvalidConfigurationError: When no usable secret is configured.
        """
        ...

    def check_secret(self) -> None:
        """Refuse when no usable secret is configured, making no decoy.

        A username-first sign-in asks this before it looks anything up, so a
        deployment without a usable secret fails the same whether or not the
        username holds a passkey here.

        Raises:
            InvalidConfigurationError: When no usable secret is configured.
        """
        ...

    def is_fake(self, credential_id: bytes) -> bool:
        """Tell whether ``credential_id`` is a decoy this generator made, in constant time."""
        ...
