"""Steps 1 and 2 of a passkey sign-in: the assertion posted, and the options it answers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_core.exception import BadCredentialsError
from xtr_security_http.util import media_type_of

from xtr_security_webauthn._fido2 import read_client_data
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.public_key_credential_loader import PublicKeyCredentialLoader
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn.options_storage.options_item import OptionsItem
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential

__all__ = ["posted_assertion", "taken_options"]

_JSON = "application/json"


async def posted_assertion(request: ServerRequestInterface) -> PublicKeyCredential:
    """Return the credential ``request`` posted, as a script posts it: exactly JSON.

    A form a foreign page submits cannot carry that media type, so the exact
    match is the sign-in's proof that a script of the page sent it.

    Raises:
        BadCredentialsError: When the body is not exactly ``application/json``,
            or when it is JSON but holds no credential the loader can read.
    """
    if media_type_of(request) != _JSON:
        raise BadCredentialsError("A passkey sign-in posts exactly application/json.")
    try:
        return PublicKeyCredentialLoader().load(await request.get_body().get_contents())
    except InvalidDataError as error:
        raise BadCredentialsError("The body holds no credential.") from error


async def taken_options(
    options_storages: ServiceLocator[OptionsStorageInterface],
    request: ServerRequestInterface,
    credential: PublicKeyCredential,
    scope: str,
) -> OptionsItem:
    """Take the options whose challenge the assertion signed, for this firewall's sign-in.

    Every refusal here depends on the challenge alone, never on the id, so
    none tells anything about the passkeys the store holds. The options are
    taken whatever comes next: they answer one attempt.

    Raises:
        BadCredentialsError: When the credential carries no assertion, its
            client data does not read, or no options of ``scope`` carry its
            challenge — none were issued, they ended, or another firewall or
            ceremony issued them.
    """
    response = credential.response
    if not isinstance(response, AuthenticatorAssertionResponse):
        raise BadCredentialsError("The credential posted carries no assertion.")
    challenge = read_client_data(response.client_data_json).challenge
    storage = await options_storages.get(None)
    item = await storage.take(request, challenge)
    if (
        item is None
        or item.scope != scope
        or not isinstance(item.options, PublicKeyCredentialRequestOptions)
    ):
        raise BadCredentialsError("No options of this sign-in carry the challenge.")
    return item
