"""The provider the tests run the second step with keeps the contract every provider keeps."""

from __future__ import annotations

import pytest

from tests.support.providers import CODE, FakeProvider, a_registry
from tests.support.sign_in import a_context, a_first_factor_token, a_user
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)

pytestmark = pytest.mark.anyio


def test_it_is_a_provider() -> None:
    assert isinstance(FakeProvider(), TwoFactorProviderInterface)


async def test_it_begins_for_a_user_enrolled_in_it() -> None:
    assert await FakeProvider(enrolled=("ada",)).begin_authentication(a_context())


async def test_it_does_not_begin_for_a_user_who_is_not() -> None:
    context = a_context(a_first_factor_token(a_user("bob")))

    assert not await FakeProvider(enrolled=("ada",)).begin_authentication(context)


async def test_its_code_proves_it_for_an_enrolled_user() -> None:
    assert await FakeProvider().validate_authentication_code(a_user(), CODE)


async def test_another_code_proves_nothing() -> None:
    assert not await FakeProvider().validate_authentication_code(a_user(), "654321")


async def test_its_code_proves_nothing_for_a_user_who_is_not_enrolled() -> None:
    assert not await FakeProvider().validate_authentication_code(a_user("bob"), CODE)


async def test_it_records_every_code_it_checked_and_for_whom() -> None:
    provider = FakeProvider()

    _ = await provider.validate_authentication_code(a_user(), "000000")
    _ = await provider.validate_authentication_code(a_user("bob"), CODE)

    assert provider.checked == [("ada", "000000"), ("bob", CODE)]


async def test_it_records_whom_it_prepared() -> None:
    provider = FakeProvider(preparation=True)

    await provider.prepare_authentication(a_user())

    assert provider.prepared == ["ada"]


async def test_it_records_the_realm_it_was_asked_in_each_time() -> None:
    provider = FakeProvider(preparation=True)

    _ = await provider.begin_authentication(a_context(realm="staff"))
    await provider.prepare_authentication(a_user(), "staff")
    _ = await provider.validate_authentication_code(a_user(), CODE, "staff")

    assert provider.realms == ["staff", "staff", "staff"]


def test_it_needs_preparation_when_told_to() -> None:
    assert FakeProvider(preparation=True).needs_preparation()


def test_it_needs_no_preparation_unless_told_to() -> None:
    assert not FakeProvider().needs_preparation()


def test_its_proof_is_a_one_time_password_unless_told_otherwise() -> None:
    assert FakeProvider().get_authentication_method() == "otp"


def test_its_proof_is_recorded_under_the_method_it_was_given() -> None:
    assert FakeProvider(method="hwk").get_authentication_method() == "hwk"


def test_a_registry_of_fakes_declares_each_under_the_method_it_records() -> None:
    registry = a_registry({"totp": FakeProvider(), "key": FakeProvider(method="hwk")})

    assert (
        registry.get_authentication_method("totp"),
        registry.get_authentication_method("key"),
    ) == ("otp", "hwk")
