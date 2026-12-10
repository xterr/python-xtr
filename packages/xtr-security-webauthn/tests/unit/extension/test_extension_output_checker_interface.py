"""What a check of a ceremony's extension outputs answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.extension.extension_output_checker_interface import (
    ExtensionOutputCheckerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Mapping


class _Checker:
    def check(
        self,
        inputs: AuthenticationExtensions,
        client_outputs: AuthenticationExtensions,
        authenticator_outputs: Mapping[str, object] | None,
    ) -> None:
        del inputs, client_outputs, authenticator_outputs


def test_a_class_with_its_check_satisfies_it() -> None:
    assert isinstance(_Checker(), ExtensionOutputCheckerInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), ExtensionOutputCheckerInterface)
