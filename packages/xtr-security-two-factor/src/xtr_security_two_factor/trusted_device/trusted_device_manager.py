"""Trusting a browser on a server-side record, and telling it apart by a rotating cookie."""

from __future__ import annotations

import hmac
from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock

from xtr_security_two_factor.event.trusted_device_added_event import TrustedDeviceAddedEvent
from xtr_security_two_factor.event.trusted_device_theft_event import TrustedDeviceTheftEvent
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.trusted_device import TrustedDevice

from ._device_label import device_label
from ._staged_cookie import stage_cookie
from ._trust_token import (
    cookie_value,
    draw_selector,
    draw_validator,
    keyed_hash,
    parse_cookie_value,
)
from .trusted_device_manager_interface import TrustedDeviceManagerInterface

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface
    from xtr_security_two_factor.repository.trusted_device_repository_interface import (
        TrustedDeviceRepositoryInterface,
    )

    from .factor_generation import FactorGeneration
    from .trusted_device_cookie import TrustedDeviceCookie

__all__ = ["GRACE", "TrustedDeviceManager"]

GRACE: Final = timedelta(seconds=60)
"""How long after a validator changed the one it replaced still honours the browser.

Two tabs signing in at once present the same cookie; the one losing the
change of its validator is the same browser, not a thief.
"""

_SECRET_BYTES: Final = 32
"""How many bytes each secret the validators are hashed with must have at least."""


@final
class TrustedDeviceManager(TrustedDeviceManagerInterface):
    """Trusts a browser on a record the server keeps, and changes its cookie each time it is used.

    Trusting a browser draws a cookie of two random halves — a selector the
    record is stored under and a validator — and stores the record: the user,
    the realm, the firewall, the generation of the user's second factors, a
    label read off the user agent, until when, and a keyed hash of the
    validator. The cookie claims nothing; everything decided is read off the
    record.

    A browser presenting its cookie is honoured only for the user, the realm
    and the firewall it was trusted for, while the trust lasts and the user's
    second factors are the generation it was trusted under — a trust ended or
    outlived is forgotten, and its cookie cleared. Honouring it changes the
    validator, in one step only one request wins, and stages the new cookie;
    the trust itself never lasts longer for it. The validator the change
    replaced still honours the browser within :data:`GRACE` — a second tab of
    the same browser — and nothing is changed for it. Any other validator
    presented for a stored browser is a copied cookie: every browser of the
    user is forgotten, the cookie cleared, and
    :class:`~xtr_security_two_factor.event.TrustedDeviceTheftEvent` announced.

    The validator is hashed with the first of the secrets handed in, and
    checked against each, so a secret is replaced without forgetting a
    browser.
    """

    __slots__ = (
        "_clock",
        "_cookie",
        "_device_class",
        "_event_dispatcher",
        "_factor_generation",
        "_lifetime",
        "_secrets",
        "_trusted_device_repository",
    )

    def __init__(  # noqa: PLR0913 -- the records, what binds them, the cookie's shape and the secret, each read on its own
        self,
        trusted_device_repository: TrustedDeviceRepositoryInterface,
        factor_generation: FactorGeneration,
        event_dispatcher: EventDispatcherInterface,
        *,
        secret: str | Sequence[str] | None,
        cookie: TrustedDeviceCookie,
        lifetime: int = 14 * 86400,
        device_class: type[AbstractTrustedDevice] = TrustedDevice,
        clock: ClockInterface | None = None,
    ) -> None:
        """Keep the records in ``trusted_device_repository``, the validators hashed with ``secret``.

        Args:
            trusted_device_repository: Where the trusted browsers are kept.
            factor_generation: Tells the generation of a user's second
                factors standing now.
            event_dispatcher: Where a trusted browser and a copied cookie are
                announced.
            secret: The secret the validators are hashed with, or several —
                the first hashes, every one verifies.
            cookie: The cookie's shape: its name and attributes. Its value and
                expiry are the manager's.
            lifetime: How many seconds a browser stays trusted.
            device_class: The class a trusted browser is stored as.
            clock: The reader of the current instant; the system clock when
                left out.

        Raises:
            InvalidConfigurationError: When no secret is handed in, an empty
                one, or one shorter than 32 bytes.
        """
        self._secrets = _secrets_of(secret)
        self._trusted_device_repository = trusted_device_repository
        self._factor_generation = factor_generation
        self._event_dispatcher = event_dispatcher
        self._cookie = cookie
        self._lifetime = timedelta(seconds=lifetime)
        self._device_class = device_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and the cookie, never a secret."""
        return f"{type(self).__name__}(cookie={self._cookie.name!r})"

    @override
    def can_set_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
    ) -> bool:
        """Tell whether ``user`` may trust the browser: every user may, where the feature is on."""
        del user, request, firewall_name
        return True

    @override
    async def add_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> None:
        """Trust the browser of ``request`` for ``user``, stage its cookie, and announce it.

        A trust the browser already held for the user is forgotten first: a
        browser is trusted once, under the cookie it holds last.
        """
        user_identifier = user.get_user_identifier()
        await self._forget_presented(request, realm, user_identifier)
        selector = draw_selector()
        validator = draw_validator()
        now = self._clock.now()
        expires_at = now + self._lifetime
        await self._trusted_device_repository.save(
            self._device_class(
                selector,
                realm,
                user_identifier,
                firewall=firewall_name,
                token_hash=keyed_hash(
                    self._secrets[0], selector, realm, user_identifier, validator
                ),
                factor_generation=await self._factor_generation.of(user, realm),
                created_at=now,
                expires_at=expires_at,
                label=device_label(request.get_header_line("User-Agent")),
            ),
        )
        self._stage(request, cookie_value(selector, validator), expires_at)
        _ = await self._event_dispatcher.dispatch(
            TrustedDeviceAddedEvent(request, user, firewall_name),
        )

    @override
    async def is_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Tell whether the browser of ``request`` is trusted for ``user``, changing its cookie."""
        presented = parse_cookie_value(request.get_cookie_params().get(self._cookie.name))
        if presented is None:
            return False
        selector, validator = presented
        device = await self._trusted_device_repository.find(selector)
        if device is None:
            self._stage(request, None)
            return False
        return await self._honours(device, validator, user, request, firewall_name, realm)

    @override
    async def forget(self, device: TrustedDeviceInterface) -> None:
        """Stop trusting ``device``."""
        await self._trusted_device_repository.remove(device)

    @override
    async def forget_all(self, user_identifier: str, *, realm: str = "default") -> None:
        """Stop trusting every browser ``user_identifier`` trusted in ``realm``."""
        await self._trusted_device_repository.remove_all(realm, user_identifier)

    async def _honours(  # noqa: PLR0913, PLR0917 -- the browser, what it presented, and the sign-in it is weighed for
        self,
        device: TrustedDeviceInterface,
        validator: str,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        realm: str,
    ) -> bool:
        """Tell whether the stored ``device`` is honoured for the sign-in, given ``validator``.

        Someone else's browser is left alone; an ended or outlived trust is
        forgotten; a validator neither current nor within the grace is a
        copied cookie.
        """
        user_identifier = user.get_user_identifier()
        if (device.get_realm(), device.get_user_identifier(), device.get_firewall()) != (
            realm,
            user_identifier,
            firewall_name,
        ):
            return False
        now = self._clock.now()
        if device.is_expired(now):
            await self._retire(device, request)
            return False
        selector = device.get_identifier()
        hashes = [
            keyed_hash(secret, selector, realm, user_identifier, validator)
            for secret in self._secrets
        ]
        current = _matches(device.get_token_hash(), hashes)
        if not current and not (
            _matches(device.get_previous_token_hash(), hashes) and _within_grace(device, now)
        ):
            await self._report_theft(user, request, firewall_name, realm)
            return False
        if device.get_factor_generation() != await self._factor_generation.of(user, realm):
            await self._retire(device, request)
            return False
        return not current or await self._rotate(device, user, request, firewall_name, now)

    async def _rotate(
        self,
        device: TrustedDeviceInterface,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        now: datetime,
    ) -> bool:
        """Change the browser's validator and stage its new cookie; tell whether it is honoured.

        Of two requests changing it at once, the one losing is honoured when
        the change it lost to is within the grace — a second tab — and is a
        copied cookie otherwise.
        """
        selector = device.get_identifier()
        realm = device.get_realm()
        user_identifier = device.get_user_identifier()
        validator = draw_validator()
        expected = device.get_token_hash()
        token_hash = keyed_hash(self._secrets[0], selector, realm, user_identifier, validator)
        if await self._trusted_device_repository.rotate(device, expected, token_hash, now):
            self._stage(request, cookie_value(selector, validator), device.get_expires_at())
            return True
        stored = await self._trusted_device_repository.find(selector)
        if (
            stored is not None
            and _matches(stored.get_previous_token_hash(), [expected])
            and _within_grace(stored, now)
        ):
            return True
        await self._report_theft(user, request, firewall_name, realm)
        return False

    async def _forget_presented(
        self,
        request: ServerRequestInterface,
        realm: str,
        user_identifier: str,
    ) -> None:
        """Forget the trust the browser of ``request`` holds for this user, if it holds one."""
        presented = parse_cookie_value(request.get_cookie_params().get(self._cookie.name))
        if presented is None:
            return
        device = await self._trusted_device_repository.find(presented[0])
        if device is not None and (device.get_realm(), device.get_user_identifier()) == (
            realm,
            user_identifier,
        ):
            await self._trusted_device_repository.remove(device)

    async def _retire(
        self,
        device: TrustedDeviceInterface,
        request: ServerRequestInterface,
    ) -> None:
        """Forget a trust that ended or was outlived, and clear the browser's cookie."""
        await self._trusted_device_repository.remove(device)
        self._stage(request, None)

    async def _report_theft(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        realm: str,
    ) -> None:
        """Forget every browser of the user, clear the cookie, and announce the copy."""
        await self._trusted_device_repository.remove_all(realm, user.get_user_identifier())
        self._stage(request, None)
        _ = await self._event_dispatcher.dispatch(
            TrustedDeviceTheftEvent(request, user, firewall_name),
        )

    def _stage(
        self,
        request: ServerRequestInterface,
        value: str | None,
        expires_at: datetime | None = None,
    ) -> None:
        """Stage the cookie set to ``value`` until ``expires_at`` — cleared with no value."""
        stage_cookie(request, replace(self._cookie, value=value, expires=expires_at))


def _matches(stored: str | None, hashes: Sequence[str]) -> bool:
    """Tell whether ``stored`` is one of ``hashes``, comparing each in constant time."""
    if stored is None:
        return False
    found = False
    for candidate in hashes:
        found = hmac.compare_digest(stored, candidate) or found
    return found


def _within_grace(device: TrustedDeviceInterface, now: datetime) -> bool:
    """Tell whether ``device``'s validator changed no longer than :data:`GRACE` before ``now``."""
    last_used_at = device.get_last_used_at()
    return last_used_at is not None and now - last_used_at <= GRACE


def _secrets_of(secret: str | Sequence[str] | None) -> tuple[str, ...]:
    """Return the secrets ``secret`` names, the one hashing first.

    Raises:
        InvalidConfigurationError: When it names none, an empty one, or one
            shorter than 32 bytes — a key of an HMAC's own length at least.
    """
    secrets = (secret,) if isinstance(secret, str) else tuple(secret or ())
    if not secrets or "" in secrets:
        raise InvalidConfigurationError(
            "The trusted browsers' validators are hashed with a secret the application must "
            'supply, and none is set: set "trusted_device.secret" in TwoFactorConfig — never '
            "generated, the same on every server.",
        )
    for position, held in enumerate(secrets):
        if len(held.encode()) < _SECRET_BYTES:
            raise InvalidConfigurationError(
                f'The secret at position {position} of "trusted_device.secret" holds '
                f"{len(held.encode())} bytes; use a random secret of at least {_SECRET_BYTES} "
                "bytes.",
            )
    return secrets
