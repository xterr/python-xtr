from __future__ import annotations

from xtr_csp.exception import CspError, InvalidConfigurationError


def test_it_is_a_csp_error_and_a_value_error() -> None:
    error = InvalidConfigurationError("referrer_policy", "it is not a referrer policy")

    assert isinstance(error, CspError)
    assert isinstance(error, ValueError)


def test_it_carries_the_setting_and_the_reason() -> None:
    error = InvalidConfigurationError("hash_algorithm", "it is not a hash a browser accepts")

    assert (error.setting, error.reason) == ("hash_algorithm", "it is not a hash a browser accepts")


def test_its_message_names_the_setting_and_the_reason() -> None:
    error = InvalidConfigurationError("clickjacking.paths", "it is not a regular expression")

    assert str(error) == 'invalid "clickjacking.paths" setting: it is not a regular expression'
