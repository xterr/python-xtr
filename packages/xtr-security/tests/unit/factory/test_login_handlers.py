"""A login's handlers are registered, the application's own wrapped and tagged."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from xtr_http_kernel.bridge import ResponseFactory
from xtr_security_http import (
    CustomAuthenticationFailureHandler,
    CustomAuthenticationSuccessHandler,
    DefaultAuthenticationFailureHandler,
    DefaultAuthenticationSuccessHandler,
    HttpUtils,
)

from xtr_security.factory import register_failure_handler, register_success_handler
from xtr_security.factory.login_handlers import LOGIN_HANDLER_TAG

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Mapping

    from xtr_dependency_injection import ServiceConfigurator, ServiceKey

_OPTIONS = {"default_target_path": "/home"}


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
    """A stand-in configurator keeping the one factory registered and its definition."""

    def __init__(self) -> None:
        self.factory: Callable[..., object] | None = None
        self.definition: _RecordingDefinition | None = None

    def set(self, target: Callable[..., object], /, *, qualifier: Hashable) -> _RecordingDefinition:
        self.factory = target
        self.definition = _RecordingDefinition(cast("ServiceKey", (object, qualifier)))
        return self.definition

    def configurator(self) -> ServiceConfigurator:
        """Return the recorder as the configurator the helpers are handed."""
        return cast("ServiceConfigurator", cast("object", self))

    def built(self, **arguments: object) -> object:
        """Return what the registered factory builds from ``arguments``."""
        assert self.factory is not None
        return self.factory(**arguments)

    def tags(self) -> list[tuple[str, dict[str, object]]]:
        """Return the tags the registered definition carries."""
        assert self.definition is not None
        return self.definition.tags


@final
class _OwnHandler:
    """An application's handler, recording what its wrapper hands it."""

    def __init__(self) -> None:
        # Shared with the wrapper's shallow copy, which is the one configured.
        self.received: list[tuple[str, object]] = []

    def set_options(self, options: Mapping[str, object]) -> None:
        self.received.append(("options", dict(options)))

    def set_firewall_name(self, firewall_name: str) -> None:
        self.received.append(("firewall", firewall_name))


def test_a_success_handler_is_registered_under_the_firewall_and_kind() -> None:
    recorder = _Recorder()

    key = register_success_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=None
    )

    assert key == (object, "main#form_login_success_handler")


def test_a_failure_handler_is_registered_under_the_firewall_and_kind() -> None:
    recorder = _Recorder()

    key = register_failure_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=None
    )

    assert key == (object, "main#form_login_failure_handler")


def test_no_handler_named_registers_the_default_success_handler_untagged() -> None:
    recorder = _Recorder()

    _ = register_success_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=None
    )

    assert isinstance(
        recorder.built(http_utils=HttpUtils(ResponseFactory())), DefaultAuthenticationSuccessHandler
    )
    assert recorder.tags() == []


def test_no_handler_named_registers_the_default_failure_handler_untagged() -> None:
    recorder = _Recorder()

    _ = register_failure_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=None
    )

    assert isinstance(
        recorder.built(http_utils=HttpUtils(ResponseFactory())), DefaultAuthenticationFailureHandler
    )
    assert recorder.tags() == []


def test_an_own_success_handler_is_wrapped_and_handed_the_options_and_firewall() -> None:
    recorder = _Recorder()
    own = _OwnHandler()

    _ = register_success_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=_OwnHandler
    )

    assert isinstance(recorder.built(handler=own), CustomAuthenticationSuccessHandler)
    assert own.received == [("options", _OPTIONS), ("firewall", "main")]


def test_an_own_failure_handler_is_wrapped_and_handed_the_options() -> None:
    recorder = _Recorder()
    own = _OwnHandler()

    _ = register_failure_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=_OwnHandler
    )

    assert isinstance(recorder.built(handler=own), CustomAuthenticationFailureHandler)
    assert own.received == [("options", _OPTIONS)]


def test_the_wrapper_of_an_own_success_handler_is_tagged_with_the_handler() -> None:
    recorder = _Recorder()

    _ = register_success_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=_OwnHandler
    )

    assert recorder.tags() == [(LOGIN_HANDLER_TAG, {"service": _OwnHandler})]


def test_the_wrapper_of_an_own_failure_handler_is_tagged_with_the_handler() -> None:
    recorder = _Recorder()

    _ = register_failure_handler(
        recorder.configurator(), "main", "form_login", options=_OPTIONS, handler=_OwnHandler
    )

    assert recorder.tags() == [(LOGIN_HANDLER_TAG, {"service": _OwnHandler})]
