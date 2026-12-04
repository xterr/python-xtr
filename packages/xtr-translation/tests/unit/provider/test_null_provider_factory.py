"""The null provider's factory, run through the provider-factory suite shipped in ``testing``.

This run is what the coverage ``omit`` of ``xtr_translation/testing`` points to: the suite is
measured here, where a factory subclasses it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pytest

from xtr_translation.exception import UnsupportedSchemeError
from xtr_translation.provider import (
    Dsn,
    NullProvider,
    NullProviderFactory,
    ProviderFactoryInterface,
)
from xtr_translation.testing import AbstractProviderFactoryTestCase

if TYPE_CHECKING:
    from collections.abc import Iterable


class TestNullProviderFactory(AbstractProviderFactoryTestCase):
    """The provider-factory suite, run against the null provider's factory."""

    __test__: ClassVar[bool] = True

    @override
    def create_factory(self) -> ProviderFactoryInterface:
        return NullProviderFactory()

    @classmethod
    @override
    def supports_cases(cls) -> Iterable[tuple[bool, str]]:
        return [(True, "null://null"), (True, "null://default"), (False, "foo://localhost")]

    @classmethod
    @override
    def create_cases(cls) -> Iterable[tuple[str, str]]:
        return [("null", "null://null"), ("null", "null://default?any=option")]

    @classmethod
    @override
    def unsupported_scheme_cases(cls) -> Iterable[tuple[str, str | None]]:
        return [
            (
                "foo://localhost",
                (
                    'The "foo" scheme is not supported; supported schemes for translation '
                    'provider "null" are: "null".'
                ),
            ),
            ("bar://user:pass@localhost", None),
        ]


def test_create_refuses_another_scheme_without_showing_the_dsn() -> None:
    with pytest.raises(UnsupportedSchemeError) as caught:
        _ = NullProviderFactory().create(Dsn("foo://user:s3cr3t@localhost"))

    assert caught.value.scheme == "foo"
    assert caught.value.supported == ("null",)
    assert "s3cr3t" not in str(caught.value)


def test_create_builds_a_null_provider() -> None:
    assert isinstance(NullProviderFactory().create(Dsn("null://null")), NullProvider)
