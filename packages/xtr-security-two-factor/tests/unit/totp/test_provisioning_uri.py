"""Writing the ``otpauth://`` URI an authenticator app is enrolled with."""

from __future__ import annotations

import pytest

from tests.support.totp import SECRET
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.totp.provisioning_uri import provisioning_uri
from xtr_security_two_factor.totp.totp_configuration import TotpConfiguration

#: RFC 6238's SHA-1 seed in base32, unpadded.
_SECRET_BASE32 = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


def test_the_secret_travels_in_base32_with_no_padding() -> None:
    uri = provisioning_uri(TotpConfiguration(SECRET), "ada")

    assert uri == f"otpauth://totp/ada?secret={_SECRET_BASE32}"


def test_a_secret_whose_base32_is_padded_travels_unpadded() -> None:
    uri = provisioning_uri(TotpConfiguration(bytes(16)), "ada")

    assert uri == "otpauth://totp/ada?secret=AAAAAAAAAAAAAAAAAAAAAAAAAA"


def test_the_issuer_leads_the_label_and_is_repeated_in_the_query() -> None:
    uri = provisioning_uri(TotpConfiguration(SECRET), "ada@example.com", issuer="Shop")

    assert uri == f"otpauth://totp/Shop:ada@example.com?secret={_SECRET_BASE32}&issuer=Shop"


def test_spaces_and_reserved_characters_are_percent_encoded() -> None:
    uri = provisioning_uri(TotpConfiguration(SECRET), "ada lovelace", issuer="Acme & Co/EU")

    assert uri == (
        "otpauth://totp/Acme%20%26%20Co%2FEU:ada%20lovelace"
        f"?secret={_SECRET_BASE32}&issuer=Acme%20%26%20Co%2FEU"
    )


def test_a_server_name_follows_the_account() -> None:
    uri = provisioning_uri(
        TotpConfiguration(SECRET),
        "ada",
        issuer="Shop",
        server_name="shop.example",
    )

    assert uri.startswith("otpauth://totp/Shop:ada@shop.example?")


def test_the_default_shape_is_left_out() -> None:
    uri = provisioning_uri(TotpConfiguration(SECRET), "ada", issuer="Shop")

    assert "algorithm=" not in uri
    assert "digits=" not in uri
    assert "period=" not in uri


def test_a_shape_other_than_the_default_is_written() -> None:
    configuration = TotpConfiguration(SECRET, "sha512", digits=8, period=60)

    uri = provisioning_uri(configuration, "ada")

    assert uri.endswith("&algorithm=SHA512&digits=8&period=60")


def test_only_what_differs_from_the_default_is_written() -> None:
    uri = provisioning_uri(TotpConfiguration(SECRET, digits=8), "ada")

    assert uri == f"otpauth://totp/ada?secret={_SECRET_BASE32}&digits=8"


def test_an_empty_account_name_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="non-empty account name"):
        _ = provisioning_uri(TotpConfiguration(SECRET), "")


@pytest.mark.parametrize(
    ("account_name", "issuer"),
    [("ada:admin", None), ("ada", "Shop:EU")],
)
def test_a_colon_in_the_label_is_refused(account_name: str, issuer: str | None) -> None:
    with pytest.raises(InvalidArgumentError, match="no colon"):
        _ = provisioning_uri(TotpConfiguration(SECRET), account_name, issuer=issuer)
