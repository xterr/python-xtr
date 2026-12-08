"""The generation of a user's second factors a trusted browser is bound to."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from typing import final

import pytest
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.models import NOW, a_backup_code, a_totp_credential
from tests.support.sign_in import a_user
from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.trusted_device.factor_generation import FactorGeneration

pytestmark = pytest.mark.anyio

_ADA = a_user()


def _with_password(password: str) -> InMemoryUser:
    return InMemoryUser("ada", password, roles=["ROLE_USER"])


def _generation() -> tuple[FactorGeneration, TotpCredentialRepository, BackupCodeRepository]:
    enrolments, codes = TotpCredentialRepository(), BackupCodeRepository()
    generation = FactorGeneration(
        totp_credential_repository=enrolments,
        backup_code_repository=codes,
    )
    return generation, enrolments, codes


async def test_a_generation_is_a_digest_naming_nothing() -> None:
    generation, enrolments, _ = _generation()
    await enrolments.save(a_totp_credential("an-enrolment-of-ada"))

    digest = await generation.of(_ADA)

    assert len(digest) == 64
    assert "ada" not in digest


async def test_nothing_changed_is_the_same_generation() -> None:
    generation, enrolments, codes = _generation()
    await enrolments.save(a_totp_credential())
    await codes.replace_all("default", "ada", [a_backup_code()])

    assert await generation.of(_ADA) == await generation.of(_ADA)


async def test_enrolling_an_app_turns_the_generation() -> None:
    generation, enrolments, _ = _generation()
    before = await generation.of(_ADA)

    await enrolments.save(a_totp_credential(confirmed_at=NOW))

    assert await generation.of(_ADA) != before


async def test_confirming_an_app_turns_the_generation() -> None:
    generation, enrolments, _ = _generation()
    credential = a_totp_credential()
    await enrolments.save(credential)
    before = await generation.of(_ADA)

    await enrolments.save(credential.confirm(NOW))

    assert await generation.of(_ADA) != before


async def test_beginning_another_app_turns_nothing_until_it_is_confirmed() -> None:
    generation, enrolments, _ = _generation()
    await enrolments.save(a_totp_credential("working", confirmed_at=NOW))
    before = await generation.of(_ADA)

    await enrolments.save(a_totp_credential("begun"))

    assert await generation.of(_ADA) == before


async def test_replacing_an_app_turns_the_generation() -> None:
    generation, enrolments, _ = _generation()
    await enrolments.save(a_totp_credential("first", confirmed_at=NOW))
    before = await generation.of(_ADA)

    await enrolments.save(a_totp_credential("second", confirmed_at=NOW))

    assert await generation.of(_ADA) != before


async def test_removing_an_app_turns_the_generation() -> None:
    generation, enrolments, _ = _generation()
    credential = a_totp_credential(confirmed_at=NOW)
    await enrolments.save(credential)
    before = await generation.of(_ADA)

    await enrolments.remove(credential)

    assert await generation.of(_ADA) != before


async def test_issuing_new_backup_codes_turns_the_generation() -> None:
    generation, _, codes = _generation()
    await codes.replace_all("default", "ada", [a_backup_code()])
    before = await generation.of(_ADA)

    await codes.replace_all(
        "default",
        "ada",
        [a_backup_code("code-2", created_at=NOW + timedelta(minutes=5))],
    )

    assert await generation.of(_ADA) != before


async def test_spending_a_backup_code_of_several_leaves_the_generation() -> None:
    generation, _, codes = _generation()
    spent = a_backup_code("code-1")
    await codes.replace_all("default", "ada", [spent, a_backup_code("code-2")])
    before = await generation.of(_ADA)

    _ = await codes.spend(spent, NOW)

    assert await generation.of(_ADA) == before


async def test_another_realm_is_another_generation() -> None:
    generation, enrolments, _ = _generation()
    await enrolments.save(a_totp_credential())

    assert await generation.of(_ADA, "staff") != await generation.of(_ADA)


async def test_a_factor_not_kept_weighs_nothing() -> None:
    assert await FactorGeneration().of(_ADA) == await FactorGeneration().of(_ADA)


async def test_a_changed_password_turns_the_generation_when_it_is_bound() -> None:
    generation = FactorGeneration(signature_properties=("password",))

    before = await generation.of(_with_password("old-hash"))

    assert await generation.of(_with_password("new-hash")) != before


async def test_a_changed_password_leaves_the_generation_when_it_is_not_bound() -> None:
    generation = FactorGeneration()

    assert await generation.of(_with_password("old-hash")) == await generation.of(
        _with_password("new-hash"),
    )


async def test_a_property_the_user_lacks_is_refused_naming_it() -> None:
    generation = FactorGeneration(signature_properties=("employee_number",))

    with pytest.raises(InvalidArgumentError, match='"employee_number"'):
        _ = await generation.of(_ADA)


@final
class _Tier(Enum):
    GOLD = "gold"
    SILVER = "silver"


@final
@dataclass
class _Member:
    tier: object

    def get_user_identifier(self) -> str:
        return "ada"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (_Tier.GOLD, _Tier.SILVER),
        (True, False),
        (1, 2),
        (NOW, NOW + timedelta(days=1)),
        (None, "set"),
    ],
    ids=["enum", "bool", "int", "instant", "none"],
)
async def test_every_plain_property_is_weighed(before: object, after: object) -> None:
    generation = FactorGeneration(signature_properties=("tier",))

    turned = await generation.of(_Member(before)) != await generation.of(_Member(after))  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type] -- a user is anything naming its identifier

    assert turned


async def test_a_property_holding_no_plain_value_is_refused() -> None:
    generation = FactorGeneration(signature_properties=("tier",))

    with pytest.raises(InvalidArgumentError, match='"tier"'):
        _ = await generation.of(_Member(object()))  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type] -- a user is anything naming its identifier


def test_the_text_form_names_the_properties_and_no_value() -> None:
    assert repr(FactorGeneration(signature_properties=("password",))) == (
        "FactorGeneration(signature_properties=('password',))"
    )
