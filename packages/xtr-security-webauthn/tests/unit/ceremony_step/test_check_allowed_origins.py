"""The ceremony ran on an origin the configuration allows, and on no other."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_context,
    creation_options,
    record_of,
    request_context,
    request_options,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_allowed_origins import CheckAllowedOrigins
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def _registration(
    origin: str, *, allowed_origins: tuple[str, ...] = (), allow_subdomains: bool = False
) -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, origin=origin)
    context = creation_context(
        document, allowed_origins=allowed_origins, allow_subdomains=allow_subdomains
    )
    CheckAllowedOrigins().process(context)


def test_with_none_configured_the_rp_id_over_https_is_allowed() -> None:
    _registration("https://testserver")


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.test",
        "http://testserver",
        "https://testserver:8443",
        "https://login.testserver",
        "https://testserver.evil.test",
        "not an origin",
    ],
)
def test_with_none_configured_any_other_origin_is_refused(origin: str) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _registration(origin)


def test_a_configured_origin_is_allowed() -> None:
    _registration("https://app.testserver", allowed_origins=("https://app.testserver",))


def test_once_origins_are_configured_the_rp_id_alone_is_not() -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _registration("https://testserver", allowed_origins=("https://app.testserver",))


def test_a_subdomain_passes_only_when_subdomains_are_allowed() -> None:
    allowed = ("https://testserver",)

    _registration("https://login.testserver", allowed_origins=allowed, allow_subdomains=True)
    with pytest.raises(AuthenticatorResponseVerificationError):
        _registration("https://login.testserver", allowed_origins=allowed)


@pytest.mark.parametrize("origin", ["http://login.testserver", "https://login.testserver:8443"])
def test_a_subdomain_on_another_scheme_or_port_is_refused(origin: str) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _registration(origin, allowed_origins=("https://testserver",), allow_subdomains=True)


def test_a_localhost_rp_id_allows_plain_http_on_any_port() -> None:
    authenticator = VirtualAuthenticator(rp_id="localhost")
    options = creation_options(rp_id="localhost")

    for origin in ("http://localhost:8000", "http://localhost", "https://localhost"):
        document, _ = authenticator.create(CHALLENGE, USER_HANDLE, origin=origin)
        CheckAllowedOrigins().process(creation_context(document, options))


def test_plain_http_elsewhere_than_localhost_is_refused_even_for_a_localhost_rp_id() -> None:
    document, _ = VirtualAuthenticator(rp_id="localhost").create(
        CHALLENGE, USER_HANDLE, origin="http://127.0.0.1:8000"
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckAllowedOrigins().process(
            creation_context(document, creation_options(rp_id="localhost"))
        )


def test_a_sign_in_without_an_rp_id_or_an_origin_configured_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(
        authenticator.get(credential, CHALLENGE), record_of(credential), request_options(rp_id=None)
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckAllowedOrigins().process(context)
