"""Every origin a ceremony may run on lies under the relying party id."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.bundle._origins import refuse_origins_outside
from xtr_security_webauthn.exception import InvalidConfigurationError


def test_the_relying_party_itself_and_no_origin_at_all_pass() -> None:
    refuse_origins_outside("example.com", (), allow_subdomains=False)
    refuse_origins_outside("example.com", ("https://example.com:8443",), allow_subdomains=False)


def test_a_subdomain_passes_only_when_allowed() -> None:
    refuse_origins_outside("example.com", ("https://a.b.example.com",), allow_subdomains=True)

    with pytest.raises(InvalidConfigurationError, match="allow_subdomains=True"):
        refuse_origins_outside("example.com", ("https://a.example.com",), allow_subdomains=False)


def test_a_name_merely_ending_like_the_relying_party_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="evilexample"):
        refuse_origins_outside("example.com", ("https://evilexample.com",), allow_subdomains=True)
