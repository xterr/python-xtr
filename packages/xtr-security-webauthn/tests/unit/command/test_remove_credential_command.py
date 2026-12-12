"""``webauthn:credentials:remove`` removes one passkey of a user — even the last, with a warning."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_console import CommandTester, ExitCode
from xtr_security_http.util import base64url

from tests.fixtures.passkey_app.listeners import FactorChanges
from tests.support.console import console_kernel, running
from tests.support.records import a_credential_record, a_user_entity
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "webauthn:credentials:remove"


async def _holding(container: ContainerInterface, *labels: str) -> list[bytes]:
    """Store ada with a passkey per label; return their ids."""
    entities = await container.get(PublicKeyCredentialUserEntityRepositoryInterface)
    records = await container.get(CredentialRecordRepositoryInterface)
    assert await entities.save_user_entity(a_user_entity("ada"))
    ids = [bytes([0xAA + index]) * 16 for index in range(len(labels))]
    for credential_id, label in zip(ids, labels, strict=True):
        await records.save_credential_record(a_credential_record(credential_id, label=label))
    return ids


async def test_a_passkey_of_the_user_is_removed_and_the_others_stay() -> None:
    async with running(console_kernel()) as (application, container):
        laptop, phone = await _holding(container, "Laptop", "Phone")
        records = await container.get(CredentialRecordRepositoryInterface)
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "ada", base64url(laptop)])

        assert code == ExitCode.SUCCESS
        assert await records.find_one_by_credential_id(laptop) is None
        assert await records.find_one_by_credential_id(phone) is not None
    assert "ends at its next request" in tester.display
    assert "last passkey" not in tester.display


async def test_the_last_passkey_is_removed_too_with_a_warning() -> None:
    async with running(console_kernel()) as (application, container):
        (laptop,) = await _holding(container, "Laptop")
        records = await container.get(CredentialRecordRepositoryInterface)
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "ada", base64url(laptop)])

        assert code == ExitCode.SUCCESS
        assert await records.find_one_by_credential_id(laptop) is None
    assert "last passkey" in tester.display


@pytest.mark.parametrize("labels", [("Laptop", "Phone"), ("Laptop",)])
async def test_a_removal_is_announced_to_the_application_even_of_the_last(
    labels: tuple[str, ...],
) -> None:
    async with running(console_kernel()) as (application, container):
        laptop = (await _holding(container, *labels))[0]
        changes = await container.get(FactorChanges)
        tester = CommandTester(application, _COMMAND, width=240)

        _ = await tester.execute(["default", "ada", base64url(laptop)])

        assert changes.changes == [("ada", "passkey", "removed")]


async def test_a_passkey_the_user_does_not_hold_is_named_left_alone_and_nothing_announced() -> None:
    async with running(console_kernel()) as (application, container):
        (laptop,) = await _holding(container, "Laptop")
        records = await container.get(CredentialRecordRepositoryInterface)
        await records.save_credential_record(
            a_credential_record(b"\xbb" * 16, user_handle=b"\x09" * 32)
        )
        changes = await container.get(FactorChanges)
        tester = CommandTester(application, _COMMAND, width=240)

        codes = [
            await tester.execute(["default", "ada", base64url(b"\xbb" * 16)]),
            await tester.execute(["default", "ada", "not base64url!"]),
        ]

        assert await records.find_one_by_credential_id(b"\xbb" * 16) is not None
        assert await records.find_one_by_credential_id(laptop) is not None
        assert changes.changes == []
    assert codes == [ExitCode.FAILURE, ExitCode.FAILURE]
    assert "not base64url!" in tester.display


async def test_a_user_who_never_registered_a_passkey_is_named_refused_and_nothing_announced() -> (
    None
):
    async with running(console_kernel()) as (application, container):
        changes = await container.get(FactorChanges)
        tester = CommandTester(application, _COMMAND, width=240)

        code = await tester.execute(["default", "nobody", base64url(b"\xaa" * 16)])

        assert changes.changes == []
    assert code == ExitCode.FAILURE
    assert "No passkey was ever registered" in tester.display
    assert '"nobody"' in tester.display
