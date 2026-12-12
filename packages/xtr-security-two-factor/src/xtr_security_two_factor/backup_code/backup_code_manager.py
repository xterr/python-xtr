"""Issuing backup codes kept as hashes, and spending one at most once."""

from __future__ import annotations

import asyncio
import base64
import re
import secrets
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor.email._codes import normalised_code
from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.model.backup_code import BackupCode

from .backup_code_manager_interface import BackupCodeManagerInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_password_hasher import PasswordHasherInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface
    from xtr_security_two_factor.repository.backup_code_repository_interface import (
        BackupCodeRepositoryInterface,
    )

__all__ = ["BackupCodeManager"]

CODE_BYTES: Final = 10
"""How many random bytes a code is: 80 bits, sixteen base32 characters."""

_KIND: Final = "backup_codes"
"""The factor this issues, as a change of it is announced."""

_GROUP: Final = 4
"""How many characters a code is shown in groups of, so it is read and typed in pieces."""

_SHAPE: Final = re.compile(r"[A-Z2-7]{16}")
"""What a code is once separators and spaces are taken out and it is upper-cased: base32."""


@final
class BackupCodeManager(BackupCodeManagerInterface):
    """Issues backup codes, keeps only their hashes, and spends each once.

    A code is 80 random bits written as sixteen base32 characters, shown in
    four groups — ``ABCD-EFGH-IJKL-MNOP`` — and read back however the user
    types it: the dashes and spaces taken out, upper-cased. Each is hashed with
    the password hasher handed in — argon2id, in the bundle — so a copy of the
    store hands nobody a code; issuing a set replaces every code the user had,
    and is announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent` once stored —
    whoever asked for it, a route, a console command or the application.
    Spending a code at a sign-in changes nothing that protects the account,
    and announces nothing here.

    Checking a code weighs it against the hash of every code the user has left,
    stopping at the first that matches. Hashing is slow on purpose, so it runs
    in a worker thread and never holds up the event loop; text that is not a
    code at all — a six-digit code from an app — is turned away before any hash
    is computed. Spending is the repository's one-step ``spend``: of two
    sign-ins submitting one code at once, exactly one spends it.
    """

    __slots__ = (
        "_backup_code_repository",
        "_clock",
        "_code_class",
        "_count",
        "_event_dispatcher",
        "_password_hasher",
    )

    def __init__(  # noqa: PLR0913 -- the store, the hasher and the announcer, then the set's size, class and clock
        self,
        backup_code_repository: BackupCodeRepositoryInterface,
        password_hasher: PasswordHasherInterface,
        event_dispatcher: EventDispatcherInterface,
        *,
        count: int = 10,
        code_class: type[AbstractBackupCode] = BackupCode,
        clock: ClockInterface | None = None,
    ) -> None:
        """Issue ``count`` codes a set, of ``code_class``, hashed with ``password_hasher``.

        Args:
            backup_code_repository: Where the codes are kept and spent.
            password_hasher: Hashes a code, and checks one against a hash.
            event_dispatcher: Where a set issued is announced.
            count: How many codes a set has.
            code_class: The class a stored code is created as.
            clock: The reader of the instant a code is issued and spent at.
                Defaults to the system clock.

        Raises:
            InvalidArgumentError: When ``count`` is not positive.
        """
        if count < 1:
            raise InvalidArgumentError(f"A set of backup codes has one code at least; not {count}.")
        self._backup_code_repository = backup_code_repository
        self._password_hasher = password_hasher
        self._event_dispatcher = event_dispatcher
        self._count = count
        self._code_class = code_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and how many codes a set has."""
        return f"{type(self).__name__}(count={self._count})"

    @override
    async def generate(self, user: UserInterface, *, realm: str = "default") -> tuple[str, ...]:
        """Issue a new set of codes to ``user`` in ``realm``, and return them, shown once."""
        codes: list[str] = []
        while len(codes) < self._count:
            code = base64.b32encode(secrets.token_bytes(CODE_BYTES)).decode("ascii")
            if code not in codes:
                codes.append(code)
        hasher = self._password_hasher
        hashes = await asyncio.to_thread(lambda: [hasher.hash(code) for code in codes])
        user_identifier = user.get_user_identifier()
        now = self._clock.now()
        await self._backup_code_repository.replace_all(
            realm,
            user_identifier,
            [
                self._code_class(
                    secrets.token_hex(16),
                    realm,
                    user_identifier,
                    code_hash=code_hash,
                    created_at=now,
                )
                for code_hash in hashes
            ],
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(user, realm, _KIND, "enrolled"),
        )

        return tuple(_shown(code) for code in codes)

    @override
    async def is_backup_code(
        self,
        user: UserInterface,
        code: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Tell whether ``code`` is one of ``user``'s codes not spent yet, spending nothing."""
        return await self._matching(realm, user.get_user_identifier(), code) is not None

    @override
    async def invalidate_backup_code(
        self,
        user: UserInterface,
        code: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Spend ``code`` when it is one of ``user``'s, and say whether this call spent it."""
        matching = await self._matching(realm, user.get_user_identifier(), code)
        if matching is None:
            return False

        return await self._backup_code_repository.spend(matching, self._clock.now())

    @override
    async def remaining(self, user: UserInterface, *, realm: str = "default") -> int:
        """Return how many of ``user``'s codes are not spent yet."""
        unused = await self._backup_code_repository.find_unused(realm, user.get_user_identifier())

        return len(unused)

    async def _matching(
        self,
        realm: str,
        user_identifier: str,
        code: str,
    ) -> BackupCodeInterface | None:
        """Return the user's unspent code ``code`` is, or ``None`` when it is none of them."""
        normalised = _normalised(code)
        if _SHAPE.fullmatch(normalised) is None:
            return None
        unused = await self._backup_code_repository.find_unused(realm, user_identifier)
        if not unused:
            return None
        hasher = self._password_hasher

        return await asyncio.to_thread(_first_matching, hasher, unused, normalised)


def _normalised(code: str) -> str:
    """Return ``code`` as it is hashed: separators and spaces taken out, upper-cased."""
    return normalised_code(code).upper()


def _shown(code: str) -> str:
    """Return ``code`` in the groups it is shown in."""
    return "-".join(code[start : start + _GROUP] for start in range(0, len(code), _GROUP))


def _first_matching(
    password_hasher: PasswordHasherInterface,
    codes: Sequence[BackupCodeInterface],
    normalised: str,
) -> BackupCodeInterface | None:
    """Return the first of ``codes`` whose hash ``normalised`` matches, or ``None``."""
    return next(
        (code for code in codes if password_hasher.verify(code.get_code_hash(), normalised)),
        None,
    )
