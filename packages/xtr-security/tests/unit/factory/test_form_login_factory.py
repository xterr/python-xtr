"""The form-login factory builds a firewall's form login from configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_message import ServerRequest
from xtr_http_message_contracts import ServerRequestInterface
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.user.user_provider_interface import UserProviderInterface
from xtr_security_http import (
    CustomAuthenticationFailureHandler,
    CustomAuthenticationSuccessHandler,
    DefaultAuthenticationFailureHandler,
    DefaultAuthenticationSuccessHandler,
    FormLoginAuthenticator,
    HttpUtils,
)
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import get_target_path, save_target_path

from xtr_security.bundle import FormLoginConfig
from xtr_security.exception import InvalidConfigurationError
from xtr_security.factory import AuthenticatorFactoryInterface, FormLoginFactory

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Mapping

    from xtr_dependency_injection import ServiceKey
    from xtr_security_core.authentication.token.token_interface import TokenInterface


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
    """A stand-in configurator recording every ``set`` the factory makes."""

    def __init__(self) -> None:
        self.factories: list[Callable[..., object]] = []
        self.qualifiers: list[Hashable | None] = []
        self.lifetimes: dict[Hashable | None, object | None] = {}

    def set(
        self,
        target: Callable[..., object],
        /,
        *,
        qualifier: Hashable | None = None,
        lifetime: object | None = None,
    ) -> _RecordingDefinition:
        self.factories.append(target)
        self.qualifiers.append(qualifier)
        self.lifetimes[qualifier] = lifetime
        return _RecordingDefinition(cast("ServiceKey", (object, qualifier)))

    def registered(self, qualifier: Hashable) -> Callable[..., object]:
        """Return the factory set under ``qualifier``."""
        return self.factories[self.qualifiers.index(qualifier)]


def test_it_carries_its_interface_key_and_config() -> None:
    factory = FormLoginFactory()

    assert AuthenticatorFactoryInterface in type(factory).__mro__
    assert factory.key == "form_login"
    assert factory.config_type is FormLoginConfig
    assert isinstance(factory.priority, int)
    assert factory.entry_point_kind(FormLoginConfig(login_path="/login")) == "real"


def test_a_form_login_without_a_user_provider_fails_the_build() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = FormLoginFactory().create_authenticator(
            _Recorder(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            "api",
            FormLoginConfig(login_path="/login"),
            None,
        )


def test_it_builds_the_default_handler_pair_and_the_authenticator() -> None:
    recorder = _Recorder()

    keys = FormLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "main",
        FormLoginConfig(login_path="/login", check_path="/login_check"),
        (UserProviderInterface, "users"),
    )

    assert [qualifier for qualifier in recorder.qualifiers if qualifier is not None] == [
        "main#form_login_success_handler",
        "main#form_login_failure_handler",
        "main",
    ]
    assert keys[-1] == (object, "main")

    http_utils = HttpUtils(ResponseFactory())
    success_handler = recorder.registered("main#form_login_success_handler")(http_utils=http_utils)
    assert isinstance(success_handler, DefaultAuthenticationSuccessHandler)
    assert success_handler.get_firewall_name() == "main"
    assert success_handler.get_options()["login_path"] == "/login"

    failure_handler = recorder.registered("main#form_login_failure_handler")(http_utils=http_utils)
    assert isinstance(failure_handler, DefaultAuthenticationFailureHandler)

    authenticator = recorder.registered("main")(
        http_utils=http_utils,
        provider=cast("UserProviderInterface", object()),
        success_handler=success_handler,
        failure_handler=failure_handler,
    )
    assert isinstance(authenticator, FormLoginAuthenticator)
    assert authenticator.get_login_url(cast("ServerRequestInterface", object())) == "/login"


def test_the_configured_handlers_are_wrapped_in_the_custom_pair() -> None:
    recorder = _Recorder()

    class _UserSuccessHandler:
        pass

    class _UserFailureHandler:
        pass

    _ = FormLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "main",
        FormLoginConfig(
            login_path="/login",
            success_handler=_UserSuccessHandler,
            failure_handler=_UserFailureHandler,
        ),
        (UserProviderInterface, "users"),
    )

    success_factory = recorder.registered("main#form_login_success_handler")
    assert success_factory.__annotations__["handler"] is _UserSuccessHandler
    success_handler = success_factory(handler=object())
    assert isinstance(success_handler, CustomAuthenticationSuccessHandler)

    failure_factory = recorder.registered("main#form_login_failure_handler")
    assert failure_factory.__annotations__["handler"] is _UserFailureHandler
    failure_handler = failure_factory(handler=object())
    assert isinstance(failure_handler, CustomAuthenticationFailureHandler)


def test_the_authenticator_is_built_per_request() -> None:
    recorder = _Recorder()

    _ = FormLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "main",
        FormLoginConfig(login_path="/login"),
        (UserProviderInterface, "users"),
    )

    assert recorder.lifetimes == {
        "main#form_login_success_handler": None,
        "main#form_login_failure_handler": None,
        "main": "scoped",
    }


_SPA = "https://app.example.com"


def _registered_handlers(
    config: FormLoginConfig, application: object = None
) -> tuple[object, object]:
    """Return the success and failure handlers the factory registers for ``config``.

    ``application`` is the application's success handler, when ``config`` names one.
    """
    recorder = _Recorder()
    _ = FormLoginFactory().create_authenticator(
        recorder,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        "main",
        config,
        (UserProviderInterface, "users"),
    )
    http_utils = HttpUtils(ResponseFactory())
    if config.success_handler is not None:
        success = recorder.registered("main#form_login_success_handler")
        return success(handler=application), None
    return (
        recorder.registered("main#form_login_success_handler")(http_utils=http_utils),
        recorder.registered("main#form_login_failure_handler")(http_utils=http_utils),
    )


def _submission(session: Session) -> ServerRequestInterface:
    """Return a submission to the check path, its session parked as a stateful firewall parks it."""
    bag: dict[str, object] = {}
    security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = session
    return ServerRequest("POST", "https://auth.example.com/login_check").with_attribute(
        SecurityRequestAttributes.STATE_BAG, bag
    )


async def _answered(config: FormLoginConfig, session: Session) -> str:
    """Return where the registered success handler sends a login in ``session``."""
    handler, _ = _registered_handlers(config)
    assert isinstance(handler, DefaultAuthenticationSuccessHandler)
    response = await handler.on_authentication_success(_submission(session), NullToken())
    assert response is not None
    return response.get_header_line("Location")


def test_every_target_option_reaches_the_default_handler_pair() -> None:
    success, failure = _registered_handlers(
        FormLoginConfig(
            login_path="/login",
            default_target_path=_SPA,
            always_use_default_target_path=True,
            target_path_parameter="_next",
            use_referer=True,
            failure_path="/login/failed",
            failure_path_parameter="_back",
        )
    )

    assert isinstance(success, DefaultAuthenticationSuccessHandler)
    assert success.get_options() == {
        "always_use_default_target_path": True,
        "default_target_path": _SPA,
        "login_path": "/login",
        "target_path_parameter": "_next",
        "use_referer": True,
    }
    assert isinstance(failure, DefaultAuthenticationFailureHandler)
    assert failure.get_options() == {
        "failure_path": "/login/failed",
        "failure_forward": False,
        "login_path": "/login",
        "failure_path_parameter": "_back",
        "use_referer": True,
        "always_use_default_target_path": True,
    }


@pytest.mark.anyio
async def test_a_login_nothing_sent_there_lands_on_the_configured_default() -> None:
    config = FormLoginConfig(login_path="/login", default_target_path=_SPA)

    assert await _answered(config, Session(MemorySessionStorage())) == _SPA


@pytest.mark.anyio
async def test_a_saved_target_outranks_the_configured_default_and_is_followed_once() -> None:
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "/authorize?client_id=spa")
    config = FormLoginConfig(login_path="/login", default_target_path=_SPA)

    assert await _answered(config, session) == "/authorize?client_id=spa"
    assert await get_target_path(session, "main") is None


@pytest.mark.anyio
async def test_always_using_the_default_outranks_a_saved_target() -> None:
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "/authorize?client_id=spa")
    config = FormLoginConfig(
        login_path="/login", default_target_path=_SPA, always_use_default_target_path=True
    )

    assert await _answered(config, session) == _SPA


@final
class _OptionsRecordingHandler:
    """An application's success handler recording the options it is configured with."""

    def __init__(self) -> None:
        # Shared with the wrapper's shallow copy, which is the one configured.
        self.received: list[dict[str, object]] = []

    def set_options(self, options: Mapping[str, object]) -> None:
        self.received.append(dict(options))

    async def on_authentication_success(
        self, request: ServerRequestInterface, token: TokenInterface
    ) -> None:
        del request, token


def test_a_custom_success_handler_is_configured_with_the_target_options() -> None:
    application = _OptionsRecordingHandler()

    handler, _ = _registered_handlers(
        FormLoginConfig(
            login_path="/login",
            default_target_path=_SPA,
            success_handler=_OptionsRecordingHandler,
        ),
        application,
    )

    assert isinstance(handler, CustomAuthenticationSuccessHandler)
    assert application.received == [
        {
            "always_use_default_target_path": False,
            "default_target_path": _SPA,
            "login_path": "/login",
            "target_path_parameter": "_target_path",
            "use_referer": False,
        }
    ]
