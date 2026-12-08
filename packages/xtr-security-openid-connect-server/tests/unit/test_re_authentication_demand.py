"""A fresh sign-in the client demanded, as the request returning from it carries it."""

from __future__ import annotations

import xtr_security_openid_connect_server
from xtr_security_openid_connect_server.re_authentication_demand import ReAuthenticationDemand


def test_a_request_returning_from_no_demanded_sign_in_carries_none() -> None:
    assert ReAuthenticationDemand().get_asked_at() is None


def test_the_moment_the_demand_was_made_is_carried() -> None:
    demand = ReAuthenticationDemand()

    demand.set_asked_at(1_700_000_000)

    assert demand.get_asked_at() == 1_700_000_000


def test_it_is_public_from_the_package() -> None:
    assert xtr_security_openid_connect_server.ReAuthenticationDemand is ReAuthenticationDemand
