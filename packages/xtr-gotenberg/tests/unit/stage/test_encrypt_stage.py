from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import EncryptionAlgorithm
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import EncryptStage
from xtr_gotenberg.value_object import EncryptionPermissions

_PLANTED_FOR_USER = "planted-user-secret"
_PLANTED_FOR_OWNER = "planted-owner-secret"
"""Passwords planted where nothing but Gotenberg may read them."""


def test_a_user_password_alone_is_enough() -> None:
    assert EncryptStage(user_password=_PLANTED_FOR_USER).to_json() == {
        "op": "encrypt",
        "userPassword": _PLANTED_FOR_USER,
    }


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    permissions = EncryptionPermissions(print=False, assemble=False)
    stage = EncryptStage(
        owner_password=_PLANTED_FOR_OWNER,
        algorithm=EncryptionAlgorithm.RC4_128,
        permissions=permissions,
        drop_signatures=False,
    )

    assert stage.to_json() == {
        "op": "encrypt",
        "ownerPassword": _PLANTED_FOR_OWNER,
        "algorithm": "rc4-128",
        "permissions": permissions.to_json(),
        "dropSignatures": False,
    }


@pytest.mark.parametrize(("user_password", "owner_password"), [(None, None), ("", ""), ("", None)])
def test_an_encryption_without_a_password_is_missing_one(
    user_password: str | None, owner_password: str | None
) -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"user_password.*owner_password"):
        _ = EncryptStage(user_password=user_password, owner_password=owner_password)


def test_the_passwords_stay_out_of_its_repr() -> None:
    shown = repr(EncryptStage(user_password=_PLANTED_FOR_USER, owner_password=_PLANTED_FOR_OWNER))

    assert "planted" not in shown


def test_it_reads_no_file() -> None:
    assert EncryptStage(user_password=_PLANTED_FOR_USER).files() == ()
