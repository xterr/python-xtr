"""Declaring, on a provider class itself, the name it is registered under and its method."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.exception import InvalidArgumentError

from xtr_security_two_factor.decorator.as_two_factor_provider import (
    TWO_FACTOR_PROVIDER_TAG,
    as_two_factor_provider,
    two_factor_providers_declared_on,
)
from xtr_security_two_factor.decorator.two_factor_provider_declaration import (
    TwoFactorProviderDeclaration,
)

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )


class _Provider:
    """A provider with nothing declared on it: each test declares a subclass of its own."""

    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        del context
        return True

    def needs_preparation(self) -> bool:
        return False

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        del user, realm

    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        del user, authentication_code, realm
        return False

    def get_authentication_method(self) -> str:
        return "otp"


def _a_provider_class() -> type[_Provider]:
    """Return a provider class of its own, so no declaration reaches another test."""

    class Provider(_Provider):
        pass

    return Provider


def test_it_records_the_alias_the_provider_is_registered_under() -> None:
    provider = as_two_factor_provider("sms", method="sms")(_a_provider_class())

    assert two_factor_providers_declared_on(provider) == (
        TwoFactorProviderDeclaration("sms", "sms"),
    )


def test_it_hands_back_the_class_it_declared() -> None:
    provider = _a_provider_class()

    assert as_two_factor_provider("sms", method="sms")(provider) is provider


def test_stacked_declarations_are_recorded_in_the_order_they_run() -> None:
    provider = as_two_factor_provider("text", method="sms")(
        as_two_factor_provider("sms", method="sms")(_a_provider_class()),
    )

    assert [declared.alias for declared in two_factor_providers_declared_on(provider)] == [
        "sms",
        "text",
    ]


def test_a_subclass_of_a_declared_provider_declares_nothing() -> None:
    declared = as_two_factor_provider("sms", method="sms")(_a_provider_class())

    subclass = type("Subclass", (declared,), {})

    assert two_factor_providers_declared_on(subclass) == ()


def test_a_class_never_declared_declares_nothing() -> None:
    assert two_factor_providers_declared_on(_a_provider_class()) == ()


def test_an_object_with_no_attributes_of_its_own_declares_nothing() -> None:
    assert two_factor_providers_declared_on(42) == ()


def test_an_empty_alias_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="non-empty alias"):
        _ = as_two_factor_provider("", method="otp")


def test_an_empty_method_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="non-empty method"):
        _ = as_two_factor_provider("sms", method="")


def test_the_method_a_password_records_is_refused_naming_it() -> None:
    with pytest.raises(InvalidArgumentError, match=re.escape('"pwd"')) as refused:
        _ = as_two_factor_provider("sms", method=AuthenticationMethod.PASSWORD)

    assert '"sms"' in str(refused.value)


def test_the_tag_a_declared_provider_carries_is_the_two_factor_providers() -> None:
    assert TWO_FACTOR_PROVIDER_TAG == "two_factor.provider"
