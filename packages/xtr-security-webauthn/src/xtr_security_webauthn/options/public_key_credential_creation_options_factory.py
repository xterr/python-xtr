"""A registration's options, made from a named profile and announced."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.event.public_key_credential_creation_options_created_event import (
    PublicKeyCredentialCreationOptionsCreatedEvent,
)
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters

from .creation_profile_config import CreationProfileConfig

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )
    from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
    from xtr_security_webauthn.public_key_credential_user_entity import (
        PublicKeyCredentialUserEntity,
    )

__all__ = ["PublicKeyCredentialCreationOptionsFactory"]


@final
class PublicKeyCredentialCreationOptionsFactory:
    """Makes a registration's options from the profile a firewall names, and announces them.

    Every options made carry a challenge of their own, from the operating
    system's random source, and ask whether the passkey is kept
    (``credProps``), which the record stores. The passkeys the user holds
    already are excluded, so an authenticator holding one says so rather than
    registering a second.
    """

    __slots__ = ("_event_dispatcher", "_profiles", "_rp")

    def __init__(
        self,
        rp: PublicKeyCredentialRpEntity,
        event_dispatcher: EventDispatcherInterface,
        profiles: Mapping[str, CreationProfileConfig] | None = None,
    ) -> None:
        """Make options for the relying party ``rp`` from ``profiles``.

        Args:
            rp: The relying party the passkeys are made for.
            event_dispatcher: Where the options made are announced.
            profiles: The profiles by name; only the default one, named
                ``"default"``, when none are given.
        """
        self._rp: PublicKeyCredentialRpEntity = rp
        self._event_dispatcher: EventDispatcherInterface = event_dispatcher
        self._profiles: Mapping[str, CreationProfileConfig] = (
            profiles if profiles is not None else {"default": CreationProfileConfig()}
        )

    async def create(
        self,
        profile_name: str,
        user: PublicKeyCredentialUserEntity,
        *,
        exclude_credentials: Sequence[PublicKeyCredentialDescriptor] = (),
    ) -> PublicKeyCredentialCreationOptions:
        """Return the options registering a passkey for ``user``, as ``profile_name`` says.

        Args:
            profile_name: The name of the profile the options are made from.
            user: The user the passkey is registered for.
            exclude_credentials: The passkeys the user holds already.

        Raises:
            InvalidConfigurationError: When no profile is named ``profile_name``.
        """
        profile = self._profiles.get(profile_name)
        if profile is None:
            raise InvalidConfigurationError(
                f'The creation profile "{profile_name}" is not configured; configure it under '
                '"creation_profiles", or name one that is.'
            )
        options = PublicKeyCredentialCreationOptions(
            rp=self._rp,
            user=user,
            challenge=secrets.token_bytes(profile.challenge_length),
            pub_key_cred_params=tuple(
                PublicKeyCredentialParameters(alg=algorithm) for algorithm in profile.algorithms
            ),
            timeout=profile.timeout,
            exclude_credentials=tuple(exclude_credentials),
            authenticator_selection=AuthenticatorSelectionCriteria(
                authenticator_attachment=profile.authenticator_attachment,
                resident_key=profile.resident_key,
                user_verification=profile.user_verification,
            ),
            hints=profile.hints,
            attestation=profile.attestation,
            extensions=AuthenticationExtensions({"credProps": True}),
        )
        _ = await self._event_dispatcher.dispatch(
            PublicKeyCredentialCreationOptionsCreatedEvent(options)
        )
        return options
