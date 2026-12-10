"""The kind of factor each authentication method proves, and when a sign-in proved several."""

from __future__ import annotations

from typing import cast

import pytest

from xtr_security_openid_connect_server._authentication_method_kinds import (
    FACTOR_KINDS,
    INHERENCE,
    KNOWLEDGE,
    POSSESSION,
    proves_several_factors,
)


@pytest.mark.parametrize(
    ("method", "kind"),
    [
        ("pwd", KNOWLEDGE),
        ("pin", KNOWLEDGE),
        ("kba", KNOWLEDGE),
        ("otp", POSSESSION),
        ("hwk", POSSESSION),
        ("swk", POSSESSION),
        ("sms", POSSESSION),
        ("tel", POSSESSION),
        ("sc", POSSESSION),
        ("pop", POSSESSION),
        ("fpt", INHERENCE),
        ("face", INHERENCE),
        ("iris", INHERENCE),
        ("retina", INHERENCE),
        ("vbm", INHERENCE),
    ],
)
def test_each_method_proving_a_factor_names_its_kind(method: str, kind: str) -> None:
    assert FACTOR_KINDS[method] == kind


@pytest.mark.parametrize("method", ["geo", "mca", "rba", "user", "wia", "mfa", "*"])
def test_a_method_proving_no_factor_of_its_own_has_no_kind(method: str) -> None:
    assert method not in FACTOR_KINDS


def test_the_kinds_cannot_be_changed() -> None:
    with pytest.raises(TypeError):
        cast("dict[str, str]", FACTOR_KINDS)["pwd"] = POSSESSION


def test_factors_of_two_kinds_are_several() -> None:
    assert proves_several_factors(["pwd", "otp"]) is True


def test_factors_of_three_kinds_are_several() -> None:
    assert proves_several_factors(["pin", "sc", "fpt"]) is True


def test_two_methods_of_one_kind_are_one_factor() -> None:
    assert proves_several_factors(["hwk", "otp"]) is False


def test_a_key_proven_beside_a_one_time_password_is_one_factor() -> None:
    assert proves_several_factors(["pop", "otp"]) is False


def test_a_key_proven_beside_a_password_is_two_factors() -> None:
    assert proves_several_factors(["pop", "pwd"]) is True


def test_methods_proving_no_factor_count_for_none() -> None:
    assert proves_several_factors(["pwd", "geo", "user", "rba"]) is False


def test_a_method_stating_several_factors_is_taken_at_its_word() -> None:
    assert proves_several_factors(["hwk", "mfa"]) is True


def test_no_method_is_no_factor() -> None:
    assert proves_several_factors([]) is False
