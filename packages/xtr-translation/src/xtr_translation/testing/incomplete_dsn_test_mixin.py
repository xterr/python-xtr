"""The incomplete-DSN test, for a provider factory whose DSN must carry credentials or options."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from xtr_translation.exception import IncompleteDsnError
from xtr_translation.provider import Dsn

if TYPE_CHECKING:
    from collections.abc import Iterable

    from xtr_translation.provider import ProviderFactoryInterface

__all__ = ["IncompleteDsnTestMixin"]


class IncompleteDsnTestMixin:
    """Adds a test that a DSN missing a needed part is refused.

    Mix it into an :class:`AbstractProviderFactoryTestCase` subclass, which supplies the
    factory and runs the test once per case::

        class TestMyProviderFactory(AbstractProviderFactoryTestCase, IncompleteDsnTestMixin):
            @classmethod
            def incomplete_dsn_cases(cls) -> Iterable[tuple[str, str | None]]:
                return [("mine://default", "User is not set.")]
    """

    def create_factory(self) -> ProviderFactoryInterface:
        """Return the factory the test runs against.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    @classmethod
    def incomplete_dsn_cases(cls) -> Iterable[tuple[str, str | None]]:
        """Return ``(dsn, message)`` pairs the factory refuses; ``message`` is a part of the error.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    def test_incomplete_dsn_error(self, incomplete_dsn_case: tuple[str, str | None]) -> None:
        """A DSN missing a part the provider needs is refused."""
        dsn, message = incomplete_dsn_case
        factory = self.create_factory()

        with pytest.raises(
            IncompleteDsnError, match=None if message is None else re.escape(message)
        ):
            _ = factory.create(Dsn(dsn))
