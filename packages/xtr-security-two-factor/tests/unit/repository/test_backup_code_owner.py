"""Backup codes are replaced one user at a time: the check every repository makes."""

from __future__ import annotations

import pytest

from tests.support.models import a_backup_code
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.repository._backup_code_owner import refuse_codes_of_another_user


def test_codes_of_the_user_in_the_realm_pass() -> None:
    refuse_codes_of_another_user("default", "ada", [a_backup_code("one"), a_backup_code("two")])


def test_no_code_at_all_passes() -> None:
    refuse_codes_of_another_user("default", "ada", [])


def test_a_code_of_another_user_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="another user or realm"):
        refuse_codes_of_another_user("default", "ada", [a_backup_code(user_identifier="bob")])


def test_a_code_of_another_realm_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="another user or realm"):
        refuse_codes_of_another_user("default", "ada", [a_backup_code(realm="admin")])


def test_the_refusal_names_the_realm_and_never_the_user() -> None:
    with pytest.raises(InvalidArgumentError) as refused:
        refuse_codes_of_another_user("default", "ada", [a_backup_code(user_identifier="bob")])

    assert "'default'" in str(refused.value)
    assert "ada" not in str(refused.value)
    assert "bob" not in str(refused.value)
