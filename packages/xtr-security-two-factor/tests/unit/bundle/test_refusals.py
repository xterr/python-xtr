"""The refusals a firewall's second step is checked against, one at a time."""

from __future__ import annotations

import pytest
from xtr_security.bundle import FirewallConfig, FormLoginConfig, JsonLoginConfig

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig
from xtr_security_two_factor.bundle._refusals import (
    refuse_a_second_step_on_a_stateless_firewall,
    refuse_a_shared_context_without_the_step,
    refuse_an_unchecked_forgery_token,
    refuse_throttling_without_storage,
)
from xtr_security_two_factor.exception import InvalidConfigurationError

#: What the code counts of a step are keyed with, in these tests.
_SECRET = "a-throttling-secret-of-32-bytes-at-least"


class _ApplicationAnswer:
    """An answer of the application's own, standing for any of the step's three."""


def _firewall(
    *authenticators: object,
    stateless: bool = False,
    context_key: str | None = None,
) -> FirewallConfig:
    return FirewallConfig(
        pattern=r"^/",
        stateless=stateless,
        context_key=context_key,
        authenticators=authenticators,
    )


def _sharing(
    step: TwoFactorAuthenticatorConfig,
    other_step: TwoFactorAuthenticatorConfig,
) -> dict[str, FirewallConfig]:
    """Return ``main`` running ``step`` and ``admin`` running ``other_step``, in one context."""
    return {
        "main": _firewall(FormLoginConfig(login_path="/login"), step, context_key="shared"),
        "admin": _firewall(
            FormLoginConfig(login_path="/admin/login"),
            other_step,
            context_key="shared",
        ),
    }


def test_a_step_on_a_stateless_firewall_is_refused_naming_the_firewall() -> None:
    firewall = _firewall(JsonLoginConfig(), TwoFactorAuthenticatorConfig(), stateless=True)

    with pytest.raises(InvalidConfigurationError, match=r'firewall "api".*stateless=False'):
        refuse_a_second_step_on_a_stateless_firewall("api", firewall)


def test_a_step_on_a_stateful_firewall_is_let_be() -> None:
    firewall = _firewall(FormLoginConfig(login_path="/login"), TwoFactorAuthenticatorConfig())

    refuse_a_second_step_on_a_stateless_firewall("main", firewall)


def test_counting_codes_with_no_storage_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"throttling"'):
        refuse_throttling_without_storage(
            "main",
            TwoFactorAuthenticatorConfig(),
            storage_registered=False,
        )


def test_counting_codes_in_a_registered_storage_is_let_be() -> None:
    refuse_throttling_without_storage(
        "main",
        TwoFactorAuthenticatorConfig(),
        storage_registered=True,
    )


def test_counting_nothing_needs_no_storage() -> None:
    refuse_throttling_without_storage(
        "main",
        TwoFactorAuthenticatorConfig(throttling=None),
        storage_registered=False,
    )


def test_a_forgery_token_no_login_form_of_the_firewall_carries_is_refused() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(FormLoginConfig(login_path="/login"), step)

    with pytest.raises(InvalidConfigurationError, match="enable_csrf=True on the firewall's"):
        refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_forgery_token_beside_a_json_login_alone_is_refused() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(JsonLoginConfig(), step)

    with pytest.raises(InvalidConfigurationError, match="FormLoginConfig"):
        refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_forgery_token_a_login_form_of_the_firewall_also_carries_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(FormLoginConfig(login_path="/login", enable_csrf=True), step)

    refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_code_form_carrying_no_forgery_token_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewall = _firewall(FormLoginConfig(login_path="/login"), step)

    refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_context_shared_with_a_firewall_without_the_step_is_refused_naming_it() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewalls = {
        "main": _firewall(FormLoginConfig(login_path="/login"), step, context_key="shared"),
        "admin": _firewall(FormLoginConfig(login_path="/admin/login"), context_key="shared"),
    }

    with pytest.raises(InvalidConfigurationError, match=r'"admin".*context_key') as refused:
        refuse_a_shared_context_without_the_step("main", step, firewalls)

    assert 'firewall "main"' in str(refused.value)


def test_a_context_named_after_a_firewall_without_the_step_is_refused() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewalls = {
        "main": _firewall(FormLoginConfig(login_path="/login"), step),
        "admin": _firewall(FormLoginConfig(login_path="/admin/login"), context_key="main"),
    }

    with pytest.raises(InvalidConfigurationError, match="context_key"):
        refuse_a_shared_context_without_the_step("main", step, firewalls)


@pytest.mark.parametrize(
    ("other_step", "differing"),
    [
        (
            TwoFactorAuthenticatorConfig(realm="staff"),
            '"realm" differs: "default" on "main", "staff" on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(multi_factor=True),
            '"multi_factor" differs: False on "main", True on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(pending_lifetime=3600),
            '"pending_lifetime" differs: 600 on "main", 3600 on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(post_only=False),
            '"post_only" differs: True on "main", False on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(enable_csrf=True),
            '"enable_csrf" differs: False on "main", True on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(throttling=None),
            '"throttling" differs: set on "main", None on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(limit=50)),
            '"throttling.limit" differs: 5 on "main", 50 on "admin"',
        ),
        (
            TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(interval="1 hour")),
            '"throttling.interval" differs: "15 minutes" on "main", "1 hour" on "admin"',
        ),
    ],
    ids=[
        "realm",
        "multi_factor",
        "pending_lifetime",
        "post_only",
        "enable_csrf",
        "throttling",
        "throttling.limit",
        "throttling.interval",
    ],
)
def test_a_context_shared_with_a_step_deciding_otherwise_is_refused_naming_the_setting(
    other_step: TwoFactorAuthenticatorConfig,
    differing: str,
) -> None:
    # Either firewall finishes a sign-in the other began, so the weaker step
    # would decide every sign-in of the context.
    step = TwoFactorAuthenticatorConfig()

    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_a_shared_context_without_the_step("main", step, _sharing(step, other_step))

    assert differing in str(refused.value)
    assert 'context "shared"' in str(refused.value)
    assert "context_key" in str(refused.value)


def test_a_context_shared_with_a_step_counting_under_another_secret_is_refused_unshown() -> None:
    # One count needs one key: two secrets would key two counts of one account.
    other_secret = "another-throttling-secret-of-32-bytes"
    step = TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(secret=_SECRET))
    other_step = TwoFactorAuthenticatorConfig(
        throttling=TwoFactorThrottlingConfig(secret=other_secret),
    )

    with pytest.raises(InvalidConfigurationError, match=r'"throttling\.secret" differs') as refused:
        refuse_a_shared_context_without_the_step("main", step, _sharing(step, other_step))

    assert _SECRET not in str(refused.value)
    assert other_secret not in str(refused.value)
    assert '"main"' in str(refused.value)
    assert '"admin"' in str(refused.value)


def test_a_context_shared_with_the_same_step_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig()
    other_step = TwoFactorAuthenticatorConfig(check_path="/admin/2fa_check")
    firewalls = {
        "main": _firewall(FormLoginConfig(login_path="/login"), step, context_key="shared"),
        "admin": _firewall(
            FormLoginConfig(login_path="/admin/login"),
            other_step,
            context_key="shared",
        ),
    }

    refuse_a_shared_context_without_the_step("main", step, firewalls)


def test_a_context_shared_with_a_step_on_other_paths_fields_and_answers_is_let_be() -> None:
    # Each firewall's form posts to its own check path, and each answers in
    # its own words: none of it changes what finishes a sign-in.
    step = TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(secret=_SECRET))
    other_step = TwoFactorAuthenticatorConfig(
        check_path="/admin/2fa_check",
        auth_form_path="/admin/2fa",
        default_target_path="/admin",
        always_use_default_target_path=True,
        auth_code_parameter_name="code",
        trusted_parameter_name="trust",
        remember_me_sets_trusted=True,
        prepare_on_login=True,
        prepare_on_access_denied=True,
        csrf_parameter="token",
        csrf_token_id="admin_two_factor",
        json=True,
        throttling=TwoFactorThrottlingConfig(secret=_SECRET),
        success_handler=_ApplicationAnswer,
        failure_handler=_ApplicationAnswer,
        authentication_required_handler=_ApplicationAnswer,
    )

    refuse_a_shared_context_without_the_step("main", step, _sharing(step, other_step))


def test_a_context_of_its_own_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewalls = {
        "main": _firewall(FormLoginConfig(login_path="/login"), step),
        "admin": _firewall(FormLoginConfig(login_path="/admin/login")),
    }

    refuse_a_shared_context_without_the_step("main", step, firewalls)


def test_a_firewall_reading_no_context_shares_none() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewalls = {
        "main": _firewall(FormLoginConfig(login_path="/login"), step, context_key="shared"),
        "api": _firewall(JsonLoginConfig(), stateless=True, context_key="shared"),
        "assets": FirewallConfig(pattern=r"^/assets", security=False, context_key="shared"),
    }

    refuse_a_shared_context_without_the_step("main", step, firewalls)
