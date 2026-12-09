"""The endpoints a signed-in user registers a passkey at: its options, then its response."""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import json_answer

from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn.event.credential_record_registered_event import (
    CredentialRecordRegisteredEvent,
)
from xtr_security_webauthn.exception.credential_already_registered_error import (
    CredentialAlreadyRegisteredError,
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.exception.registration_conflict_error import RegistrationConflictError
from xtr_security_webauthn.exception.webauthn_error import WebauthnError
from xtr_security_webauthn.public_key_credential_loader import PublicKeyCredentialLoader

from ._admitted import Admitted
from ._answers import error_answer, posted_object
from ._messages import (
    ALREADY_REGISTERED,
    INVALID_CREDENTIAL,
    INVALID_LABEL,
    INVALID_REQUEST,
    REGISTRATION_CONFLICT,
    TOO_MANY_REQUESTS,
)
from ._passkey_guard import current_credential_of

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn._options_limiter import OptionsLimiter
    from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory
    from xtr_security_webauthn.enrollment.passkey_registration import PasskeyRegistration
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential

    from ._passkey_guard import PasskeyGuard

__all__ = ["PasskeyRegistrationController"]

_KIND = "passkey"
"""The kind of factor a passkey is announced as."""


@final
class PasskeyRegistrationController:
    """Registers a passkey for the signed-in user.

    Each action is checked first as every passkey change is (see
    :mod:`xtr_security_webauthn.controller._passkey_guard`): a finished,
    recent sign-in that proved its second factor where the user holds one, on
    a firewall running passkeys, in a request a script sent.

    - ``options_action`` counts the client under the firewall's limit for
      options, then answers the options registering a passkey, kept for the
      response and bound to the user.
    - ``result_action`` takes ``{"credential": ..., "label"?: ...}``; the
      response is checked against the options it answers, which must be this
      user's, and stored: ``201`` with the passkey as the list shows it. Any
      failed check is ``422 invalid_credential``, one message for all.

    A registration is announced with a
    :class:`~xtr_security_webauthn.event.CredentialRecordRegisteredEvent`
    once stored, then on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`. The services are
    reached through locators, so a firewall without passkeys answers ``404``
    whatever they would refuse.
    """

    __slots__ = (
        "_event_dispatcher",
        "_guard",
        "_inventories",
        "_options_limiters",
        "_registrations",
    )

    def __init__(
        self,
        guard: PasskeyGuard,
        registrations: ServiceLocator[PasskeyRegistration],
        inventories: ServiceLocator[PasskeyInventory],
        options_limiters: ServiceLocator[OptionsLimiter],
        event_dispatcher: EventDispatcherInterface,
    ) -> None:
        """Register through the services the locators hold.

        Args:
            guard: Checks each request.
            registrations: Holds the registration service.
            inventories: Holds the service listing a user's passkeys.
            options_limiters: Holds each firewall's count of options asked.
            event_dispatcher: Where a registration is announced.
        """
        self._guard = guard
        self._registrations = registrations
        self._inventories = inventories
        self._options_limiters = options_limiters
        self._event_dispatcher = event_dispatcher

    @override
    def __repr__(self) -> str:
        """Name the type."""
        return f"{type(self).__name__}()"

    async def options_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Answer the options registering a passkey for the signed-in user.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        admitted = await self._guard.admit(request, response)
        if not isinstance(admitted, Admitted):
            return admitted
        waited = await self._waited(admitted, request)
        if waited:
            return await error_answer(
                response,
                HTTPStatus.TOO_MANY_REQUESTS,
                "too_many_requests",
                TOO_MANY_REQUESTS,
                retry_after=waited,
            )
        registration = await self._registrations.get(None)
        options = await registration.begin(
            request,
            admitted.user,
            realm=admitted.firewall.realm,
            creation_profile=admitted.firewall.creation_profile,
            firewall_name=admitted.firewall.name,
        )
        return await json_answer(response, HTTPStatus.OK, options.to_json())

    async def result_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Check and store the passkey the request posts.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        admitted = await self._guard.admit(request, response)
        if not isinstance(admitted, Admitted):
            return admitted
        posted = await posted_object(request)
        label = None if posted is None else posted.get("label", "")
        if posted is None or "credential" not in posted or not isinstance(label, str):
            return await error_answer(
                response, HTTPStatus.BAD_REQUEST, "invalid_request", INVALID_REQUEST
            )
        try:
            normalized = normalized_label(label) if label else ""
        except InvalidDataError:
            return await error_answer(
                response, HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_label", INVALID_LABEL
            )
        return await self._registered(admitted, request, response, posted["credential"], normalized)

    async def _registered(
        self,
        admitted: Admitted,
        request: ServerRequestInterface,
        response: Response,
        document: object,
        label: str,
    ) -> Response:
        """Check, store and announce the credential ``document`` holds; answer what came of it."""
        registration = await self._registrations.get(None)
        try:
            record = await registration.finish(
                request,
                admitted.user,
                _loaded(document),
                realm=admitted.firewall.realm,
                firewall_name=admitted.firewall.name,
                label=label,
            )
        except RegistrationConflictError:
            return await error_answer(
                response, HTTPStatus.CONFLICT, "registration_conflict", REGISTRATION_CONFLICT
            )
        except CredentialAlreadyRegisteredError:
            return await error_answer(
                response, HTTPStatus.CONFLICT, "credential_already_registered", ALREADY_REGISTERED
            )
        except WebauthnError:
            # Every failed step, and anything the package does not accept, is
            # one answer: which step refused goes to the log and the events.
            return await error_answer(
                response, HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_credential", INVALID_CREDENTIAL
            )
        realm = admitted.firewall.realm
        _ = await self._event_dispatcher.dispatch(
            CredentialRecordRegisteredEvent(admitted.user, realm, record)
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(admitted.user, realm, _KIND, "enrolled")
        )
        inventory = await self._inventories.get(None)
        listed = await inventory.listed(record, current=current_credential_of(admitted.token))
        return await json_answer(
            response, HTTPStatus.CREATED, {"status": "registered", "passkey": listed}
        )

    async def _waited(self, admitted: Admitted, request: ServerRequestInterface) -> int:
        """Count the request's client; return how many seconds it must wait, or ``0``."""
        qualifier = admitted.firewall.options_limiter
        if qualifier is None:
            return 0
        limiter = await self._options_limiters.get(qualifier)
        return await limiter.consume(request)


def _loaded(document: object) -> PublicKeyCredential:
    """Return the credential ``document`` holds, read as a posted body is.

    Raises:
        InvalidDataError: When it holds none.
    """
    return PublicKeyCredentialLoader().load(json.dumps(document).encode())
