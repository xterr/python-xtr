"""What the code form of a pending sign-in is rendered from."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext


def _form() -> TwoFactorFormContext:
    return TwoFactorFormContext(
        firewall_name="main",
        provider_name="totp",
        other_provider_names=("backup_code",),
        auth_code_parameter_name="_auth_code",
        trusted_parameter_name="_trusted",
        csrf_parameter_name="_csrf_token",
        csrf_token_id="two_factor",
        check_path="/2fa_check",
        logout_path="/logout",
    )


def test_a_form_knows_no_error_until_one_is_read() -> None:
    assert _form().error is None


def test_a_form_offers_no_trust_in_the_browser_unless_told() -> None:
    assert _form().display_trusted_option is False


def test_a_form_is_immutable() -> None:
    form = _form()

    with pytest.raises(AttributeError):
        form.check_path = "/elsewhere"  # pyright: ignore[reportAttributeAccessIssue]  # ty: ignore[invalid-assignment] -- the refusal is what is tested
