"""A sign-in's options, made and about to be handed to the browser."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

__all__ = ["PublicKeyCredentialRequestOptionsCreatedEvent"]


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialRequestOptionsCreatedEvent(Event):
    """Announces the options a sign-in was started with, as the browser gets them.

    Attributes:
        options: The options made.
    """

    options: PublicKeyCredentialRequestOptions

    def get_options(self) -> PublicKeyCredentialRequestOptions:
        """Return the options made."""
        return self.options
