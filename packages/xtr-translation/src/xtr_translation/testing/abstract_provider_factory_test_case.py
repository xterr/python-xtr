"""The suite every provider factory runs against itself.

Subclass :class:`AbstractProviderFactoryTestCase`, return the factory from ``create_factory``
and list the cases each test runs over; pytest runs one test per case. The case lists are
class methods named after the parameter of the test they feed, plus ``s``: ``supports_case``
is fed by ``supports_cases``. :class:`IncompleteDsnTestMixin` adds the incomplete-DSN test
the same way.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar, cast

import pytest

from xtr_translation.exception import UnsupportedSchemeError
from xtr_translation.provider import Dsn

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from xtr_translation.provider import ProviderFactoryInterface

__all__ = ["AbstractProviderFactoryTestCase"]

_CASE_SUFFIX = "_case"


class AbstractProviderFactoryTestCase:
    """What every provider factory does: answer ``supports``, build, and refuse other schemes.

    Example::

        class TestMyProviderFactory(AbstractProviderFactoryTestCase):
            __test__ = True

            def create_factory(self) -> ProviderFactoryInterface:
                return MyProviderFactory()

            @classmethod
            def supports_cases(cls) -> Iterable[tuple[bool, str]]:
                return [(True, "mine://key@default"), (False, "other://key@default")]

            @classmethod
            def create_cases(cls) -> Iterable[tuple[str, str]]:
                return [("mine://api.example.com", "mine://key@default")]

            @classmethod
            def unsupported_scheme_cases(cls) -> Iterable[tuple[str, str | None]]:
                return [("other://key@default", 'The "other" scheme is not supported')]
    """

    __test__: ClassVar[bool] = False  # a base class, not a test case of its own

    def create_factory(self) -> ProviderFactoryInterface:
        """Return the factory the suite runs against.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    @classmethod
    def supports_cases(cls) -> Iterable[tuple[bool, str]]:
        """Return ``(expected, dsn)`` pairs: whether the factory supports each DSN.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    @classmethod
    def create_cases(cls) -> Iterable[tuple[str, str]]:
        """Return ``(expected, dsn)`` pairs: ``str()`` of the provider built from each DSN.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    @classmethod
    def unsupported_scheme_cases(cls) -> Iterable[tuple[str, str | None]]:
        """Return ``(dsn, message)`` pairs the factory refuses; ``message`` is a part of the error.

        Raises:
            NotImplementedError: Always, until a subclass overrides it.
        """
        raise NotImplementedError

    def pytest_generate_tests(self, metafunc: pytest.Metafunc) -> None:
        """Run each test once per case of the list its ``*_case`` parameter names."""
        for name in metafunc.fixturenames:
            if name.endswith(_CASE_SUFFIX):
                cases = cast("Callable[[], Iterable[object]]", getattr(self, f"{name}s"))
                metafunc.parametrize(name, list(cases()))

    def test_supports(self, supports_case: tuple[bool, str]) -> None:
        """The factory tells, for each DSN, whether it serves its scheme."""
        expected, dsn = supports_case

        supported = self.create_factory().supports(Dsn(dsn))

        if supported is not expected:
            pytest.fail(f"supports() answered {supported} for {dsn!r}, expected {expected}")

    def test_create(self, create_case: tuple[str, str]) -> None:
        """The provider built from each DSN names itself as expected."""
        expected, dsn = create_case

        name = str(self.create_factory().create(Dsn(dsn)))

        if name != expected:
            pytest.fail(f"the provider built from {dsn!r} is named {name!r}, expected {expected!r}")

    def test_unsupported_scheme_error(
        self, unsupported_scheme_case: tuple[str, str | None]
    ) -> None:
        """A DSN of a scheme the factory does not serve is refused."""
        dsn, message = unsupported_scheme_case
        factory = self.create_factory()

        with pytest.raises(
            UnsupportedSchemeError, match=None if message is None else re.escape(message)
        ):
            _ = factory.create(Dsn(dsn))
