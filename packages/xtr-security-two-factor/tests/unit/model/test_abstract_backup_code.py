"""The stored backup code every class of one starts from."""

from __future__ import annotations

from tests.support.models import EARLIER, NOW, a_backup_code


def test_it_holds_what_it_was_issued_with() -> None:
    code = a_backup_code("code-7", "admin", "grace", code_hash="hashed", created_at=EARLIER)

    assert code.get_identifier() == "code-7"
    assert code.get_realm() == "admin"
    assert code.get_user_identifier() == "grace"
    assert code.get_code_hash() == "hashed"
    assert code.get_created_at() == EARLIER


def test_it_starts_unspent() -> None:
    code = a_backup_code()

    assert code.is_used() is False
    assert code.get_used_at() is None


def test_spending_records_when() -> None:
    code = a_backup_code()

    _ = code.use(NOW)

    assert code.is_used() is True
    assert code.get_used_at() == NOW


def test_spending_answers_the_code() -> None:
    code = a_backup_code()

    assert code.use(NOW) is code


def test_its_reading_names_neither_the_hash_nor_the_user() -> None:
    reading = repr(a_backup_code(user_identifier="grace", code_hash="secret-hash"))

    assert reading == "BackupCode(realm='default', used=False)"
