"""The factory that builds a bearer access-token authenticator for a firewall."""

from __future__ import annotations

from typing import TYPE_CHECKING, assert_never, cast, final, override

# These annotate factory parameters and returns the container reads at runtime,
# so the marker, the qualifier helper and the return types stay importable here.
from xtr_dependency_injection import bundle_active, named_factory
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_security_http import (
    AccessTokenAuthenticator,
    ChainAccessTokenExtractor,
    FormEncodedBodyExtractor,
    HeaderAccessTokenExtractor,
    QueryAccessTokenExtractor,
    SenderConstraintInterface,
)
from xtr_security_http.access_token.access_token_extractor_interface import (  # noqa: TC002
    AccessTokenExtractorInterface,
)
from xtr_translation_contracts import TranslatorInterface

from xtr_security.bundle.authenticator_configs import AccessTokenConfig, ExtractorName
from xtr_security.exception import InvalidConfigurationError

from ._qualified import qualified
from .login_handlers import register_failure_handler, register_success_handler
from .stateless_authenticator_factory_interface import StatelessAuthenticatorFactoryInterface

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping, Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey
    from xtr_security_core.user.user_provider_interface import UserProviderInterface
    from xtr_security_http.access_token.access_token_handler_interface import (
        AccessTokenHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

    from xtr_security.access_token.token_handler_factory_interface import (
        TokenHandlerFactoryInterface,
    )

__all__ = ["AccessTokenFactory"]

_EXTRACTOR_PRIORITY = 100


@final
class AccessTokenFactory(StatelessAuthenticatorFactoryInterface):
    """Builds an :class:`~xtr_security_http.AccessTokenAuthenticator` from configuration.

    The token handler is built through the token-handler factory registry the
    bundle hands this factory (seam S-2): the configured handler's ``type``
    selects a token-handler factory, which registers the handler service. The
    named extractors become the extractor the authenticator reads tokens with,
    chained when more than one. The authenticator is registered as a factory so
    it can pull the handler, the extractor and the firewall's user provider from
    the container. The user provider is optional — a token handler may build
    the user itself — so the factory is a stateless one.
    """

    __slots__ = ("_token_handler_factories",)

    def __init__(
        self,
        token_handler_factories: Mapping[str, TokenHandlerFactoryInterface] | None = None,
    ) -> None:
        """Record the token-handler factories, keyed by their configuration type."""
        self._token_handler_factories = dict(token_handler_factories or {})

    @property
    @override
    def key(self) -> str:
        """Name this kind of authenticator ``access_token``."""
        return "access_token"

    @property
    @override
    def priority(self) -> int:
        """Run at the default priority; other authenticators order around it."""
        return _EXTRACTOR_PRIORITY

    @property
    @override
    def config_type(self) -> type:
        """Build instances of :class:`AccessTokenConfig`."""
        return AccessTokenConfig

    def with_token_handler_factories(
        self,
        token_handler_factories: Mapping[str, TokenHandlerFactoryInterface],
    ) -> AccessTokenFactory:
        """Return a copy that resolves token handlers through ``token_handler_factories``."""
        return AccessTokenFactory(token_handler_factories)

    def entry_point_kind(self, config: object) -> str:
        """Answer that the bearer challenge is a fallback, never a first choice.

        The authenticator answers an unauthenticated request with a bare
        ``401`` — no error detail, per RFC 6750 — so when a firewall runs it
        beside an authenticator with a real challenge (a form login's
        redirect), the wiring resolves that one as the entry point.
        """
        del config
        return "fallback"

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        """Register the token handler, the extractor and the authenticator.

        The authenticator is built per request: the firewall's user provider
        it may hold may be one of the request's services.
        """
        settings = cast("AccessTokenConfig", config)
        handler_key = self._build_handler(services, builder, firewall_name, settings)
        extractor_key = self._build_extractor(services, firewall_name, settings)
        authenticator = _authenticator_factory(
            firewall_name,
            handler_key,
            extractor_key,
            user_provider,
            settings.realm,
            settings.resource_metadata_uri,
            settings.sender_constraint,
            translated=bundle_active(builder, "translation"),
            answers=_register_answers(services, firewall_name, settings),
        )
        key = services.set(authenticator, qualifier=firewall_name, lifetime="scoped").key
        return (key,)

    def _build_handler(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        settings: AccessTokenConfig,
    ) -> ServiceKey:
        """Build the token handler through the factory its configuration names."""
        handler_config = settings.token_handler
        handler_type = getattr(handler_config, "type", None)
        for factory in self._token_handler_factories.values():
            if isinstance(handler_config, factory.config_type):
                return factory.create(
                    services,
                    builder,
                    f"{firewall_name}_{factory.key}",
                    handler_config,
                )
        raise InvalidConfigurationError(
            f'No token-handler factory handles the configuration "{handler_type}" '
            f'on the firewall "{firewall_name}".',
        )

    def _build_extractor(
        self,
        services: ServiceConfigurator,
        firewall_name: str,
        settings: AccessTokenConfig,
    ) -> ServiceKey:
        """Build the extractor, chaining the named extractors when more than one."""
        factory = named_factory(
            _extractor_factory(settings.token_extractors),
            f"access_token_extractor_{firewall_name}",
        )
        return services.set(factory, qualifier=firewall_name).key


def _register_answers(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: AccessTokenConfig,
) -> dict[str, ServiceKey]:
    """Register the application's own handlers the configuration names, by parameter.

    Each is wrapped as on every login — the success handler handed the
    firewall's name; no target setting applies to a bearer token, so the
    options are empty.
    """
    answers: dict[str, ServiceKey] = {}
    if settings.success_handler is not None:
        answers["success_handler"] = register_success_handler(
            services, firewall_name, "access_token", options={}, handler=settings.success_handler
        )
    if settings.failure_handler is not None:
        answers["failure_handler"] = register_failure_handler(
            services, firewall_name, "access_token", options={}, handler=settings.failure_handler
        )
    return answers


def _extractor_factory(
    names: tuple[ExtractorName, ...],
) -> Callable[[], AccessTokenExtractorInterface]:
    """Return a factory building the extractor the named extractors describe."""

    def access_token_extractor() -> AccessTokenExtractorInterface:
        extractors = [_one_extractor(name) for name in names]
        if len(extractors) == 1:
            return extractors[0]
        return ChainAccessTokenExtractor(extractors)

    return access_token_extractor


def _one_extractor(name: ExtractorName) -> AccessTokenExtractorInterface:
    """Build one extractor from its name."""
    match name:
        case "header":
            return HeaderAccessTokenExtractor()
        case "query":
            return QueryAccessTokenExtractor()
        case "body":
            return FormEncodedBodyExtractor()
        case _:  # pragma: no cover -- exhaustive over ExtractorName
            assert_never(name)


def _authenticator_factory(  # noqa: PLR0913, PLR0917 -- one authenticator from its firewall's parts
    firewall_name: str,
    handler_key: ServiceKey,
    extractor_key: ServiceKey,
    user_provider: ServiceKey | None,
    realm: str | None,
    resource_metadata_uri: str | None,
    sender_constraint: str | None,
    *,
    translated: bool,
    answers: Mapping[str, ServiceKey],
) -> Callable[..., Awaitable[AccessTokenAuthenticator]]:
    """Return a factory building the access-token authenticator from injected services.

    The handler, the extractor and — when the firewall names one — its user
    provider are each injected by their key with ``Target``, and the sender
    constraint — the qualifier of a registered
    :class:`~xtr_security_http.SenderConstraintInterface` service — the same
    way, so the factory is never handed the whole container.
    """

    async def access_token_authenticator(  # noqa: PLR0913 -- one parameter per service the container hands over
        handler: object,
        extractor: object,
        responses: ResponseFactoryInterface,
        provider: object | None = None,
        constraint: object | None = None,
        *,
        translator: object | None = None,
        success_handler: object | None = None,
        failure_handler: object | None = None,
    ) -> AccessTokenAuthenticator:
        return AccessTokenAuthenticator(
            cast("AccessTokenHandlerInterface", handler),
            cast("AccessTokenExtractorInterface", extractor),
            responses,
            user_provider=cast("UserProviderInterface | None", provider),
            realm=realm,
            resource_metadata_uri=resource_metadata_uri,
            sender_constraint=cast("SenderConstraintInterface | None", constraint),
            translator=cast("TranslatorInterface | None", translator),
            success_handler=cast("AuthenticationSuccessHandlerInterface | None", success_handler),
            failure_handler=cast("AuthenticationFailureHandlerInterface | None", failure_handler),
        )

    annotations: dict[str, object] = {
        "handler": qualified(handler_key),
        "extractor": qualified(extractor_key),
        "responses": ResponseFactoryInterface,
        "return": AccessTokenAuthenticator,
    }
    if user_provider is not None:
        annotations["provider"] = qualified(user_provider)
    if sender_constraint is not None:
        annotations["constraint"] = qualified((SenderConstraintInterface, sender_constraint))
    if translated:
        annotations["translator"] = TranslatorInterface
    # Named only when configured, and never as an optional: the container
    # leaves a parameter annotated ``T | None`` to its default.
    for parameter, key in answers.items():
        annotations[parameter] = qualified(key)
    access_token_authenticator.__annotations__ = annotations
    return named_factory(access_token_authenticator, f"authenticator_{firewall_name}")
