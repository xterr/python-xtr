from __future__ import annotations

from xtr_gotenberg.stage import DecryptStage

_PLANTED = "planted-secret"
"""A password planted where nothing but Gotenberg may read it."""


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert DecryptStage().to_json() == {"op": "decrypt"}


def test_the_password_and_drop_signatures_are_sent() -> None:
    assert DecryptStage(password=_PLANTED, drop_signatures=True).to_json() == {
        "op": "decrypt",
        "password": _PLANTED,
        "dropSignatures": True,
    }


def test_the_password_stays_out_of_its_repr() -> None:
    assert _PLANTED not in repr(DecryptStage(password=_PLANTED))


def test_it_reads_no_file() -> None:
    assert DecryptStage().files() == ()
