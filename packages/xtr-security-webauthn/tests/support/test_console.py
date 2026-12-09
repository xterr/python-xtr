"""Running this package's commands through the console the kernel assembles."""

from __future__ import annotations

import pytest
from xtr_console import Application

from tests.support.console import console_kernel, running
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

pytestmark = pytest.mark.anyio


async def test_the_console_and_the_stores_of_one_container_are_handed_over() -> None:
    async with running(console_kernel()) as (application, container):
        records = await container.get(CredentialRecordRepositoryInterface)

    assert isinstance(application, Application)
    assert await records.find_one_by_credential_id(b"\x01" * 16) is None
