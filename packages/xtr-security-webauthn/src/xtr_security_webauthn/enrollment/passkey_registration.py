"""A passkey registered for a signed-in user: its options, then its response."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_clock import SystemClock
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_webauthn._fido2 import read_client_data
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.registration_conflict_error import RegistrationConflictError
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.authenticator_attestation_response_validator import (
        AuthenticatorAttestationResponseValidator,
    )
    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
        PublicKeyCredentialCreationOptionsFactory,
    )
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )
    from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface

__all__ = ["PasskeyRegistration"]


@final
class PasskeyRegistration:
    """Registers a passkey for a signed-in user, in the two steps WebAuthn runs it in.

    :meth:`begin` makes the options — the user under their handle, or a new
    one for a first passkey, the passkeys they hold excluded — and keeps them
    for the response, bound to the user and to the firewall's registration.
    :meth:`finish` takes the options the response signed, which must be the
    same user's, checks the response through every step of the ceremony, and
    stores what it proved: the user first when this is their first passkey,
    as the class the application configured, then the record — and, once it
    is stored, announces it on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`.

    The services a page of the application's own registers passkeys through,
    as the passkey routes do: announcing here, not in a route, is what tells
    the user of every passkey added, whichever entry point added it.
    """

    __slots__ = (
        "_attestation_validator",
        "_clock",
        "_creation_options_factory",
        "_credential_record_repository",
        "_event_dispatcher",
        "_options_storage",
        "_user_entity_class",
        "_user_entity_guesser",
        "_user_entity_repository",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- one parameter per collaborator, then the settings
        self,
        creation_options_factory: PublicKeyCredentialCreationOptionsFactory,
        options_storage: OptionsStorageInterface,
        user_entity_guesser: UserEntityGuesserInterface,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
        attestation_validator: AuthenticatorAttestationResponseValidator,
        event_dispatcher: EventDispatcherInterface,
        *,
        user_entity_class: type[AbstractUserEntity] = UserEntity,
        clock: ClockInterface | None = None,
    ) -> None:
        """Register passkeys through these.

        Args:
            creation_options_factory: Makes a registration's options.
            options_storage: Where the options wait for the response.
            user_entity_guesser: Finds the user's entity, or makes one.
            user_entity_repository: Where the users are kept.
            credential_record_repository: Where the passkeys are kept.
            attestation_validator: Checks a response through the ceremony.
            event_dispatcher: Where a passkey stored is announced.
            user_entity_class: The class a user's entity is stored as.
            clock: The reader of the current instant the options are issued
                at. Defaults to the system clock.
        """
        self._creation_options_factory = creation_options_factory
        self._options_storage = options_storage
        self._user_entity_guesser = user_entity_guesser
        self._user_entity_repository = user_entity_repository
        self._credential_record_repository = credential_record_repository
        self._attestation_validator = attestation_validator
        self._event_dispatcher = event_dispatcher
        self._user_entity_class = user_entity_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def begin(
        self,
        request: ServerRequestInterface,
        user: UserInterface,
        *,
        realm: str,
        creation_profile: str,
        firewall_name: str,
    ) -> PublicKeyCredentialCreationOptions:
        """Return the options registering a passkey for ``user``, kept for the response.

        Args:
            request: The request asking, whose session or cache keeps them.
            user: The signed-in user.
            realm: The realm the passkey signs in to.
            creation_profile: The profile the options are made of.
            firewall_name: The firewall the registration is made on.
        """
        entity = await self._user_entity_guesser.find_user_entity(realm, user)
        held = await self._credential_record_repository.find_all_for_user_entity(entity)
        options = await self._creation_options_factory.create(
            creation_profile,
            self._user_entity_guesser.public_key_credential_user_entity(entity, user),
            exclude_credentials=[record.to_public_key_credential_descriptor() for record in held],
        )
        item = OptionsItem.issue(
            options,
            _scope(firewall_name),
            issued_at=self._clock.now(),
            user_entity=entity,
        )
        await self._options_storage.store(request, item)
        return options

    async def finish(  # noqa: PLR0913 -- the request, its user and response, then where and how it is kept
        self,
        request: ServerRequestInterface,
        user: UserInterface,
        credential: PublicKeyCredential,
        *,
        realm: str,
        firewall_name: str,
        label: str = "",
    ) -> CredentialRecordInterface:
        """Check ``credential`` against the options it answers; store, announce and return it.

        The passkey is announced as ``enrolled`` once its record is stored; a
        response refused is stored nowhere, and announced as nothing.

        Args:
            request: The request posting the response.
            user: The signed-in user, who must be the one the options were
                made for.
            credential: The browser's response.
            realm: The realm the passkey signs in to.
            firewall_name: The firewall the registration is made on.
            label: The name the user gives the passkey, already normalised, or
                empty.

        Raises:
            AuthenticatorResponseVerificationError: When the response carries
                no attestation, no options of this user's registration on the
                firewall carry its challenge, or a step of the ceremony
                refuses it.
            WebauthnError: When the response uses something not accepted.
            RegistrationConflictError: When this first passkey's user was
                stored meanwhile by another registration, under another handle.
            CredentialAlreadyRegisteredError: When the credential id is held
                by a passkey already.
        """
        options, owner = await self._taken(request, user, credential, realm, firewall_name)
        record = await self._attestation_validator.check(credential, options)
        stored = await self._user_entity_repository.find_one_by_user_handle(owner.get_user_handle())
        if stored is None and not await self._user_entity_repository.save_user_entity(
            self._as_configured(owner)
        ):
            raise RegistrationConflictError(
                "Another registration stored this user first; ask for new options."
            )
        labelled = record.rename(label) if label else record
        await self._credential_record_repository.save_credential_record(labelled)
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(user, realm, "passkey", "enrolled")
        )
        return labelled

    async def _taken(
        self,
        request: ServerRequestInterface,
        user: UserInterface,
        credential: PublicKeyCredential,
        realm: str,
        firewall_name: str,
    ) -> tuple[PublicKeyCredentialCreationOptions, UserEntityInterface]:
        """Take the options the response signed; return them and the user they were made for.

        Raises:
            AuthenticatorResponseVerificationError: When the response carries
                no attestation, or no options of this user's registration on
                the firewall carry its challenge.
        """
        response = credential.response
        if not isinstance(response, AuthenticatorAttestationResponse):
            raise AuthenticatorResponseVerificationError("The credential carries no attestation.")
        challenge = read_client_data(response.client_data_json).challenge
        item = await self._options_storage.take(request, challenge)
        owner = None if item is None else item.user_entity
        if (
            item is None
            or owner is None
            or item.scope != _scope(firewall_name)
            or not isinstance(item.options, PublicKeyCredentialCreationOptions)
            or owner.get_realm() != realm
            or owner.get_user_identifier() != user.get_user_identifier()
        ):
            raise AuthenticatorResponseVerificationError(
                "No registration of this user on this firewall carries the challenge."
            )
        return item.options, owner

    def _as_configured(self, entity: UserEntityInterface) -> UserEntityInterface:
        """Return ``entity`` as the class the application stores users as."""
        return self._user_entity_class(
            entity.get_user_handle(),
            entity.get_realm(),
            entity.get_user_identifier(),
            display_name=entity.get_display_name(),
            created_at=entity.get_created_at(),
        )


def _scope(firewall_name: str) -> str:
    """Return the scope a registration on ``firewall_name`` keeps its options under."""
    return f"firewall:{firewall_name}:registration"
