"""The fake third-party factories, configs and listener the seam bundle prepends.

An authenticator factory (key ``fake_oauth2``) that builds a bearer authenticator
around a fake handler, a token-handler factory (key ``fake_handler``), and a
second-step factory (key ``fake_two_step``) whose whole work is the firewall
listener it contributes to each firewall listing its configuration — all
implementing the family's factory interfaces without the family knowing them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_http_kernel import RequestEvent
from xtr_http_kernel.bridge import Response
from xtr_http_message_contracts import ServerRequestInterface
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_security_core import InMemoryUser
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_http import (
    AccessTokenAuthenticator,
    FirewallListenerInterface,
    HeaderAccessTokenExtractor,
    UserBadge,
)
from xtr_security_http.access_token.access_token_handler_interface import (
    AccessTokenHandlerInterface,
)
from xtr_security_http.exception import InvalidAccessTokenError
from xtr_security_http.firewall import AbstractListener

# The container keys the handler and authenticator factories by their return type.
from xtr_service_contracts import ContainerInterface

from xtr_security.bundle import (
    AuthenticatorFactoryInterface,
    FirewallListenerFactoryInterface,
    TokenHandlerFactoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey

__all__ = [
    "ASKS_FOR_THE_STEP",
    "RAN_BEFORE",
    "STEP_MARKER",
    "STEP_RAN",
    "FakeHandlerConfig",
    "FakeOAuth2Config",
    "FakeOAuth2Factory",
    "FakeTokenHandler",
    "FakeTokenHandlerFactory",
    "FakeTwoStepConfig",
    "FakeTwoStepFactory",
    "FakeTwoStepListener",
]

ASKS_FOR_THE_STEP: Final = "x-seam-two-step"
"""The header a request carries to have the fake second step answer it."""

STEP_MARKER: Final = "x-seam-marker"
"""The header the fake second step answers with, carrying its configuration's marker."""

RAN_BEFORE: Final = "x-seam-ran-before"
"""The header naming the step that ran before the fake second step answered."""

STEP_RAN: Final = "seam_app.step_ran"
"""Where an earlier step of the chain leaves its name on the request's state."""


@dataclass(frozen=True, slots=True)
class FakeHandlerConfig:
    """The configuration the fake token-handler factory builds from."""

    type: str = "fake_handler"


@dataclass(frozen=True, slots=True)
class FakeOAuth2Config:
    """The configuration the fake authenticator factory builds from."""

    token_handler: object = None
    realm: str | None = None


@dataclass(frozen=True, slots=True)
class FakeTwoStepConfig:
    """The configuration the fake second-step factory builds from."""

    marker: str = "two-step"


@final
class FakeTokenHandler(AccessTokenHandlerInterface):
    """A fake handler: ``granted`` proves a scoped user, anything else fails."""

    __slots__ = ()

    @override
    async def get_user_badge_from(self, access_token: str) -> UserBadge:
        """Return a badge for the fake's one good token.

        Raises:
            InvalidAccessTokenError: For any token but ``granted``.
        """
        if access_token != "granted":
            raise InvalidAccessTokenError("The fake token is not known.")

        def load(identifier: str) -> UserInterface:
            return InMemoryUser(identifier, roles=["ROLE_USER"])

        return UserBadge("carol", user_loader=load, attributes={"scope": ["fake:read"]})


@final
class FakeTokenHandlerFactory(TokenHandlerFactoryInterface):
    """Builds the fake token handler; registered through the token-handler seam."""

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        return "fake_handler"

    @property
    @override
    def config_type(self) -> type:
        return FakeHandlerConfig

    @override
    def create(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        service_id: str,
        config: object,
    ) -> ServiceKey:
        del builder, config

        def fake_token_handler() -> FakeTokenHandler:
            return FakeTokenHandler()

        fake_token_handler.__name__ = f"fake_token_handler_{service_id}"
        fake_token_handler.__qualname__ = fake_token_handler.__name__
        return services.set(fake_token_handler, qualifier=service_id).key


@final
class FakeOAuth2Factory(AuthenticatorFactoryInterface):
    """Builds a bearer authenticator around the fake handler; the ``fake_oauth2`` seam."""

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        return "fake_oauth2"

    @property
    @override
    def priority(self) -> int:
        return 50

    @property
    @override
    def config_type(self) -> type:
        return FakeOAuth2Config

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        del user_provider
        settings = cast("FakeOAuth2Config", config)
        realm = settings.realm

        async def fake_authenticator(container: ContainerInterface) -> AccessTokenAuthenticator:
            handler = await container.get(FakeTokenHandler, f"{firewall_name}_fake_handler")
            responses = await container.get(ResponseFactoryInterface)
            return AccessTokenAuthenticator(
                handler,
                HeaderAccessTokenExtractor(),
                responses,
                realm=realm,
            )

        fake_authenticator.__name__ = f"fake_authenticator_{firewall_name}"
        fake_authenticator.__qualname__ = fake_authenticator.__name__
        _ = FakeTokenHandlerFactory().create(
            services,
            builder,
            f"{firewall_name}_fake_handler",
            FakeHandlerConfig(),
        )
        return (services.set(fake_authenticator, qualifier=firewall_name, lifetime="scoped").key,)


@final
class FakeTwoStepListener(AbstractListener):
    """The fake second step: answers a request asking for it, with its marker.

    It runs at ``-220``: behind the application's own step at ``-200``, whose
    name it answers with, and ahead of the access step at ``-255`` — so a
    request it answers is never decided by the firewall's access rules.
    """

    __slots__ = ("_marker",)

    def __init__(self, marker: str) -> None:
        self._marker = marker

    @override
    async def supports(self, request: ServerRequestInterface) -> bool:
        return request.has_header(ASKS_FOR_THE_STEP)

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        ran = request_event.state.get(STEP_RAN)
        request_event.set_response(
            Response()
            .with_header(STEP_MARKER, self._marker)
            .with_header(RAN_BEFORE, ran if isinstance(ran, str) else "nothing")
        )

    @staticmethod
    @override
    def get_priority() -> int:
        return -220


@final
class FakeTwoStepFactory(AuthenticatorFactoryInterface, FirewallListenerFactoryInterface):
    """A second step registering no authenticator, only the listener it contributes.

    Each firewall listing a :class:`FakeTwoStepConfig` gets a listener of its
    own, built with that configuration's marker; a firewall listing none gets
    no listener at all.
    """

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        return "fake_two_step"

    @property
    @override
    def priority(self) -> int:
        return -100

    @property
    @override
    def config_type(self) -> type:
        return FakeTwoStepConfig

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        del services, builder, firewall_name, config, user_provider
        return ()

    @override
    def create_listeners(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
    ) -> Sequence[str]:
        del builder
        qualifier = f"{firewall_name}#fake_two_step_listener"
        _ = services.set(FakeTwoStepListener, qualifier=qualifier, lifetime="scoped").set_argument(
            "marker", cast("FakeTwoStepConfig", config).marker
        )
        services.alias(
            FirewallListenerInterface,
            FakeTwoStepListener,
            alias_qualifier=qualifier,
            target_qualifier=qualifier,
        )
        return (qualifier,)
