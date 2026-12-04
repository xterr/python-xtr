"""Moving every locale-aware service to one locale at once, and back."""

from __future__ import annotations

from contextlib import suppress
from contextvars import ContextVar
from typing import TYPE_CHECKING, cast, final, override

from xtr_service_contracts import ResetInterface, UnitParticipantInterface
from xtr_translation_contracts import LocaleAwareInterface

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence
    from contextvars import Token

__all__ = ["LocaleSwitcher"]


@final
class LocaleSwitcher(LocaleAwareInterface, ResetInterface, UnitParticipantInterface):
    """Sets the locale of every locale-aware service it was given, in one call.

    Whatever decides the locale — a request, a command option, a message being handled —
    tells the switcher, and the translator and every other locale-aware service follow. The
    locale is context-local: two tasks switch independently, and a unit of work starts back at
    the default. :meth:`run_with_locale` and :meth:`arun_with_locale` switch for the length of
    one callback, such as an email written in its recipient's locale, and switch back however
    it ends.

    Example:
        >>> translator = Translator("en")
        >>> switcher = LocaleSwitcher("en", [translator])
        >>> switcher.run_with_locale("fr", lambda locale: translator.get_locale())
        'fr'
        >>> translator.get_locale()
        'en'
    """

    __slots__ = ("_default_locale", "_locale", "_locale_aware_services", "detached_variable")

    def __init__(
        self, default_locale: str, locale_aware_services: Sequence[LocaleAwareInterface]
    ) -> None:
        """Create a switcher whose locale defaults to ``default_locale``.

        Args:
            default_locale: The locale in use when no one switched, and the one :meth:`reset`
                returns to.
            locale_aware_services: The services every switch is passed on to, in order.
        """
        # One variable per switcher: two switchers follow two locales independently.
        self._locale: ContextVar[str | None] = ContextVar(
            "xtr_translation_locale_switcher_locale", default=None
        )
        #: What a fresh context must not inherit: handed to ``register_detached_variable``
        #: by whoever wires this switcher into a container.
        self.detached_variable: tuple[ContextVar[str | None], None] = (self._locale, None)
        self._default_locale = default_locale
        self._locale_aware_services = tuple(locale_aware_services)

    @override
    def set_locale(self, locale: str) -> None:
        """Make ``locale`` the current context's locale, and every service's.

        Raises:
            InvalidArgumentError: A service refused ``locale`` as malformed.
        """
        _ = self._locale.set(locale)
        for service in self._locale_aware_services:
            service.set_locale(locale)

    @override
    def get_locale(self) -> str:
        """Return the current context's locale, or the default."""
        return self._locale.get() or self._default_locale

    def run_with_locale[T](self, locale: str, callback: Callable[[str], T]) -> T:
        """Call ``callback`` with every service switched to ``locale``, then switch back.

        Args:
            locale: The locale to switch to; it is also passed to ``callback``.
            callback: What runs in that locale.

        Returns:
            What ``callback`` returned.
        """
        original = self.get_locale()
        self.set_locale(locale)
        try:
            return callback(locale)
        finally:
            self.set_locale(original)

    async def arun_with_locale[T](self, locale: str, callback: Callable[[str], Awaitable[T]]) -> T:
        """Await ``callback`` with every service switched to ``locale``, then switch back.

        The locale comes back however the callback ends — returned, raised or cancelled.

        Args:
            locale: The locale to switch to; it is also passed to ``callback``.
            callback: What runs in that locale.

        Returns:
            What ``callback`` returned.
        """
        original = self.get_locale()
        self.set_locale(locale)
        try:
            return await callback(locale)
        finally:
            self.set_locale(original)

    @override
    async def reset(self) -> None:
        """Switch the current context, and every service, back to the default locale."""
        self.set_locale(self._default_locale)

    @override
    def unit_began(self) -> object | None:
        """Start the new unit of work at the default locale."""
        return self._locale.set(None)

    @override
    def unit_ended(self, token: object | None) -> None:
        """Put back the locale of whatever the unit ran inside."""
        began = cast("Token[str | None]", token)
        # Refused when the unit ends in another context than it began in: that context never
        # held this unit's locale, so there is nothing to restore.
        with suppress(ValueError):
            self._locale.reset(began)
