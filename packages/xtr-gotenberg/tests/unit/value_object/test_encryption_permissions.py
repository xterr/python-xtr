from __future__ import annotations

from xtr_gotenberg.enumeration import EncryptionPermission
from xtr_gotenberg.value_object import EncryptionPermissions


def test_its_keys_are_the_permissions_gotenberg_names_in_its_order() -> None:
    assert list(EncryptionPermissions().to_json()) == [
        permission.value for permission in EncryptionPermission
    ]


def test_every_permission_is_granted_unless_denied() -> None:
    assert set(EncryptionPermissions().to_json().values()) == {True}


def test_a_denied_permission_is_sent_as_false() -> None:
    permissions = EncryptionPermissions(print=False, modify_content=False)

    assert permissions.to_json() == {
        "print": False,
        "printHighQuality": True,
        "modifyContent": False,
        "extractText": True,
        "modifyAnnotations": True,
        "fillForms": True,
        "assemble": True,
    }
