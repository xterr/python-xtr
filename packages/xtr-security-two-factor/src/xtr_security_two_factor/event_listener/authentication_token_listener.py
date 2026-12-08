"""Starting the second step as a first factor's login creates its token."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_core.exception import InvalidArgumentError
from xtr_security_http.authentication.authentication_utils import AuthenticationUtils
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents

    from xtr_security_two_factor.authentication_context_factory_interface import (
        AuthenticationContextFactoryInterface,
    )
    from xtr_security_two_factor.condition.two_factor_condition_registry import (
        TwoFactorConditionRegistry,
    )
    from xtr_security_two_factor.provider.two_factor_provider_initiator import (
        TwoFactorProviderInitiator,
    )

__all__ = ["PRIORITY", "AuthenticationTokenListener"]

#: The priority the listener runs at on the token-created event: the default.
#: Nothing else of the step needs to run ahead of it, and a listener of the
#: application's that replaces the token on purpose decides by its own
#: priority whether it sees the first factor's token or the pending one.
PRIORITY: Final = 0


@final
class AuthenticationTokenListener(EventSubscriberInterface):
    """Holds a first factor's token back when its user has a second factor to prove.

    A login creates its token and announces it before anything uses it; this
    listener, on the dispatcher of the one firewall it serves, decides there
    whether the token goes to the storage as it is or waits behind a second
    step. It builds the first factor's context — the request, the token, the
    passport, the firewall — asks the conditions whether a second step may
    start at all, then the providers whether the user has a factor to prove,
    and puts the pending token the initiator created in the first factor's
    place. A first factor answering a re-authentication marks the pending
    token with what was asked for
    (:attr:`TwoFactorTokenAttributes.RE_AUTHENTICATION`), so the request
    outlives the login form ending it.

    Two tokens are left as they are, asking nothing of anyone:

    - one the second step itself creates — its passport carries the code —
      or one marked :attr:`TwoFactorTokenAttributes.COMPLETE`, which it
      handed back finished: asking again would never end;
    - a pending token, which the second step hands back while the user still
      owes another factor — it is the step already, never wrapped twice.

    Any other token announced without the request it was created for — an
    event built by hand, outside a firewall's login — is refused. Every
    condition and provider reads the request the first factor arrived with,
    so whether a second step is due cannot be weighed, and a login whose
    second step cannot be weighed fails rather than going on with its first
    factor alone. The authenticator manager announces every token with its
    request.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, so a firewall without the second step never meets it.
    """

    __slots__ = (
        "_authentication_context_factory",
        "_firewall_name",
        "_realm",
        "_two_factor_condition_registry",
        "_two_factor_provider_initiator",
    )

    def __init__(
        self,
        firewall_name: str,
        two_factor_condition_registry: TwoFactorConditionRegistry,
        two_factor_provider_initiator: TwoFactorProviderInitiator,
        authentication_context_factory: AuthenticationContextFactoryInterface,
        *,
        realm: str = "default",
    ) -> None:
        """Record the firewall, its realm, the conditions, the initiator and the context factory.

        Args:
            firewall_name: The firewall whose logins the listener hears; the
                pending token is created for it.
            two_factor_condition_registry: Decides whether a second step may
                start at all.
            two_factor_provider_initiator: Creates the pending token when the
                user has a factor to prove.
            authentication_context_factory: Builds the first factor's context
                the conditions and the providers read.
            realm: The realm the firewall keeps its users' second factors
                under, handed on in the context.
        """
        self._firewall_name = firewall_name
        self._realm = realm
        self._two_factor_condition_registry = two_factor_condition_registry
        self._two_factor_provider_initiator = two_factor_provider_initiator
        self._authentication_context_factory = authentication_context_factory

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a created token, at :data:`PRIORITY`."""
        return {AuthenticationTokenCreatedEvent: ("on_authentication_token_created", PRIORITY)}

    async def on_authentication_token_created(self, event: AuthenticationTokenCreatedEvent) -> None:
        """Put a pending token in place of the created one when a second step is due.

        Raises:
            InvalidArgumentError: When a token that may owe a second step is
                announced without the request it was created for.
        """
        token = event.get_authenticated_token()
        if (
            isinstance(token, TwoFactorTokenInterface)
            or token.has_attribute(TwoFactorTokenAttributes.COMPLETE)
            or event.get_passport().has_badge(TwoFactorCodeCredentials)
        ):
            return
        request = event.get_request()
        if request is None:
            raise InvalidArgumentError(
                "The token-created event carries no request: whether a second step is due is "
                "weighed on the request the first factor arrived with, so the login cannot go "
                "on without it. Announce the event with its request, as the authenticator "
                "manager does.",
            )
        context = self._authentication_context_factory.create(
            request,
            token,
            event.get_passport(),
            self._firewall_name,
            realm=self._realm,
        )
        if not await self._two_factor_condition_registry.should_perform_two_factor_authentication(
            context,
        ):
            return
        pending = await self._two_factor_provider_initiator.begin_two_factor_authentication(context)
        if pending is None:
            return
        asked = await AuthenticationUtils(request).get_re_authentication_attribute()
        if asked is not None:
            pending.set_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION, asked)
        event.set_authenticated_token(pending)
