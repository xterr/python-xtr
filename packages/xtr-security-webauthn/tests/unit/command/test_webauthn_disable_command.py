"""``webauthn:disable`` forgets every passkey of a user and the user, the handle printed first."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_console import CommandTester, ExitCode
from xtr_security_http.util import base64url

from tests.fixtures.passkey_app.listeners import FactorChanges
from tests.support.console import console_kernel, running
from tests.support.records import HANDLE, OTHER_HANDLE, a_credential_record, a_user_entity
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "webauthn:disable"


async def _holding(container: ContainerInterface, *labels: str) -> list[bytes]:
    """Store ada with a passkey per label; return their ids."""
    entities = await container.get(PublicKeyCredentialUserEntityRepositoryInterface)
    records = await container.get(CredentialRecordRepositoryInterface)
    assert await entities.save_user_entity(a_user_entity("ada"))
    ids = [bytes([0xAA + index]) * 16 for index in range(len(labels))]
    for credential_id, label in zip(ids, labels, strict=True):
        await records.save_credential_record(a_credential_record(credential_id, label=label))
    return ids


async def test_every_passkey_and_the_user_are_forgotten_and_no_one_else() -> None:
    async with running(console_kernel()) as (application, container):
        laptop, phone = await _holding(container, "Laptop", "Phone")
        entities = await container.get(PublicKeyCredentialUserEntityRepositoryInterface)
        records = await container.get(CredentialRecordRepositoryInterface)
        assert await entities.save_user_entity(a_user_entity("eve", user_handle=OTHER_HANDLE))
        await records.save_credential_record(
            a_credential_record(b"\xbb" * 16, user_handle=OTHER_HANDLE)
        )
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "ada"])

        assert code == ExitCode.SUCCESS
        assert await entities.find_one_by_user_identifier("default", "ada") is None
        assert await records.find_one_by_credential_id(laptop) is None
        assert await records.find_one_by_credential_id(phone) is None
        assert await entities.find_one_by_user_identifier("default", "eve") is not None
        assert await records.find_one_by_credential_id(b"\xbb" * 16) is not None


async def test_the_signal_api_warning_and_the_handle_are_printed_before_the_user_goes() -> None:
    async with running(console_kernel()) as (application, container):
        _ = await _holding(container, "Laptop")
        tester = CommandTester(application, _COMMAND, width=240)

        _ = await tester.execute(["default", "ada"])

    display = " ".join(tester.display.split())
    assert "Signal API" in display
    assert base64url(HANDLE) in display
    assert display.index(base64url(HANDLE)) < display.index("forgotten")


async def test_the_passkeys_forgotten_are_announced_to_the_application_once() -> None:
    async with running(console_kernel()) as (application, container):
        _ = await _holding(container, "Laptop", "Phone")
        changes = await container.get(FactorChanges)
        tester = CommandTester(application, _COMMAND, width=240)

        _ = await tester.execute(["default", "ada"])

        assert changes.changes == [("ada", "passkey", "removed")]


async def test_a_user_who_never_registered_a_passkey_is_named_refused_and_nothing_announced() -> (
    None
):
    async with running(console_kernel()) as (application, container):
        changes = await container.get(FactorChanges)
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "nobody"])

        assert changes.changes == []
    assert code == ExitCode.FAILURE
    assert '"nobody"' in tester.display
