"""The endpoints a signed-in user lists, renames and removes their passkeys at."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import json_answer

from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn.event.credential_record_removed_event import (
    CredentialRecordRemovedEvent,
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.options_storage._session_items import drop_pending

from ._admitted import Admitted
from ._answers import error_answer, not_found, posted_object
from ._messages import INVALID_LABEL, INVALID_REQUEST, LAST_SIGN_IN_METHOD, NOT_FOUND
from ._passkey_guard import current_credential_of

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory

    from ._passkey_guard import PasskeyGuard

__all__ = ["PasskeyController"]


@final
class PasskeyController:
    """Lists, renames and removes the signed-in user's passkeys.

    The list asks a finished sign-in on a firewall running passkeys; renaming
    and removing are checked as every passkey change is (see
    :mod:`xtr_security_webauthn.controller._passkey_guard`).

    - ``list_action`` answers the passkeys — each with its name, dates,
      model, whether it syncs, and whether this sign-in used it — and what a
      page hands the browser's signal calls.
    - ``rename_action`` takes ``{"credential_id", "label"}`` and changes the
      name alone; nothing that signs in changed, so nothing is announced.
    - ``remove_action`` takes ``{"credential_id"}``: the last passkey of a
      user with no other way in is kept, ``409 last_sign_in_method``;
      otherwise it is removed, the session's pending ceremonies dropped, and
      the removal announced with a
      :class:`~xtr_security_webauthn.event.CredentialRecordRemovedEvent`,
      then on the family's :class:`~xtr_security_http.event.FactorChangedEvent`.
      Every session the passkey signed in is signed out at its next request.

    A passkey another user holds and an unknown id are one answer,
    ``404 credential_not_found``.
    """

    __slots__ = ("_event_dispatcher", "_guard", "_inventories")

    def __init__(
        self,
        guard: PasskeyGuard,
        inventories: ServiceLocator[PasskeyInventory],
        event_dispatcher: EventDispatcherInterface,
    ) -> None:
        """Manage passkeys through the service the locator holds.

        Args:
            guard: Checks each request.
            inventories: Holds the service managing a user's passkeys.
            event_dispatcher: Where a removal is announced.
        """
        self._guard = guard
        self._inventories = inventories
        self._event_dispatcher = event_dispatcher

    @override
    def __repr__(self) -> str:
        """Name the type."""
        return f"{type(self).__name__}()"

    async def list_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Answer the signed-in user's passkeys, and the data to signal.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        signed_in = await self._guard.signed_in(request)
        if signed_in is None:
            return not_found(response)
        user, token, firewall = signed_in
        inventory = await self._inventories.get(None)
        listing = await inventory.listing(
            firewall.realm, user, current=current_credential_of(token)
        )
        return await json_answer(response, HTTPStatus.OK, listing)

    async def rename_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Give the passkey the request names the label it posts.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        admitted = await self._guard.admit(request, response)
        if not isinstance(admitted, Admitted):
            return admitted
        posted = await posted_object(request)
        label = None if posted is None else posted.get("label")
        encoded = None if posted is None else posted.get("credential_id")
        if not isinstance(label, str) or not isinstance(encoded, str):
            return await _invalid(response)
        try:
            normalized = normalized_label(label)
        except InvalidDataError:
            return await error_answer(
                response, HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_label", INVALID_LABEL
            )
        credential_id = decoded_base64url(encoded)
        inventory = await self._inventories.get(None)
        if credential_id is None or not await inventory.rename(
            admitted.firewall.realm, admitted.user, credential_id, normalized
        ):
            return await _not_found(response)
        return await json_answer(response, HTTPStatus.OK, {"status": "renamed"})

    async def remove_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Remove the passkey the request names, unless it is the user's last way in.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        admitted = await self._guard.admit(request, response)
        if not isinstance(admitted, Admitted):
            return admitted
        posted = await posted_object(request)
        encoded = None if posted is None else posted.get("credential_id")
        if not isinstance(encoded, str):
            return await _invalid(response)
        credential_id = decoded_base64url(encoded)
        if credential_id is None:
            return await _not_found(response)
        realm = admitted.firewall.realm
        inventory = await self._inventories.get(None)
        removal = await inventory.remove(realm, admitted.user, credential_id)
        if removal.outcome == "last_sign_in_method":
            return await error_answer(
                response, HTTPStatus.CONFLICT, "last_sign_in_method", LAST_SIGN_IN_METHOD
            )
        if removal.record is None:
            return await _not_found(response)
        if admitted.session is not None:
            await drop_pending(admitted.session)
        _ = await self._event_dispatcher.dispatch(
            CredentialRecordRemovedEvent(
                admitted.user, realm, removal.record, last_passkey=removal.last_passkey
            )
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(admitted.user, realm, "passkey", "removed")
        )
        document = {"status": "removed", "last_passkey": removal.last_passkey}
        return await json_answer(response, HTTPStatus.OK, document)


async def _invalid(response: Response) -> Response:
    """Return the refusal of a body naming no passkey, or no label, as a string."""
    return await error_answer(response, HTTPStatus.BAD_REQUEST, "invalid_request", INVALID_REQUEST)


async def _not_found(response: Response) -> Response:
    """Return the one answer for a passkey of another user's and an unknown one."""
    return await error_answer(response, HTTPStatus.NOT_FOUND, "credential_not_found", NOT_FOUND)
