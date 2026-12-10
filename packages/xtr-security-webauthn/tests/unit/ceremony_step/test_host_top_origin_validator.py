"""One top-level origin a ceremony may run embedded in."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.ceremony_step.host_top_origin_validator import HostTopOriginValidator
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_the_top_origin_it_was_given_is_accepted() -> None:
    HostTopOriginValidator("https://top.test").validate("https://top.test")


@pytest.mark.parametrize(
    "top_origin", ["https://evil.test", "http://top.test", "https://top.test:8443", ""]
)
def test_any_other_is_refused(top_origin: str) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        HostTopOriginValidator("https://top.test").validate(top_origin)
