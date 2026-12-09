"""A sign-in's options, made from a named profile and announced."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.event.public_key_credential_request_options_created_event import (
    PublicKeyCredentialRequestOptionsCreatedEvent,
)
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

from .request_profile_config import RequestProfileConfig

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )
    from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

__all__ = ["PublicKeyCredentialRequestOptionsFactory"]


@final
class PublicKeyCredentialRequestOptionsFactory:
    """Makes a sign-in's options from the profile a firewall names, and announces them.

    Every options made carry a challenge of their own, from the operating
    system's random source, and name the relying party: a browser left to
    take the page's domain could ask for passkeys of another one. An empty
    list of allowed passkeys asks for any the authenticator keeps — a
    usernameless sign-in.
    """

    __slots__ = ("_event_dispatcher", "_profiles", "_rp_id")

    def __init__(
        self,
        rp_id: str,
        event_dispatcher: EventDispatcherInterface,
        profiles: Mapping[str, RequestProfileConfig] | None = None,
    ) -> None:
        """Make options for the relying party ``rp_id`` from ``profiles``.

        Args:
            rp_id: The relying party the passkeys must have been made for.
            event_dispatcher: Where the options made are announced.
            profiles: The profiles by name; only the default one, named
                ``"default"``, when none are given.
        """
        self._rp_id: str = rp_id
        self._event_dispatcher: EventDispatcherInterface = event_dispatcher
        self._profiles: Mapping[str, RequestProfileConfig] = (
            profiles if profiles is not None else {"default": RequestProfileConfig()}
        )

    async def create(
        self,
        profile_name: str,
        *,
        allow_credentials: Sequence[PublicKeyCredentialDescriptor] = (),
        user_verification: UserVerificationRequirement | None = None,
    ) -> PublicKeyCredentialRequestOptions:
        """Return the options of a sign-in, as ``profile_name`` says.

        Args:
            profile_name: The name of the profile the options are made from.
            allow_credentials: The passkeys a username-first sign-in offers;
                none for a usernameless one.
            user_verification: Whether the authenticator must verify its user,
                over the profile's — a firewall's own setting; ``None`` keeps
                the profile's.

        Raises:
            InvalidConfigurationError: When no profile is named ``profile_name``.
        """
        profile = self._profiles.get(profile_name)
        if profile is None:
            raise InvalidConfigurationError(
                f'The request profile "{profile_name}" is not configured; configure it under '
                '"request_profiles", or name one that is.'
            )
        options = PublicKeyCredentialRequestOptions(
            challenge=secrets.token_bytes(profile.challenge_length),
            timeout=profile.timeout,
            rp_id=self._rp_id,
            allow_credentials=tuple(allow_credentials),
            user_verification=(
                user_verification if user_verification is not None else profile.user_verification
            ),
            hints=profile.hints,
        )
        _ = await self._event_dispatcher.dispatch(
            PublicKeyCredentialRequestOptionsCreatedEvent(options)
        )
        return options
