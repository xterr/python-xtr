"""Which class a deployment's credential records are."""

from __future__ import annotations

from typing import cast

import pytest

from xtr_security_webauthn.bundle.credential_record_config import CredentialRecordConfig
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.model.credential_record import CredentialRecord


class _AppRecord(AbstractCredentialRecord):
    pass


def test_the_shipped_record_is_the_default() -> None:
    assert CredentialRecordConfig().classname is CredentialRecord


def test_a_class_of_the_applications_own_is_kept() -> None:
    assert CredentialRecordConfig(classname=_AppRecord).classname is _AppRecord


@pytest.mark.parametrize("configured", [object, "CredentialRecord"])
def test_anything_but_a_record_class_is_refused_naming_the_setting(configured: object) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"credential_record\.classname"):
        _ = CredentialRecordConfig(classname=cast("type[AbstractCredentialRecord]", configured))
