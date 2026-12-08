"""What every user of the emailed codes shares: the address a code goes to, and what came of it."""

from __future__ import annotations

import pytest

from tests.support.emails import sending
from tests.support.models import EARLIER, an_email_credential
from tests.support.sign_in import a_user
from xtr_security_two_factor.email._codes import (
    confirmed_credential,
    normalised_code,
    resend_result_of,
)
from xtr_security_two_factor.email.email_resend_result import EmailResendResult
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("typed", ["123456", "123 456", "123-456", " 12\u00a034-56 "])
def test_a_code_is_read_without_the_dashes_and_spaces_typed_in_it(typed: str) -> None:
    assert normalised_code(typed) == "123456"


async def test_a_confirmed_address_is_found() -> None:
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential(confirmed_at=EARLIER))

    found = await confirmed_credential(credentials, "default", "ada")

    assert found is not None
    assert found.is_confirmed()


async def test_an_address_only_begun_is_not_found() -> None:
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential())

    assert await confirmed_credential(credentials, "default", "ada") is None


async def test_a_code_sent_is_answered_sent() -> None:
    sent = sending()

    result = await resend_result_of(
        sent.generator(),
        a_user(),
        an_email_credential(confirmed_at=EARLIER),
        "sign_in",
    )

    assert result == EmailResendResult(sent=True)


async def test_a_code_held_back_is_answered_with_the_wait() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=EARLIER)
    _ = await resend_result_of(generator, a_user(), credential, "sign_in")

    result = await resend_result_of(generator, a_user(), credential, "sign_in")

    assert result == EmailResendResult(sent=False, retry_after=60)


async def test_a_code_the_mailer_refused_is_answered_not_sent() -> None:
    sent = sending()
    sent.mailer.refusing = True

    result = await resend_result_of(
        sent.generator(),
        a_user(),
        an_email_credential(confirmed_at=EARLIER),
        "sign_in",
    )

    assert result == EmailResendResult(sent=False, send_failed=True)


async def test_no_address_is_answered_with_nothing_sent() -> None:
    sent = sending()

    result = await resend_result_of(sent.generator(), a_user(), None, "sign_in")

    assert result == EmailResendResult(sent=False)
    assert sent.mailer.attempts == 0
