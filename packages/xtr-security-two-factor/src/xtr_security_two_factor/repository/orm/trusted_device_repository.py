"""Trusted browsers in a database, each validator changed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from sqlalchemy import delete, select, update
from xtr_clock import SystemClock

from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy import CursorResult
    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ScopeFactoryInterface
    from xtr_orm import ConnectionRegistry

    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["TrustedDeviceRepository"]

_ROTATED: Final = 1
"""How many rows a rotation changes when it is the one that changed the validator."""


@final
class TrustedDeviceRepository(TrustedDeviceRepositoryInterface):
    """Reads and writes the trusted browsers, rotates a validator atomically, sweeps the ended.

    :meth:`rotate` is one statement that changes the validator's hash only
    where it is still the one expected, keeping it as the previous one, and
    answers with whether it changed anything: two requests presenting the same
    cookie can both read it, but only one update finds it unchanged.

    A browser is read by the identifier its cookie carries, not by the primary
    key of its table: an application's own class may have a key of its own,
    with the identifier a unique column beside it.

    One of these serves the whole application, and holds no session: every
    read and every write runs in a unit of work of its own, opened through the
    scope factory, its session reached through the connection registry.
    """

    __slots__ = (
        "_clock",
        "_connection",
        "_connection_registry",
        "_device_class",
        "_scope_factory",
    )

    def __init__(
        self,
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
        connection: str,
        device_class: type[AbstractTrustedDevice],
        clock: ClockInterface | None = None,
    ) -> None:
        """Read and write the trusted browsers of the connection named ``connection``.

        Args:
            scope_factory: What opens the unit of work each read and write
                runs in.
            connection_registry: What reaches the session of that unit.
            connection: Which connection's session the unit reads and writes.
            device_class: The class a trusted browser row is read into.
            clock: What the end of a trust is read against; the system clock
                when left out.
        """
        self._scope_factory = scope_factory
        self._connection_registry = connection_registry
        self._connection = connection
        self._device_class = device_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def find(self, identifier: str) -> TrustedDeviceInterface | None:
        """Return the browser stored as ``identifier``, or ``None``."""
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            read = await session.execute(
                select(self._device_class).where(devices.c["identifier"] == identifier),
            )
            return read.scalars().one_or_none()

    @override
    async def save(self, device: TrustedDeviceInterface) -> None:
        """Store ``device``, new or already known, and commit."""
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.merge(device)
            await session.commit()

    @override
    async def remove(self, device: TrustedDeviceInterface) -> None:
        """Forget ``device``, and commit; forgetting one that is not stored is no error."""
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(devices).where(devices.c["identifier"] == device.get_identifier()),
            )
            await session.commit()

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every browser ``user_identifier`` trusted in ``realm``, and commit."""
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            _ = await session.execute(
                delete(devices).where(
                    devices.c["realm"] == realm,
                    devices.c["user_identifier"] == user_identifier,
                ),
            )
            await session.commit()

    @override
    async def rotate(
        self,
        device: TrustedDeviceInterface,
        expected_token_hash: str,
        token_hash: str,
        last_used_at: datetime,
    ) -> bool:
        """Change the validator's hash if it is still the one expected, in one step.

        The hash replaced is the one expected — the statement changes nothing
        otherwise — so it is written as the previous one as it stands, never
        read off the row the statement is changing.

        Returns:
            Whether this call is what changed it: ``True`` when the statement
            found the hash expected, ``False`` when another change came first
            or the browser is not stored.
        """
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            rotated = await session.execute(
                update(devices)
                .where(
                    devices.c["identifier"] == device.get_identifier(),
                    devices.c["token_hash"] == expected_token_hash,
                )
                .values(
                    {
                        devices.c["token_hash"]: token_hash,
                        devices.c["previous_token_hash"]: expected_token_hash,
                        devices.c["last_used_at"]: last_used_at,
                    },
                ),
            )
            await session.commit()
        won = cast("CursorResult[object]", rotated).rowcount == _ROTATED
        if won:
            _ = device.rotate(token_hash, last_used_at)

        return won

    @override
    async def clear_expired(self) -> int:
        """Forget every browser whose trust has ended, commit, and return how many went."""
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            swept = await session.execute(
                delete(devices).where(devices.c["expires_at"] < self._clock.now()),
            )
            await session.commit()

        return cast("CursorResult[object]", swept).rowcount

    @override
    async def list(self, realm: str, user_identifier: str) -> Sequence[TrustedDeviceInterface]:
        """Return every browser ``user_identifier`` trusted in ``realm``, in the order trusted."""
        devices = mapped_table(self._device_class)
        async with self._scope_factory.unit_of_work(join=False):
            session = await self._connection_registry.session(self._connection)
            read = await session.execute(
                select(self._device_class)
                .where(
                    devices.c["realm"] == realm,
                    devices.c["user_identifier"] == user_identifier,
                )
                .order_by(devices.c["created_at"], devices.c["identifier"]),
            )
            return tuple(read.scalars().all())
