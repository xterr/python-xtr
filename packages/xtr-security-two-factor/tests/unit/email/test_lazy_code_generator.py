"""Reaching the sender of the codes only when a code is to be sent."""

from __future__ import annotations

import pytest

from tests.support.emails import sending
from tests.support.models import NOW, an_email_credential
from tests.support.sign_in import a_user
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.email._lazy_code_generator import (
    LazyCodeGenerator,
    code_generator_on_first_use,
)
from xtr_security_two_factor.email.code_generator_interface import CodeGeneratorInterface

pytestmark = pytest.mark.anyio


def _held(generator: CodeGeneratorInterface) -> OneServiceLocator[CodeGeneratorInterface]:
    return OneServiceLocator(generator)


def test_nothing_is_built_before_a_code_is_sent() -> None:
    locator = _held(sending().generator())

    _ = code_generator_on_first_use(locator.as_locator())

    assert locator.asked == 0


async def test_the_sender_is_built_once_and_sends() -> None:
    sent = sending()
    locator = _held(sent.generator(resend_interval=0))
    lazy = code_generator_on_first_use(locator.as_locator())
    credential = an_email_credential(confirmed_at=NOW)

    assert await lazy.generate_and_send(a_user(), credential, "sign_in") == 0
    assert await lazy.generate_and_send(a_user(), credential, "enrollment") == 0
    assert locator.asked == 1
    assert len(sent.mailer.sent) == 2


async def test_the_wait_is_read_from_the_sender_built_once() -> None:
    sent = sending()
    locator = _held(sent.generator(resend_interval=60))
    lazy = code_generator_on_first_use(locator.as_locator())
    credential = an_email_credential(confirmed_at=NOW)

    assert await lazy.available_in(credential, "sign_in") == 0
    assert await lazy.generate_and_send(a_user(), credential, "sign_in") == 0
    assert await lazy.available_in(credential, "sign_in") == 60
    assert locator.asked == 1


def test_its_reading_names_only_the_type() -> None:
    lazy = LazyCodeGenerator(_held(sending().generator()).as_locator())

    assert repr(lazy) == "LazyCodeGenerator()"
