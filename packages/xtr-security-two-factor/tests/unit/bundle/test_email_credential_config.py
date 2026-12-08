"""Which class a deployment's email addresses are."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.email_credential_config import EmailCredentialConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.model.email_credential import EmailCredential


@final
class _OwnEmailCredential(AbstractEmailCredential):
    """An application's own address class."""


def test_the_shipped_address_is_the_default() -> None:
    assert EmailCredentialConfig().classname is EmailCredential


def test_an_address_class_of_the_applications_own_is_kept() -> None:
    assert EmailCredentialConfig(classname=_OwnEmailCredential).classname is _OwnEmailCredential


def test_a_class_that_is_no_address_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractEmailCredential]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email_credential.classname"')):
        _ = EmailCredentialConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractEmailCredential]", "EmailCredential")

    with pytest.raises(InvalidConfigurationError, match="AbstractEmailCredential"):
        _ = EmailCredentialConfig(classname=named)
