"""Which class a deployment's emailed codes are."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.email_auth_code_config import EmailAuthCodeConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode


@final
class _OwnEmailAuthCode(AbstractEmailAuthCode):
    """An application's own emailed code class."""


def test_the_shipped_code_is_the_default() -> None:
    assert EmailAuthCodeConfig().classname is EmailAuthCode


def test_a_code_class_of_the_applications_own_is_kept() -> None:
    assert EmailAuthCodeConfig(classname=_OwnEmailAuthCode).classname is _OwnEmailAuthCode


def test_a_class_that_is_no_code_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractEmailAuthCode]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email_auth_code.classname"')):
        _ = EmailAuthCodeConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractEmailAuthCode]", "EmailAuthCode")

    with pytest.raises(InvalidConfigurationError, match="AbstractEmailAuthCode"):
        _ = EmailAuthCodeConfig(classname=named)
