"""Locators handing out services a test built, as the container's would."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

if TYPE_CHECKING:
    from collections.abc import Hashable, Mapping

    from xtr_dependency_injection import ServiceLocator

__all__ = ["KeyedServiceLocator", "OneServiceLocator"]


@final
class OneServiceLocator[T]:
    """Hands out one unqualified service, as a locator over it does, counting each time it is asked.

    A service registered under no qualifier is the one a locator holds under
    the key ``None``; any other key is no service of it.
    """

    def __init__(self, service: T) -> None:
        """Hold ``service``, asked for nothing yet."""
        self._service = service
        self.asked = 0

    def __contains__(self, key: object) -> bool:
        """Tell whether ``key`` names the service held: only ``None`` does."""
        return key is None

    async def get(self, key: Hashable | None) -> T:
        """Return the service held under ``key``, counting the ask.

        Raises:
            LookupError: When ``key`` is not ``None``.
        """
        self.asked += 1
        if key is not None:
            message = f"No service is held under {key!r}."
            raise LookupError(message)
        return self._service

    def as_locator(self) -> ServiceLocator[T]:
        """Return this fake where code asks for a locator."""
        return cast("ServiceLocator[T]", cast("object", self))


@final
class KeyedServiceLocator[T]:
    """Hands out the services it holds by the key each is held under, as a locator does."""

    def __init__(self, services: Mapping[Hashable | None, T]) -> None:
        """Hold ``services``, each under its key."""
        self._services = dict(services)

    def __contains__(self, key: object) -> bool:
        """Tell whether a service is held under ``key``."""
        return key in self._services

    async def get(self, key: Hashable | None) -> T:
        """Return the service held under ``key``.

        Raises:
            LookupError: When none is.
        """
        if key not in self._services:
            message = f"No service is held under {key!r}."
            raise LookupError(message)
        return self._services[key]

    def as_locator(self) -> ServiceLocator[T]:
        """Return this fake where code asks for a locator."""
        return cast("ServiceLocator[T]", cast("object", self))
