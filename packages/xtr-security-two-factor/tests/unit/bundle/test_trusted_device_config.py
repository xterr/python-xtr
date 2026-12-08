"""Whether a deployment lets users trust a browser, and how that browser's cookie is set."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.trusted_device import TrustedDevice


@final
class _OwnTrustedDevice(AbstractTrustedDevice):
    """An application's own trusted browser class."""


def test_the_shipped_trusted_browser_is_the_default() -> None:
    assert TrustedDeviceConfig().classname is TrustedDevice


def test_a_trusted_browser_class_of_the_applications_own_is_kept() -> None:
    assert TrustedDeviceConfig(classname=_OwnTrustedDevice).classname is _OwnTrustedDevice


def test_a_class_that_is_no_trusted_browser_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractTrustedDevice]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.classname"')):
        _ = TrustedDeviceConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractTrustedDevice]", "TrustedDevice")

    with pytest.raises(InvalidConfigurationError, match="AbstractTrustedDevice"):
        _ = TrustedDeviceConfig(classname=named)


def test_users_may_trust_no_browser_unless_told() -> None:
    assert TrustedDeviceConfig().enabled is False


def test_a_browser_is_trusted_fourteen_days_unless_told_otherwise() -> None:
    assert TrustedDeviceConfig().lifetime == 14 * 86400


def test_the_cookie_is_a_secure_host_cookie_by_default() -> None:
    config = TrustedDeviceConfig()

    assert (
        config.cookie_name,
        config.cookie_secure,
        config.cookie_same_site,
        config.cookie_path,
        config.cookie_domain,
    ) == ("__Host-two_factor_trusted", True, "lax", "/", None)


def test_a_trusted_browser_is_ignored_on_a_re_authentication_unless_told() -> None:
    assert TrustedDeviceConfig().honored_on_re_authentication is False


def test_a_list_of_secrets_is_kept_as_a_tuple() -> None:
    config = TrustedDeviceConfig(secret=cast("tuple[str, ...]", cast("object", ["new", "old"])))

    assert config.secret == ("new", "old")


def test_the_secret_is_left_out_of_the_text_form() -> None:
    assert "a-secret" not in repr(TrustedDeviceConfig(secret="a-secret"))


def test_one_string_of_signature_properties_is_refused() -> None:
    named = cast("tuple[str, ...]", cast("object", "password"))

    with pytest.raises(
        InvalidConfigurationError,
        match=re.escape('"trusted_device.signature_properties"'),
    ):
        _ = TrustedDeviceConfig(signature_properties=named)


def test_a_lifetime_of_no_time_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.lifetime"')):
        _ = TrustedDeviceConfig(lifetime=0)


def test_an_empty_cookie_name_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.cookie_name"')):
        _ = TrustedDeviceConfig(cookie_name="")


def test_a_cross_site_rule_no_browser_knows_is_refused() -> None:
    with pytest.raises(
        InvalidConfigurationError,
        match=re.escape('"trusted_device.cookie_same_site"'),
    ):
        _ = TrustedDeviceConfig(cookie_same_site="sometimes")


@pytest.mark.parametrize("name", ["__Host-trusted", "__Secure-trusted"])
def test_a_prefixed_cookie_that_is_not_secure_is_refused(name: str) -> None:
    with pytest.raises(
        InvalidConfigurationError, match=re.escape('"trusted_device.cookie_secure"')
    ):
        _ = TrustedDeviceConfig(cookie_name=name, cookie_secure=False)


def test_a_host_cookie_on_another_path_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.cookie_path"')):
        _ = TrustedDeviceConfig(cookie_path="/account")


def test_a_host_cookie_for_a_domain_is_refused() -> None:
    with pytest.raises(
        InvalidConfigurationError, match=re.escape('"trusted_device.cookie_domain"')
    ):
        _ = TrustedDeviceConfig(cookie_domain="example.test")


def test_a_secure_prefixed_cookie_may_name_a_path_and_a_domain() -> None:
    config = TrustedDeviceConfig(
        cookie_name="__Secure-trusted",
        cookie_path="/account",
        cookie_domain="example.test",
    )

    assert config.cookie_domain == "example.test"


def test_a_plain_cookie_may_travel_over_plain_http() -> None:
    assert not TrustedDeviceConfig(cookie_name="trusted", cookie_secure=False).cookie_secure


def test_a_cookie_name_read_from_the_environment_is_not_weighed() -> None:
    named = cast("str", object())

    assert TrustedDeviceConfig(cookie_name=named, cookie_secure=False).cookie_name is named
