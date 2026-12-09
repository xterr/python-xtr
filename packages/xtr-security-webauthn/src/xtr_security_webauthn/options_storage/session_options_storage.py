"""Options a ceremony issued, kept in the request's session until its response comes back."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_clock import SystemClock
from xtr_security_http.parked_session import parked_session_of

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_http_foundation import Session
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["MAX_PENDING", "SessionOptionsStorage"]

MAX_PENDING: Final = 5
"""How many items one session keeps waiting: a few tabs' worth, never an unbounded list."""

_KEY: Final = "_webauthn_options"
"""The session attribute the items wait under, as a list of plain JSON documents."""


@final
class SessionOptionsStorage(OptionsStorageInterface):
    """Keeps the items in the session a stateful firewall parks on the request.

    The default storage: nothing to run beside the application. At most five
    items wait per session, the oldest dropped first, so a page fetching
    options on every load cannot grow a session without end.

    Taking is not atomic, and cannot be: a session is loaded and written whole
    per request, so two requests of one session can both take one item, and a
    concurrent write — or a session restored from an earlier copy — can bring
    a taken item back. A ceremony stays single use by its binding instead: an
    assertion is accepted once, by the record's use count and its refusal of
    the challenge it accepted last, and an attestation once, by the unique
    credential id. What remains is an older assertion of the same passkey
    replayed while a restored session still holds its item — bounded by the
    item's lifetime. :class:`CacheOptionsStorage` leaves no such window.
    """

    __slots__ = ("_clock",)

    def __init__(self, clock: ClockInterface | None = None) -> None:
        """Keep items in the request's session, ending them by ``clock``.

        Args:
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def store(self, request: ServerRequestInterface, item: OptionsItem) -> None:
        """Keep ``item`` in ``request``'s session, dropping the oldest beyond five.

        Raises:
            InvalidConfigurationError: When ``request`` is in no session.
        """
        session = parked_session_of(request)
        if session is None:
            raise InvalidConfigurationError(
                'The setting "options_storage" keeps pending options in the session, and this '
                "request is in none — a stateless firewall keeps none; choose the cache "
                "storage for it."
            )
        pending = [*await _pending(session), item.to_json()]
        await session.set(_KEY, pending[-MAX_PENDING:])

    @override
    async def take(self, request: ServerRequestInterface, challenge: bytes) -> OptionsItem | None:
        """Hand back the item of ``challenge`` from ``request``'s session, and forget it."""
        session = parked_session_of(request)
        if session is None:
            return None
        pending = await _pending(session)
        items = [OptionsItem.from_json(document) for document in pending]
        # Every item is compared, the matching one or not, so how long the
        # search takes says nothing about which challenge is waiting.
        matches = [hmac.compare_digest(item.options.challenge, challenge) for item in items]
        if not any(matches):
            return None
        taken = matches.index(True)
        await session.set(_KEY, [*pending[:taken], *pending[taken + 1 :]])
        item = items[taken]
        return None if item.is_expired(self._clock.now()) else item


async def _pending(session: Session) -> list[object]:
    """Return the documents of the items waiting in ``session``, oldest first."""
    pending = await session.get(_KEY)
    if not isinstance(pending, list):
        return []
    return list(cast("list[object]", pending))
