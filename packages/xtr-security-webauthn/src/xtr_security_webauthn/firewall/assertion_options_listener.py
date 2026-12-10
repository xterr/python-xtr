"""The options of a passkey sign-in, answered on the firewall's options path."""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_clock import SystemClock
from xtr_http_kernel.bridge import Response as FrameworkResponse
from xtr_security_http.firewall.abstract_listener import AbstractListener
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import json_response, media_type_of

from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential_loader import MAX_CREDENTIAL_SIZE

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_kernel.bridge import StarletteHttpFactoryInterface
    from xtr_http_kernel.event.request_event import RequestEvent
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface
    from xtr_security_http import HttpUtils

    from xtr_security_webauthn._options_limiter import OptionsLimiter
    from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
        PublicKeyCredentialRequestOptionsFactory,
    )
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )
    from xtr_security_webauthn.user_identifier_normalizer_interface import (
        UserIdentifierNormalizerInterface,
    )
    from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

    from ._offered_credentials import OfferedCredentials

__all__ = ["AssertionOptionsListener"]

_JSON: Final = "application/json"


@final
class AssertionOptionsListener(AbstractListener):
    """Answers a script asking the firewall for a passkey sign-in's options.

    The body is exactly JSON — ``{"username": "..."}`` for a username-first
    sign-in, ``{}`` for a usernameless one — or the request is refused
    ``400``. Each client is counted first, under the firewall's limit for
    options; past it, it is told how long to wait. A username-first sign-in
    offers the user's passkeys, or decoys of the same shape for a username
    holding none here; a usernameless one offers any. The options are kept,
    and their user with them when they offer the user's own passkeys, so the
    passkey signing in must be that user's; then they are answered in JSON
    no cache keeps.

    Answering stops the chain: the options and check paths need no access
    rule. Everything that may refuse — the stores, the limiter's secret, the
    pending options' storage, the decoys' secret — is reached when a request
    needs it, so the firewall's other requests are served whatever it would
    refuse.
    """

    __slots__ = (
        "_bridge",
        "_clock",
        "_firewall_name",
        "_http_utils",
        "_identifier_normalizer",
        "_offered_credentials",
        "_options_limiter",
        "_options_limiters",
        "_options_path",
        "_options_storages",
        "_realm",
        "_request_options_factories",
        "_request_profile",
        "_response_factory",
        "_user_verification",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- the firewall's collaborators, then its settings by name
        self,
        http_utils: HttpUtils,
        bridge: StarletteHttpFactoryInterface,
        response_factory: ResponseFactoryInterface,
        request_options_factories: ServiceLocator[PublicKeyCredentialRequestOptionsFactory],
        options_storages: ServiceLocator[OptionsStorageInterface],
        offered_credentials: OfferedCredentials,
        options_limiters: ServiceLocator[OptionsLimiter],
        *,
        firewall_name: str,
        options_path: str,
        realm: str,
        request_profile: str,
        user_verification: UserVerificationRequirement | None = None,
        identifier_normalizer: UserIdentifierNormalizerInterface | None = None,
        options_limiter: str | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Answer the firewall's requests for options.

        Args:
            http_utils: Matches the options path.
            bridge: Turns an answer into what the framework sends.
            response_factory: Builds the JSON answers.
            request_options_factories: Makes a sign-in's options.
            options_storages: Where the options wait for the response.
            offered_credentials: Finds the passkeys a username is offered.
            options_limiters: Holds each firewall's count of options asked.
            firewall_name: The firewall the sign-in belongs to.
            options_path: Where the options are asked for.
            realm: The realm the firewall's users' passkeys are kept under.
            request_profile: The profile the options are made of.
            user_verification: Whether the authenticator must verify its user,
                over the profile's; ``None`` keeps the profile's.
            identifier_normalizer: The rule turning a username typed into the
                identifier the user provider loads, or ``None`` to take it as
                typed.
            options_limiter: The qualifier the firewall's count is held under,
                or ``None`` to count nothing.
            clock: The reader of the current instant the options are issued
                at. Defaults to the system clock.
        """
        self._http_utils = http_utils
        self._bridge = bridge
        self._response_factory = response_factory
        self._request_options_factories = request_options_factories
        self._options_storages = options_storages
        self._offered_credentials = offered_credentials
        self._options_limiters = options_limiters
        self._firewall_name = firewall_name
        self._options_path = options_path
        self._realm = realm
        self._request_profile = request_profile
        self._user_verification = user_verification
        self._identifier_normalizer = identifier_normalizer
        self._options_limiter = options_limiter
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def supports(self, request: ServerRequestInterface) -> bool:
        """Take a POST to the options path, and nothing else."""
        return request.get_method() == "POST" and self._http_utils.check_request_path(
            request, self._options_path
        )

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        """Answer the request with the options of a sign-in, or why none are given."""
        request = request_event.request.with_attribute(
            SecurityRequestAttributes.STATE_BAG, request_event.state
        )
        answer = await self._answer(request)
        if isinstance(answer, FrameworkResponse):
            request_event.set_response(answer)
            return
        request_event.set_response(await self._bridge.create_response(answer))

    async def _answer(self, request: ServerRequestInterface) -> ResponseInterface:
        """Return the options ``request`` asks for, kept for its response, or the refusal."""
        if media_type_of(request) != _JSON:
            return await self._invalid()
        waited = await self._waited(request)
        if waited:
            document = {"error": "too_many_requests", "retry_after": waited}
            refused = await json_response(
                self._response_factory, HTTPStatus.TOO_MANY_REQUESTS, document
            )
            return refused.with_header("retry-after", str(waited))
        readable, username = await _posted_username(request)
        if not readable:
            return await self._invalid()
        allowed, owner = (
            ((), None)
            if username is None
            else await self._offered_credentials.offered(self._realm, self._normalized(username))
        )
        factory = await self._request_options_factories.get(None)
        options = await factory.create(
            self._request_profile,
            allow_credentials=allowed,
            user_verification=self._user_verification,
        )
        item = OptionsItem.issue(
            options,
            f"firewall:{self._firewall_name}:login",
            issued_at=self._clock.now(),
            user_entity=owner,
        )
        await (await self._options_storages.get(None)).store(request, item)
        return await json_response(self._response_factory, HTTPStatus.OK, options.to_json())

    async def _waited(self, request: ServerRequestInterface) -> int:
        """Count ``request``'s client; return how many seconds it must wait, or ``0``."""
        if self._options_limiter is None:
            return 0
        limiter = await self._options_limiters.get(self._options_limiter)
        return await limiter.consume(request)

    def _normalized(self, username: str) -> str:
        """Return the identifier the user provider loads for ``username``, by its own rule."""
        if self._identifier_normalizer is None:
            return username
        return self._identifier_normalizer.normalize(username)

    async def _invalid(self) -> ResponseInterface:
        """Return the refusal of a body no options can be made for."""
        document = {"error": "invalid_request"}
        return await json_response(self._response_factory, HTTPStatus.BAD_REQUEST, document)


async def _posted_username(request: ServerRequestInterface) -> tuple[bool, str | None]:
    """Read the username a request's JSON body names, 64 KiB at most.

    Returns:
        Whether the body reads — a JSON object, naming no username or a
        non-empty one — and the username it names, if any.
    """
    body = await request.get_body().get_contents()
    if len(body) > MAX_CREDENTIAL_SIZE:
        return False, None
    try:
        document = cast("object", json.loads(body))
    except ValueError, RecursionError:
        return False, None
    if not isinstance(document, dict):
        return False, None
    username = cast("dict[str, object]", document).get("username")
    if username is None:
        return True, None
    if not isinstance(username, str) or not username:
        return False, None
    return True, username
