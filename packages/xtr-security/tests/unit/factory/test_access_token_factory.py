"""The access-token factory builds a bearer authenticator, or fails on a bad handler."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast, final, override

import pytest
from xtr_dependency_injection import Bundle, Kernel, Target, as_bundle
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_security_http import AccessTokenAuthenticator

from xtr_security.bundle import (
    AccessTokenConfig,
    AccessTokenFactory,
    AuthenticatorFactoryInterface,
    ServiceTokenHandlerConfig,
    ServiceTokenHandlerFactory,
)
from xtr_security.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Hashable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.exception import AuthenticationError

pytestmark = pytest.mark.anyio


def test_it_carries_its_interface_key_and_config() -> None:
    factory = AccessTokenFactory()

    assert AuthenticatorFactoryInterface in type(factory).__mro__
    assert factory.key == "access_token"
    assert factory.config_type is AccessTokenConfig
    assert isinstance(factory.priority, int)


class _Handler:
    """A stand-in handler class the service token-handler config names."""


@as_bundle("access_token_probe")
class _ProbeBundle(Bundle):
    """Builds an access-token authenticator through the factory under test."""

    @override
    def load_extension(
        self,
        config: object,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config
        factory = AccessTokenFactory().with_token_handler_factories(
            {"id": ServiceTokenHandlerFactory()}
        )
        _ = services.instance(_Handler())
        _ = services.instance(ResponseFactory())
        services.alias(ResponseFactoryInterface, ResponseFactory)
        keys = factory.create_authenticator(
            services,
            builder,
            "api",
            AccessTokenConfig(token_handler=ServiceTokenHandlerConfig(_Handler)),
            None,
        )
        assert keys[0][0] is AccessTokenAuthenticator
        # Built per request: the firewall's provider it may hold may be the request's.
        assert builder.get_definition(*keys[0]).lifetime == "scoped"


async def test_it_builds_an_access_token_authenticator() -> None:
    kernel = Kernel(
        "tests.fixtures.probe_app",
        env="test",
        bundles={_ProbeBundle: {"all": True}},
    )
    _ = kernel.build()


def test_an_unknown_token_handler_config_fails() -> None:
    factory = AccessTokenFactory().with_token_handler_factories({})

    class _Unknown:
        type: str = "unknown"

    with pytest.raises(InvalidConfigurationError):
        _ = factory._build_handler(  # a direct call to reach the no-factory branch
            _NoServices(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            _NoBuilder(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            "api",
            AccessTokenConfig(token_handler=_Unknown()),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        )


def test_it_answers_a_fallback_entry_point_kind() -> None:
    """The bearer challenge never wins over a real one when both run."""
    factory = AccessTokenFactory()

    assert (
        factory.entry_point_kind(
            AccessTokenConfig(
                token_handler=ServiceTokenHandlerConfig(_Handler),
            )
        )
        == "fallback"
    )


def test_it_wires_the_sender_constraint_by_its_service_name() -> None:
    from xtr_security_http import SenderConstraintInterface

    from xtr_security.factory.access_token_factory import _authenticator_factory

    factory = _authenticator_factory(
        "api",
        (object, "handler"),
        (object, "extractor"),
        None,
        "api",
        "/.well-known/oauth-protected-resource",
        "api.constraint",
        translated=False,
        answers={},
    )

    assert (
        factory.__annotations__["constraint"]
        == Annotated[SenderConstraintInterface, Target("api.constraint")]
    )


def test_it_asks_for_the_translator_only_when_translation_is_active() -> None:
    from xtr_translation_contracts import TranslatorInterface

    from xtr_security.factory.access_token_factory import _authenticator_factory

    def factory(*, translated: bool) -> object:
        return _authenticator_factory(
            "api",
            (object, "h"),
            (object, "e"),
            None,
            None,
            None,
            None,
            translated=translated,
            answers={},
        )

    assert factory(translated=True).__annotations__["translator"] is TranslatorInterface
    assert "translator" not in factory(translated=False).__annotations__


@final
class _RecordingDefinition:
    """A stand-in definition handing back the key of the service it describes."""

    def __init__(self, key: ServiceKey) -> None:
        self.key = key
        self.tags: list[tuple[str, dict[str, object]]] = []

    def add_tag(self, name: str, /, **attributes: object) -> _RecordingDefinition:
        self.tags.append((name, attributes))
        return self


@final
class _Recorder:
    """A stand-in configurator recording every factory the wiring sets, by qualifier."""

    def __init__(self) -> None:
        self.by_qualifier: dict[Hashable | None, Callable[..., object]] = {}

    def set(
        self, target: Callable[..., object], /, *, qualifier: Hashable | None = None
    ) -> _RecordingDefinition:
        self.by_qualifier[qualifier] = target
        return _RecordingDefinition(cast("ServiceKey", (object, qualifier)))


@final
class _ApplicationAnswer:
    """An application's own pair of answers, recording the firewall it is told of."""

    def __init__(self) -> None:
        # Shared with the wrapper's shallow copy, which is the one configured.
        self.firewalls: list[str] = []

    def set_firewall_name(self, firewall_name: str) -> None:
        self.firewalls.append(firewall_name)

    async def on_authentication_success(
        self, request: ServerRequestInterface, token: TokenInterface
    ) -> ResponseInterface:
        del request, token
        return ResponseFactory().create_response(204)

    async def on_authentication_failure(
        self, request: ServerRequestInterface, error: AuthenticationError
    ) -> ResponseInterface:
        del request, error
        return ResponseFactory().create_response(418)


def _with_answers(recorder: _Recorder, settings: AccessTokenConfig) -> Callable[..., object]:
    """Return the authenticator factory the wiring builds over the configured answers."""
    from xtr_security.factory.access_token_factory import _authenticator_factory, _register_answers

    answers = _register_answers(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "api",
        settings,
    )
    return _authenticator_factory(
        "api",
        (object, "h"),
        (object, "e"),
        None,
        None,
        None,
        None,
        translated=False,
        answers=answers,
    )


def test_no_answer_is_asked_for_when_none_is_configured() -> None:
    recorder = _Recorder()

    factory = _with_answers(
        recorder, AccessTokenConfig(token_handler=ServiceTokenHandlerConfig(_Handler))
    )

    assert recorder.by_qualifier == {}
    assert "success_handler" not in factory.__annotations__
    assert "failure_handler" not in factory.__annotations__


async def test_the_application_s_answers_are_wrapped_and_answer_for_the_authenticator() -> None:
    from xtr_security_core.authentication.token.null_token import NullToken
    from xtr_security_core.exception import AuthenticationError

    from tests.support.messages import make_message

    application = _ApplicationAnswer()
    recorder = _Recorder()
    factory = _with_answers(
        recorder,
        AccessTokenConfig(
            token_handler=ServiceTokenHandlerConfig(_Handler),
            success_handler=_ApplicationAnswer,
            failure_handler=_ApplicationAnswer,
        ),
    )
    success = recorder.by_qualifier["api#access_token_success_handler"](handler=application)
    failure = recorder.by_qualifier["api#access_token_failure_handler"](handler=application)
    built = await cast("Callable[..., Awaitable[AccessTokenAuthenticator]]", factory)(
        handler=object(),
        extractor=object(),
        responses=ResponseFactory(),
        success_handler=success,
        failure_handler=failure,
    )

    succeeded = await built.on_authentication_success(make_message(), NullToken(), "api")
    failed = await built.on_authentication_failure(make_message(), AuthenticationError("no"))

    assert (
        factory.__annotations__["success_handler"]
        == Annotated[object, Target("api#access_token_success_handler")]
    )
    assert succeeded is not None
    assert (succeeded.get_status_code(), failed.get_status_code()) == (204, 418)
    assert application.firewalls == ["api"]


class _NoServices:
    """A services stand-in the no-factory branch never touches."""


class _NoBuilder:
    """A builder stand-in the no-factory branch never touches."""
