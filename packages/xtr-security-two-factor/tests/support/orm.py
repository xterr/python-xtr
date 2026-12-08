"""A SQLite file carrying the tables a driver builds, and the units of work over it.

The stored repositories are tested against a real database — a file in the
test's own directory — because what is being checked *is* the SQL: the row
count a conditional update reports, a replacement that has to forget before it
stores, the unique key holding one enrolment per user. None of that shows
against a double.

The repositories open a unit of work of their own for each read and write,
through a kernel's scope factory, and reach its session through the kernel's
connection registry: :meth:`Database.units` boots one holding nothing but the
orm bundle, on this very file, so every unit they open is a real one.

SQLite takes its write lock only once a transaction first writes, and two
connections that both read before either writes deadlock rather than queue.
Every transaction of the served engine therefore takes the lock as it begins,
so callers let loose together queue the way a database with row locks makes
them, and the one that comes second finds what the first one wrote.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final, final

from sqlalchemy import MetaData, event, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from xtr_dependency_injection import Kernel, ScopeFactoryInterface
from xtr_orm import ConnectionRegistry
from xtr_orm.bundle import OrmBundle

from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.model.trusted_device import TrustedDevice
from xtr_security_two_factor.persistence.mapping.driver import Driver

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path

    from sqlalchemy import Connection, Table
    from sqlalchemy.engine.interfaces import DBAPIConnection
    from sqlalchemy.pool import ConnectionPoolEntry
    from xtr_dependency_injection.kernel.booted_kernel import BootedKernel

    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice

__all__ = ["CONNECTION", "Database", "begin_immediately", "orm_driver", "stored"]

CONNECTION: Final = "default"
"""The connection every stored repository in these tests reads and writes through."""


def orm_driver(
    table_prefix: str = "two_factor_",
    *,
    totp_credential_class: type[AbstractTotpCredential] | None = TotpCredential,
    backup_code_class: type[AbstractBackupCode] | None = BackupCode,
    trusted_device_class: type[AbstractTrustedDevice] | None = TrustedDevice,
    email_credential_class: type[AbstractEmailCredential] | None = EmailCredential,
    email_auth_code_class: type[AbstractEmailAuthCode] | None = EmailAuthCode,
) -> Driver:
    """Return a driver with every shipped model mapped, unless told otherwise."""
    return Driver(
        table_prefix,
        totp_credential_class=totp_credential_class,
        backup_code_class=backup_code_class,
        trusted_device_class=trusted_device_class,
        email_credential_class=email_credential_class,
        email_auth_code_class=email_auth_code_class,
    )


@final
class Database:
    """A SQLite file with one driver's tables on it, and a kernel's units of work over it."""

    __slots__ = ("_booted", "_driver", "_engine", "_metadata")

    def __init__(self, engine: AsyncEngine, driver: Driver, metadata: MetaData) -> None:
        self._engine = engine
        self._driver = driver
        self._metadata = metadata
        self._booted: BootedKernel | None = None

    @property
    def driver(self) -> Driver:
        """The driver whose tables this database carries."""
        return self._driver

    @property
    def metadata(self) -> MetaData:
        """The definitions the tables were created from."""
        return self._metadata

    def table(self, name: str) -> Table:
        """Return the table loaded under ``name``."""
        return self._metadata.tables[name]

    async def units(self) -> tuple[ScopeFactoryInterface, ConnectionRegistry]:
        """Return the scope factory and the connection registry of a kernel serving this file.

        The kernel is booted the first time this is asked for, and its engine
        made to take the write lock as each transaction begins.
        """
        if self._booted is None:
            kernel = Kernel(
                "tests.fixtures.orm_units_app",
                env="test",
                bundles={OrmBundle: {"all": True}},
                environ={"DATABASE_URL": self._engine.url.render_as_string(hide_password=False)},
            )
            self._booted = await kernel.boot()
            begin_immediately(await self._booted.container.get(AsyncEngine))
        container = self._booted.container

        return (
            await container.get(ScopeFactoryInterface),
            await container.get(ConnectionRegistry),
        )

    async def count(self, name: str) -> int:
        """Return how many rows the table ``name`` holds, read in a session of its own."""
        async with AsyncSession(self._engine) as session:
            counted = await session.execute(select(func.count()).select_from(self.table(name)))

            return counted.scalar_one()

    async def close(self) -> None:
        """Shut the kernel down, so nothing is left behind."""
        if self._booted is not None:
            await self._booted.shutdown()
            self._booted = None


def begin_immediately(engine: AsyncEngine) -> None:
    """Have every transaction of ``engine`` take SQLite's write lock as it begins."""

    @event.listens_for(engine.sync_engine, "connect")
    def _issue_no_begin(connection: DBAPIConnection, _record: ConnectionPoolEntry) -> None:
        # The driver would otherwise begin a deferred transaction itself.
        connection.isolation_level = None

    @event.listens_for(engine.sync_engine, "begin")
    def _begin_immediately(connection: Connection) -> None:
        _ = connection.exec_driver_sql("BEGIN IMMEDIATE")


@asynccontextmanager
async def stored(
    tmp_path: Path,
    driver: Driver | None = None,
    metadata: MetaData | None = None,
) -> AsyncGenerator[Database]:
    """Create ``driver``'s tables in a SQLite file under ``tmp_path``, then clean up.

    ``metadata`` is where the tables are created from: the driver loads the
    shipped ones into it, and an application's own classes are already there.
    The driver's registry is disposed on the way out: the mapping it installs
    is on the model classes, which the whole process shares, so a test leaving
    it behind would decide what the next test is mapped against.
    """
    built = driver if driver is not None else orm_driver()
    definitions = metadata if metadata is not None else MetaData()
    _ = built.load_metadata(definitions)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'two_factor.sqlite'}")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(definitions.create_all)
        database = Database(engine, built, definitions)
        try:
            yield database
        finally:
            await database.close()
    finally:
        await engine.dispose()
        built._dispose()
