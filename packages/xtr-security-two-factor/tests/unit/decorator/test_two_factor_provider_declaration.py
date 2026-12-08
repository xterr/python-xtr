"""A provider class declared under a name, and the method it records its proof under."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from xtr_security_two_factor.decorator.two_factor_provider_declaration import (
    TwoFactorProviderDeclaration,
)


def test_it_keeps_the_name_and_the_method() -> None:
    declared = TwoFactorProviderDeclaration("sms", "sms")

    assert (declared.alias, declared.method) == ("sms", "sms")


def test_two_declarations_of_one_name_and_method_are_equal() -> None:
    assert TwoFactorProviderDeclaration("sms", "otp") == TwoFactorProviderDeclaration("sms", "otp")


def test_it_is_frozen() -> None:
    declared = TwoFactorProviderDeclaration("sms", "sms")

    with pytest.raises(FrozenInstanceError):
        declared.method = "otp"  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point
