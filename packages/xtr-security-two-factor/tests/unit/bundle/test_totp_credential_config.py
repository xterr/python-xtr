"""Which class a deployment's authenticator-app enrolments are."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.totp_credential_config import TotpCredentialConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential


@final
class _OwnTotpCredential(AbstractTotpCredential):
    """An application's own enrolment class."""


def test_the_shipped_enrolment_is_the_default() -> None:
    assert TotpCredentialConfig().classname is TotpCredential


def test_an_enrolment_class_of_the_applications_own_is_kept() -> None:
    assert TotpCredentialConfig(classname=_OwnTotpCredential).classname is _OwnTotpCredential


def test_a_class_that_is_no_enrolment_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractTotpCredential]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"totp_credential.classname"')):
        _ = TotpCredentialConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractTotpCredential]", "TotpCredential")

    with pytest.raises(InvalidConfigurationError, match="AbstractTotpCredential"):
        _ = TotpCredentialConfig(classname=named)
