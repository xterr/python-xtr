"""``two-factor:dev:code`` prints the code a user's authenticator app shows now, in development."""

from __future__ import annotations

import base64
import io
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, cast, final

import pytest
from xtr_clock import MockClock
from xtr_console import CommandTester, ConsoleStyle, ExitCode

from tests.support.console import console_kernel, running
from tests.support.encryption import KEY, sealed
from tests.support.models import a_totp_credential
from tests.support.totp import SECRET, code_at
from xtr_security_two_factor import TotpCredentialRepositoryInterface
from xtr_security_two_factor.command.two_factor_dev_code_command import TwoFactorDevCodeCommand
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import KernelInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "two-factor:dev:code"

#: Where the clock stands: 7 seconds into a 30-second time step.
_NOW: Final = datetime(2026, 12, 8, 9, 30, 7, tzinfo=UTC)

#: Another secret than the one confirmed, for the enrolment begun since.
_OTHER_SECRET: Final = b"abcdefghijabcdefghij"

#: A code as the command prints it.
_PRINTED_CODE: Final = re.compile(r"shows (\d{6})")


@final
@dataclass(frozen=True, slots=True)
class _Kernel:
    """The kernel, as far as the command reads it: the environment it runs in."""

    environment: str


def _kernel(environment: str = "dev") -> KernelInterface:
    return cast("KernelInterface", cast("object", _Kernel(environment)))


@final
class _UntouchableRepository:
    """A store failing the test as soon as it is read."""

    async def find(self, realm: str, user_identifier: str) -> None:
        pytest.fail(f"The store was read for {user_identifier!r} in {realm!r}.")

    async def find_pending(self, realm: str, user_identifier: str) -> None:
        pytest.fail(f"The store was read for {user_identifier!r} in {realm!r}.")

    def as_repository(self) -> TotpCredentialRepositoryInterface:
        return cast("TotpCredentialRepositoryInterface", cast("object", self))


def _style() -> tuple[ConsoleStyle, io.StringIO]:
    output = io.StringIO()
    return ConsoleStyle(output, io.StringIO(), width=200, decorated=False), output


def _command(
    repository: TotpCredentialRepositoryInterface,
    environment: str = "dev",
) -> TwoFactorDevCodeCommand:
    return TwoFactorDevCodeCommand(
        repository,
        AesGcmSecretEncrypter([KEY]),
        _kernel(environment),
        MockClock(_NOW),
    )


async def _enrolled() -> TotpCredentialRepository:
    """Return a store holding ada's confirmed app, and an enrolment she began since."""
    repository = TotpCredentialRepository()
    await repository.save(
        a_totp_credential("ada-app", secret=sealed(SECRET, "ada-app"), confirmed_at=_NOW),
    )
    await repository.save(a_totp_credential("ada-new", secret=sealed(_OTHER_SECRET, "ada-new")))
    return repository


async def test_the_code_the_confirmed_app_shows_now_is_printed() -> None:
    style, output = _style()

    code = await _command(await _enrolled())(style, "ada")

    assert code == ExitCode.SUCCESS
    assert _PRINTED_CODE.findall(output.getvalue()) == [code_at(_NOW)]


async def test_the_seconds_the_code_lasts_are_printed() -> None:
    style, output = _style()

    _ = await _command(await _enrolled())(style, "ada")

    assert "for 23 more seconds" in output.getvalue()


async def test_pending_prints_the_code_of_the_enrolment_begun() -> None:
    style, output = _style()

    code = await _command(await _enrolled())(style, "ada", pending=True)

    assert code == ExitCode.SUCCESS
    assert _PRINTED_CODE.findall(output.getvalue()) == [code_at(_NOW, _OTHER_SECRET)]


async def test_a_user_with_no_app_of_the_standing_asked_is_refused() -> None:
    repository = TotpCredentialRepository()
    await repository.save(a_totp_credential(secret=sealed(SECRET)))
    style, output = _style()

    code = await _command(repository)(style, "ada")

    assert code == ExitCode.FAILURE
    assert 'No confirmed authenticator app of "ada"' in output.getvalue()


async def test_a_user_with_no_enrolment_begun_is_refused_under_pending() -> None:
    repository = TotpCredentialRepository()
    await repository.save(a_totp_credential(secret=sealed(SECRET), confirmed_at=_NOW))
    style, output = _style()

    code = await _command(repository)(style, "ada", pending=True)

    assert code == ExitCode.FAILURE
    assert 'No begun authenticator app of "ada"' in output.getvalue()


@pytest.mark.parametrize("environment", ["test", "prod"])
async def test_outside_dev_it_refuses_before_reading_anything(environment: str) -> None:
    style, output = _style()

    code = await _command(_UntouchableRepository().as_repository(), environment)(style, "ada")

    assert code == ExitCode.FAILURE
    assert '"dev" environment' in output.getvalue()


async def test_the_secret_is_never_printed() -> None:
    style, output = _style()

    _ = await _command(await _enrolled())(style, "ada")

    printed = output.getvalue()
    assert SECRET.decode("ascii") not in printed
    assert base64.b32encode(SECRET).decode("ascii").rstrip("=") not in printed
    assert "otpauth://" not in printed


async def test_in_a_dev_application_it_prints_the_apps_code() -> None:
    async with running(console_kernel("dev")) as (application, container):
        credentials = await container.get(TotpCredentialRepositoryInterface)
        await credentials.save(a_totp_credential(secret=sealed(SECRET), confirmed_at=_NOW))
        tester = CommandTester(application, _COMMAND, width=200)

        code = await tester.execute(["ada"])

    assert code == ExitCode.SUCCESS
    assert len(_PRINTED_CODE.findall(tester.display)) == 1
