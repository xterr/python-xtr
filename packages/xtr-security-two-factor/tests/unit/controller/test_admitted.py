"""A request an enrolment action may act on, as the guard admitted it."""

from __future__ import annotations

from tests.support.sign_in import a_first_factor_token, a_user
from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.controller._admitted import Admitted


def test_it_keeps_who_acts_and_how_to_answer() -> None:
    user, token, firewall = a_user(), a_first_factor_token(), TwoFactorFirewall("main", "default")

    admitted = Admitted(user, token, firewall, as_json=True, session=None)

    assert (admitted.user, admitted.token, admitted.firewall) == (user, token, firewall)
    assert (admitted.as_json, admitted.session) == (True, None)
