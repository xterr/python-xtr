"""The authenticator a firewall signs a user in with a passkey through."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from xtr_security_http.authenticator.abstract_authenticator import AbstractAuthenticator
from xtr_security_http.authenticator.interactive_authenticator_interface import (
    InteractiveAuthenticatorInterface,
)
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.authenticator.passport.badge.user_badge import UserBadge
from xtr_security_http.authenticator.passport.passport import Passport
from xtr_security_http.entry_point.authentication_entry_point_interface import (
    AuthenticationEntryPointInterface,
)
from xtr_security_http.entry_point.re_authentication_entry_point_interface import (
    ReAuthenticationEntryPointInterface,
)
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import (
    get_target_path,
    is_same_origin,
    json_response,
    remove_target_path,
)

from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.exception.unknown_credential_error import UnknownCredentialError

from ._posted_assertion import posted_assertion, taken_options
from .passport.credentials.webauthn_credentials import WebauthnCredentials

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_foundation import Session
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.exception import AuthenticationError
    from xtr_security_http import HttpUtils
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )

    from ._assertion_lookup import AssertionLookup

__all__ = ["WebauthnAuthenticator"]


# Not final: the firewall's stand-in without a login page is a subclass.
class WebauthnAuthenticator(
    AbstractAuthenticator,
    AuthenticationEntryPointInterface,
    ReAuthenticationEntryPointInterface,
    InteractiveAuthenticatorInterface,
):
    """Signs a user in with the assertion a script posts to the firewall's check path.

    In order: the body must be exactly JSON and hold a credential; the options
    whose challenge it signed are taken, and must be this firewall's sign-in's;
    then the same three operations for every id — record, user, signature —
    before any answer. Every refusal is the family's generic one but a
    credential the store lacks in a usernameless sign-in, named so the page
    can tell the browser to forget it. What passes is a passport of the user,
    which the ceremony checks step by step before the token is made: the
    ordinary token, carrying what the assertion proved.

    An unauthenticated request is sent to the login page.
    """

    __slots__: ClassVar[tuple[str, ...]] = (
        "_always_use_default_target_path",
        "_assertion_lookup",
        "_check_path",
        "_default_target_path",
        "_failure_answer",
        "_firewall_name",
        "_http_utils",
        "_login_path",
        "_options_storages",
        "_realm",
        "_remember_me",
        "_response_factory",
        "_signal_unknown_credentials",
        "_success_answer",
    )

    def __init__(  # noqa: PLR0913 -- the firewall's sign-in: its collaborators, then its settings by name
        self,
        http_utils: HttpUtils,
        response_factory: ResponseFactoryInterface,
        assertion_lookup: AssertionLookup,
        options_storages: ServiceLocator[OptionsStorageInterface],
        *,
        firewall_name: str,
        check_path: str,
        login_path: str | None,
        realm: str,
        remember_me: bool = False,
        signal_unknown_credentials: bool = True,
        default_target_path: str = "/",
        always_use_default_target_path: bool = False,
        success_answer: AuthenticationSuccessHandlerInterface | None = None,
        failure_answer: AuthenticationFailureHandlerInterface | None = None,
    ) -> None:
        """Sign the firewall's users in through its check path.

        Args:
            http_utils: Matches the check path and builds the redirects.
            response_factory: Builds the JSON answers.
            assertion_lookup: Finds the record and the user an assertion names.
            options_storages: Where the sign-in's options wait.
            firewall_name: The firewall the sign-in belongs to.
            check_path: Where the assertion is posted.
            login_path: The page an unauthenticated request is sent to.
            realm: The realm the firewall's users' passkeys are kept under.
            remember_me: Whether a sign-in asks the firewall's remember-me for
                a cookie.
            signal_unknown_credentials: Whether an unknown id is named back.
            default_target_path: Where the JSON answer sends a sign-in no
                page was kept for.
            always_use_default_target_path: Whether the JSON answer always
                names the default, whatever page was kept.
            success_answer: Answers a sign-in, or ``None`` to answer in JSON.
            failure_answer: Answers a refusal, or ``None`` to answer in JSON.
        """
        self._http_utils: HttpUtils = http_utils
        self._response_factory: ResponseFactoryInterface = response_factory
        self._assertion_lookup: AssertionLookup = assertion_lookup
        self._options_storages: ServiceLocator[OptionsStorageInterface] = options_storages
        self._firewall_name: str = firewall_name
        self._check_path: str = check_path
        self._login_path: str | None = login_path
        self._realm: str = realm
        self._remember_me: bool = remember_me
        self._signal_unknown_credentials: bool = signal_unknown_credentials
        self._default_target_path: str = default_target_path
        self._always_use_default_target_path: bool = always_use_default_target_path
        self._success_answer: AuthenticationSuccessHandlerInterface | None = success_answer
        self._failure_answer: AuthenticationFailureHandlerInterface | None = failure_answer

    @override
    def supports(self, request: ServerRequestInterface) -> bool:
        """Take a POST to the check path, and nothing else: strictly a boolean."""
        return request.get_method() == "POST" and self._http_utils.check_request_path(
            request, self._check_path
        )

    @override
    async def authenticate(self, request: ServerRequestInterface) -> Passport:
        """Read the assertion, take its options, and find what it names; return its passport."""
        credential = await posted_assertion(request)
        item = await taken_options(
            self._options_storages, request, credential, f"firewall:{self._firewall_name}:login"
        )
        record, user_entity = await self._assertion_lookup.find(
            credential,
            item,
            realm=self._realm,
            signal_unknown_credentials=self._signal_unknown_credentials,
        )
        return Passport(
            UserBadge(user_entity.get_user_identifier()),
            WebauthnCredentials(credential, item, record, user_entity),
            [RememberMeBadge()] if self._remember_me else [],
        )

    @override
    async def create_token(self, passport: Passport, firewall_name: str) -> TokenInterface:
        """Make the ordinary token, carrying what the ceremony found the assertion proved."""
        token = await super().create_token(passport, firewall_name)
        found = passport.get_attributes()
        for name in WebauthnTokenAttributes.ALL:
            if name in found:
                token.set_attribute(name, found[name])
        return token

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
        firewall_name: str,
    ) -> ResponseInterface | None:
        """Let the configured answer answer, or answer in JSON with where the page goes next.

        The kept page is left for a configured answer to follow — the
        family's default answer reads it and removes it itself.
        """
        session = parked_session_of(request)
        if session is not None:
            _ = await session.remove(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)
        if self._success_answer is not None:
            return await self._success_answer.on_authentication_success(request, token)
        target = await self._target_of(request, session, firewall_name)
        document = {"status": "signed_in", "target_path": target}
        return await json_response(self._response_factory, 200, document)

    async def _target_of(
        self, request: ServerRequestInterface, session: Session | None, firewall_name: str
    ) -> str:
        """Return the page kept for the return trip, removed as it is followed, or the default.

        A kept page is followed only on the request's own origin: the session
        is one more place a value can be planted, and the page follows what
        the answer names. A foreign one is removed all the same. The default
        is the application's own word, and may name another origin.
        """
        if self._always_use_default_target_path or session is None:
            return self._default_target_path
        kept = await get_target_path(session, firewall_name)
        if kept is None:
            return self._default_target_path
        await remove_target_path(session, firewall_name)
        return kept if is_same_origin(request, kept) else self._default_target_path

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface | None:
        """Let the configured answer answer, or answer ``401`` in JSON with the public message.

        An unknown credential is answered with its id, which the client sent
        from its own authenticator, for the page to tell the browser to forget
        it; every other refusal with the family's generic message.
        """
        if self._failure_answer is not None:
            return await self._failure_answer.on_authentication_failure(request, error)
        if isinstance(error, UnknownCredentialError) and error.credential_id is not None:
            document = {"error": "unknown_credential", "credential_id": error.credential_id}
        else:
            document = {"error": error.get_message_key()}
        return await json_response(self._response_factory, 401, document)

    @override
    async def start(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError | None = None,
    ) -> ResponseInterface:
        """Send the caller to the login page."""
        del error
        if self._login_path is None:
            return await json_response(
                self._response_factory, 401, {"error": "authentication_required"}
            )
        return self._http_utils.create_redirect_response(request, self._login_path)

    @override
    async def start_re_authentication(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Ask the signed-in user to sign in again, the login page told who and for what."""
        session = parked_session_of(request)
        if session is not None:
            await session.set(SecurityRequestAttributes.LAST_USERNAME, token.get_user_identifier())
            await session.set(
                SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
                request.get_attribute(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE),
            )
        return await self.start(request)

    @override
    def is_interactive(self) -> bool:
        """Announce the sign-in as the user's own act: the user touched the authenticator."""
        return True
