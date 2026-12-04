from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, final, override

import pytest

from xtr_translation.exception import IncompleteDsnError, UnsupportedSchemeError
from xtr_translation.provider import (
    AbstractProviderFactory,
    Dsn,
    NullProvider,
    ProviderFactoryInterface,
    ProviderInterface,
)
from xtr_translation.testing import AbstractProviderFactoryTestCase, IncompleteDsnTestMixin

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence


@final
class CredentialsProviderFactory(AbstractProviderFactory):
    """Builds a null provider, once the DSN carries both a user and a password."""

    @override
    def create(self, dsn: Dsn) -> ProviderInterface:
        if not self.supports(dsn):
            raise UnsupportedSchemeError(dsn.scheme, "foo", self._get_supported_schemes())
        _ = self._get_user(dsn)
        _ = self._get_password(dsn)
        return NullProvider()

    @override
    def _get_supported_schemes(self) -> Sequence[str]:
        return ("foo",)


class TestCredentialsProviderFactory(AbstractProviderFactoryTestCase, IncompleteDsnTestMixin):
    """Both shipped suites, run against a factory that needs credentials."""

    __test__: ClassVar[bool] = True

    @override
    def create_factory(self) -> ProviderFactoryInterface:
        return CredentialsProviderFactory()

    @classmethod
    @override
    def supports_cases(cls) -> Iterable[tuple[bool, str]]:
        return [(True, "foo://user:pass@default"), (False, "bar://user:pass@default")]

    @classmethod
    @override
    def create_cases(cls) -> Iterable[tuple[str, str]]:
        return [("null", "foo://user:pass@default")]

    @classmethod
    @override
    def unsupported_scheme_cases(cls) -> Iterable[tuple[str, str | None]]:
        return [("bar://user:pass@default", 'The "bar" scheme is not supported')]

    @classmethod
    @override
    def incomplete_dsn_cases(cls) -> Iterable[tuple[str, str | None]]:
        return [
            ("foo://default", 'Invalid "foo://default" provider DSN: User is not set.'),
            ("foo://user@default", "Password is not set."),
            ("foo://:pass@default", None),
        ]


def test_supports_answers_from_the_supported_schemes() -> None:
    factory = CredentialsProviderFactory()

    assert factory.supports(Dsn("foo://default"))
    assert not factory.supports(Dsn("bar://default"))
    assert isinstance(factory, ProviderFactoryInterface)


def test_a_missing_password_does_not_leak_credentials() -> None:
    factory = CredentialsProviderFactory()

    with pytest.raises(IncompleteDsnError) as caught:
        _ = factory.create(Dsn("foo://s3cr3t@default?token=s3cr3t"))

    assert str(caught.value) == 'Invalid "foo://default" provider DSN: Password is not set.'
    assert "s3cr3t" not in str(caught.value)
    assert "s3cr3t" not in repr(caught.value)


def test_a_missing_user_does_not_leak_the_password() -> None:
    factory = CredentialsProviderFactory()

    with pytest.raises(IncompleteDsnError) as caught:
        _ = factory.create(Dsn("foo://:s3cr3t@default"))

    assert str(caught.value) == 'Invalid "foo://default" provider DSN: User is not set.'
    assert caught.value.original_dsn == "foo://default"
