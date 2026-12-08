"""Hearing the moments of a firewall's second step that ask for a provider to be prepared."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.event.two_factor_authentication_form_event import (
    TwoFactorAuthenticationFormEvent,
)
from xtr_security_two_factor.event.two_factor_authentication_required_event import (
    TwoFactorAuthenticationRequiredEvent,
)

from ._preparation_asks import ask_for_preparation

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["TwoFactorProviderPreparationListener"]


@final
class TwoFactorProviderPreparationListener(EventSubscriberInterface):
    """Asks for the provider of a pending sign-in to be prepared when its firewall wants it.

    A provider that sends something before it can check a code — an email, a
    challenge — is prepared once per pending sign-in, at the moment its
    firewall chose:

    - when the code form is shown, always: the form asks for a code, so the
      code must have been sent;
    - when the first factor succeeded, with ``prepare_on_login``, so the code
      is on its way while the browser follows its redirect;
    - when a pending sign-in is sent to the code form, with
      ``prepare_on_access_denied`` — a client speaking JSON is never shown a
      form, and a user proving every factor they enrolled is sent on to the
      next one this way.

    The listener only asks. The code form's ask is answered as the form is
    announced, before the page rendering it runs, so its first display tells
    what became of the code
    (:func:`~xtr_security_two_factor.provider.prepare_two_factor_provider.prepare_two_factor_provider_for_the_form`);
    every other ask once the response is decided, after anything else the
    request does to the token
    (:func:`~xtr_security_two_factor.provider.prepare_two_factor_provider.prepare_two_factor_provider`).
    Either way before the session keeps the token, the provider recorded
    prepared on it, so asking twice sends nothing twice.

    A plain class: the wiring registers one per firewall on the main
    dispatcher, where the step's own moments are announced and which hands
    its login listeners to every firewall; each hears its own firewall's
    moments alone — a pending sign-in a firewall sharing its security context
    began among them, once it reaches this firewall's form.
    """

    __slots__ = ("_firewall_name", "_prepare_on_access_denied", "_prepare_on_login", "_realm")

    def __init__(
        self,
        firewall_name: str,
        *,
        realm: str = "default",
        prepare_on_login: bool = False,
        prepare_on_access_denied: bool = False,
    ) -> None:
        """Record the firewall, and the moments besides its form that prepare a provider.

        Args:
            firewall_name: The firewall whose pending sign-ins the listener
                hears.
            realm: The realm the firewall keeps its users' second factors
                under, handed to the provider it prepares.
            prepare_on_login: Whether the first factor's success prepares
                the provider asked for first.
            prepare_on_access_denied: Whether sending a pending sign-in to the
                code form prepares the provider asked for now.
        """
        self._firewall_name = firewall_name
        self._realm = realm
        self._prepare_on_login = prepare_on_login
        self._prepare_on_access_denied = prepare_on_access_denied

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a login's success, the code form shown, and a sign-in sent to it."""
        return {
            LoginSuccessEvent: "on_login",
            TwoFactorAuthenticationFormEvent: "on_two_factor_form",
            TwoFactorAuthenticationRequiredEvent: "on_access_denied",
        }

    def on_login(self, event: LoginSuccessEvent) -> None:
        """Ask for the first provider of a login that left a sign-in pending, when told to."""
        if self._prepare_on_login:
            self._ask(
                event.get_firewall_name(),
                event.get_request(),
                event.get_authenticated_token(),
            )

    def on_two_factor_form(self, event: TwoFactorAuthenticationFormEvent) -> None:
        """Ask for the provider whose code the form shown asks for."""
        self._ask(event.get_firewall_name(), event.get_request(), event.get_token())

    def on_access_denied(self, event: TwoFactorAuthenticationRequiredEvent) -> None:
        """Ask for the provider a sign-in sent to the code form owes, when told to."""
        if self._prepare_on_access_denied:
            self._ask(event.get_firewall_name(), event.get_request(), event.get_token())

    def _ask(
        self,
        firewall_name: str,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> None:
        """Ask for the provider of ``token``, a pending sign-in at a moment of this firewall."""
        if firewall_name == self._firewall_name and isinstance(token, TwoFactorTokenInterface):
            ask_for_preparation(request, token, self._realm)
