from __future__ import annotations

from xtr_gotenberg import exception
from xtr_gotenberg.exception import GotenbergError

_EXPORTED: tuple[type[GotenbergError], ...] = (
    exception.ClientError,
    exception.GotenbergError,
    exception.GotenbergRuntimeError,
    exception.InvalidBuilderConfigurationError,
    exception.InvalidNormalizerError,
    exception.JsonEncodingError,
    exception.LogicError,
    exception.MissingRequiredFieldError,
    exception.PartRenderingError,
    exception.ProcessorError,
    exception.VersionCompatibilityError,
    exception.WebhookConfigurationError,
)


def test_every_exported_name_resolves() -> None:
    assert [name for name in exception.__all__ if not hasattr(exception, name)] == []


def test_it_exports_every_error_this_library_raises() -> None:
    assert sorted(exception.__all__) == sorted(error.__name__ for error in _EXPORTED)


def test_every_error_it_exports_derives_from_the_base() -> None:
    assert [error for error in _EXPORTED if not issubclass(error, GotenbergError)] == []
