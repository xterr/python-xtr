"""A registration's options, made and about to be handed to the browser."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.public_key_credential_creation_options import (
        PublicKeyCredentialCreationOptions,
    )

__all__ = ["PublicKeyCredentialCreationOptionsCreatedEvent"]


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialCreationOptionsCreatedEvent(Event):
    """Announces the options a registration was started with, as the browser gets them.

    An application auditing registrations, or counting them, hears each one
    here before any authenticator is asked.

    Attributes:
        options: The options made.
    """

    options: PublicKeyCredentialCreationOptions

    def get_options(self) -> PublicKeyCredentialCreationOptions:
        """Return the options made."""
        return self.options
