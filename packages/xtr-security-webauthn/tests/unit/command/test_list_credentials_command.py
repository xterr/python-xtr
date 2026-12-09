"""``webauthn:credentials:list`` shows the passkeys a user holds, never their keys."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_console import CommandTester, ExitCode

from tests.support.console import console_kernel, running
from tests.support.records import EARLIER, a_credential_record, a_user_entity
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "webauthn:credentials:list"


async def _holding(container: ContainerInterface, *labels: str) -> list[bytes]:
    """Store ada with a passkey per label; return their ids."""
    entities = await container.get(PublicKeyCredentialUserEntityRepositoryInterface)
    records = await container.get(CredentialRecordRepositoryInterface)
    assert await entities.save_user_entity(a_user_entity("ada"))
    ids = [bytes([0xAA + index]) * 16 for index in range(len(labels))]
    for credential_id, label in zip(ids, labels, strict=True):
        await records.save_credential_record(a_credential_record(credential_id, label=label))
    return ids


def _row_of(display: str, credential_id: bytes) -> list[str] | None:
    """Return the cells the table shows beside ``credential_id``, or ``None`` without a row."""
    for line in display.splitlines():
        cells = [cell.strip() for cell in line.split("│")][1:-1]
        if cells and cells[0] == base64url(credential_id):
            return cells[1:]
    return None


async def test_each_passkey_is_shown_by_its_whole_id_its_label_dates_and_backup_flags() -> None:
    async with running(console_kernel()) as (application, container):
        laptop, phone = await _holding(container, "Laptop", "Phone")
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "ada"])

    assert code == ExitCode.SUCCESS
    registered = EARLIER.isoformat(timespec="seconds")
    assert _row_of(tester.display, laptop) == ["Laptop", registered, "never", "yes", "no"]
    assert _row_of(tester.display, phone) == ["Phone", registered, "never", "yes", "no"]
    assert "cose-key" not in tester.display
    assert base64url(b"cose-key") not in tester.display


async def test_a_user_holding_no_passkey_any_more_is_told_so() -> None:
    async with running(console_kernel()) as (application, container):
        entities = await container.get(PublicKeyCredentialUserEntityRepositoryInterface)
        assert await entities.save_user_entity(a_user_entity("ada"))
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "ada"])

    assert code == ExitCode.SUCCESS
    assert '"ada" in the realm "default" holds no passkey.' in tester.display


async def test_a_user_who_never_registered_a_passkey_is_named_and_refused() -> None:
    async with running(console_kernel()) as (application, _):
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "nobody"])

    assert code == ExitCode.FAILURE
    assert '"nobody"' in tester.display
