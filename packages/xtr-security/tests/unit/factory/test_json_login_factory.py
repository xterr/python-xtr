"""The JSON-login factory builds a firewall's JSON login from configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast, final

import pytest
from xtr_dependency_injection import Target
from xtr_http_kernel.bridge import ResponseFactory
from xtr_security_core.user.user_provider_interface import UserProviderInterface
from xtr_security_http import (
    CustomAuthenticationFailureHandler,
    CustomAuthenticationSuccessHandler,
    HttpUtils,
    JsonLoginAuthenticator,
)

from xtr_security.bundle import JsonLoginConfig
from xtr_security.exception import InvalidConfigurationError
from xtr_security.factory import AuthenticatorFactoryInterface, JsonLoginFactory
from xtr_security.factory.login_handlers import LOGIN_HANDLER_TAG

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Mapping

    from xtr_dependency_injection import ServiceKey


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
    """A stand-in configurator recording every ``set`` the factory makes, the last apart."""

    def __init__(self) -> None:
        self.by_qualifier: dict[Hashable | None, Callable[..., object]] = {}
        self.definitions: dict[Hashable | None, _RecordingDefinition] = {}
        self.factory: Callable[..., object] | None = None
        self.qualifier: Hashable | None = None
        self.lifetime: object | None = None

    def set(
        self,
        target: Callable[..., object],
        /,
        *,
        qualifier: Hashable | None = None,
        lifetime: object | None = None,
    ) -> _RecordingDefinition:
        self.by_qualifier[qualifier] = target
        self.factory = target
        self.qualifier = qualifier
        self.lifetime = lifetime
        definition = _RecordingDefinition(cast("ServiceKey", (object, qualifier)))
        self.definitions[qualifier] = definition
        return definition


@final
class _NoBundles:
    """A builder stand-in for a build in which no peer bundle is active."""

    def has_parameter(self, name: str) -> bool:
        del name
        return False


def test_it_carries_its_interface_key_and_config() -> None:
    factory = JsonLoginFactory()

    assert AuthenticatorFactoryInterface in type(factory).__mro__
    assert factory.key == "json_login"
    assert factory.config_type is JsonLoginConfig
    assert isinstance(factory.priority, int)
    # The landed authenticator is no entry point: it implements no entry
    # point interface and starts nothing, so it never challenges.
    assert factory.entry_point_kind(JsonLoginConfig()) == "none"


def test_a_json_login_without_a_user_provider_fails_the_build() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = JsonLoginFactory().create_authenticator(
            _Recorder(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            _NoBundles(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            "api",
            JsonLoginConfig(),
            None,
        )


def test_it_builds_a_json_login_authenticator_without_configured_handlers() -> None:
    recorder = _Recorder()

    keys = JsonLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        _NoBundles(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "api",
        JsonLoginConfig(check_path="/api/login"),
        (UserProviderInterface, "users"),
    )

    assert keys[0] == (object, "api")
    assert recorder.qualifier == "api"
    assert recorder.lifetime == "scoped"
    assert recorder.factory is not None
    assert "success_handler" not in recorder.factory.__annotations__
    assert "failure_handler" not in recorder.factory.__annotations__
    authenticator = recorder.factory(
        http_utils=HttpUtils(ResponseFactory()),
        provider=cast("UserProviderInterface", object()),
        responses=ResponseFactory(),
    )
    assert isinstance(authenticator, JsonLoginAuthenticator)


def test_the_configured_handlers_reach_the_authenticator_wrapped() -> None:
    recorder = _Recorder()

    class _UserSuccessHandler:
        def __init__(self) -> None:
            # Shared with the wrapper's shallow copy, which is the one configured.
            self.received: list[tuple[str, object]] = []

        def set_options(self, options: Mapping[str, object]) -> None:
            self.received.append(("options", dict(options)))

        def set_firewall_name(self, firewall_name: str) -> None:
            self.received.append(("firewall", firewall_name))

    class _UserFailureHandler(_UserSuccessHandler):
        pass

    _ = JsonLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        _NoBundles(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "api",
        JsonLoginConfig(
            success_handler=_UserSuccessHandler,
            failure_handler=_UserFailureHandler,
        ),
        (UserProviderInterface, "users"),
    )

    success = recorder.by_qualifier["api#json_login_success_handler"]
    failure = recorder.by_qualifier["api#json_login_failure_handler"]
    assert recorder.factory is not None
    assert (
        recorder.factory.__annotations__["success_handler"]
        == Annotated[object, Target("api#json_login_success_handler")]
    )
    assert (
        recorder.factory.__annotations__["failure_handler"]
        == Annotated[object, Target("api#json_login_failure_handler")]
    )
    assert success.__annotations__["handler"] is _UserSuccessHandler
    assert failure.__annotations__["handler"] is _UserFailureHandler
    succeeding, failing = _UserSuccessHandler(), _UserFailureHandler()
    assert isinstance(success(handler=succeeding), CustomAuthenticationSuccessHandler)
    assert isinstance(failure(handler=failing), CustomAuthenticationFailureHandler)
    # A JSON login has no target ladder: both handlers are handed empty options,
    # and only the success handler learns the firewall's name.
    assert succeeding.received == [("options", {}), ("firewall", "api")]
    assert failing.received == [("options", {})]
    # Each wrapper is tagged with the handler it wraps, so its lifetime follows that handler's.
    assert recorder.definitions["api#json_login_success_handler"].tags == [
        (LOGIN_HANDLER_TAG, {"service": _UserSuccessHandler})
    ]
    assert recorder.definitions["api#json_login_failure_handler"].tags == [
        (LOGIN_HANDLER_TAG, {"service": _UserFailureHandler})
    ]


def test_the_registered_factory_names_the_authenticator_it_provides() -> None:
    recorder = _Recorder()

    _ = JsonLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        _NoBundles(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "api",
        JsonLoginConfig(),
        (UserProviderInterface, "users"),
    )

    assert recorder.factory is not None
    assert recorder.factory.__annotations__["return"] is JsonLoginAuthenticator
