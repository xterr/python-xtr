"""AES-256-GCM over the keys the application supplies, the first of them encrypting."""

from __future__ import annotations

import base64
import re
from typing import cast

import pytest

from tests.support.encryption import KEY, OTHER_KEY
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.exception import InvalidConfigurationError, SecretDecryptionError

#: What an authenticator app's secret looks like: 20 random bytes.
_SECRET = bytes.fromhex("3132333435363738393031323334353637383930")


def _raw(token: str) -> bytes:
    """Return the bytes a token stands for."""
    return base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))


def _text(raw: bytes) -> str:
    """Return ``raw`` as a token is written."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def test_a_secret_reads_back_as_it_was_encrypted() -> None:
    encrypter = AesGcmSecretEncrypter([KEY])

    assert encrypter.decrypt(encrypter.encrypt(_SECRET)) == _SECRET


def test_nothing_at_all_reads_back_as_nothing() -> None:
    encrypter = AesGcmSecretEncrypter([KEY])

    assert encrypter.decrypt(encrypter.encrypt(b"")) == b""


def test_the_token_is_unpadded_base64url_text() -> None:
    token = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    assert re.fullmatch(r"[A-Za-z0-9_-]+", token) is not None


def test_the_token_says_nothing_of_the_secret() -> None:
    token = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    assert _SECRET not in _raw(token)


def test_the_same_secret_encrypts_differently_every_time() -> None:
    encrypter = AesGcmSecretEncrypter([KEY])

    assert encrypter.encrypt(_SECRET) != encrypter.encrypt(_SECRET)


def test_the_token_starts_with_the_version_of_its_format() -> None:
    assert _raw(AesGcmSecretEncrypter([KEY]).encrypt(_SECRET))[0] == 1


def test_the_token_names_the_key_it_was_written_under() -> None:
    under_key = _raw(AesGcmSecretEncrypter([KEY]).encrypt(_SECRET))
    again = _raw(AesGcmSecretEncrypter([KEY, OTHER_KEY]).encrypt(_SECRET))
    under_other = _raw(AesGcmSecretEncrypter([OTHER_KEY]).encrypt(_SECRET))

    assert under_key[1:5] == again[1:5]
    assert under_key[1:5] != under_other[1:5]


def test_the_first_key_encrypts() -> None:
    token = AesGcmSecretEncrypter([OTHER_KEY, KEY]).encrypt(_SECRET)

    assert AesGcmSecretEncrypter([OTHER_KEY]).decrypt(token) == _SECRET


def test_a_key_replaced_still_reads_what_it_wrote() -> None:
    written = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    assert AesGcmSecretEncrypter([OTHER_KEY, KEY]).decrypt(written) == _SECRET


def test_a_secret_written_under_a_key_no_longer_held_is_refused_naming_the_setting() -> None:
    written = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    with pytest.raises(SecretDecryptionError, match='"encryption_keys" no longer holds'):
        _ = AesGcmSecretEncrypter([OTHER_KEY]).decrypt(written)


def test_an_altered_secret_is_refused() -> None:
    raw = bytearray(_raw(AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)))
    raw[-1] ^= 0x01

    with pytest.raises(SecretDecryptionError, match="altered"):
        _ = AesGcmSecretEncrypter([KEY]).decrypt(_text(bytes(raw)))


def test_a_secret_whose_header_names_another_held_key_is_refused() -> None:
    raw = _raw(AesGcmSecretEncrypter([KEY]).encrypt(_SECRET))
    other = _raw(AesGcmSecretEncrypter([OTHER_KEY]).encrypt(_SECRET))
    forged = raw[:1] + other[1:5] + raw[5:]

    with pytest.raises(SecretDecryptionError, match="altered"):
        _ = AesGcmSecretEncrypter([KEY, OTHER_KEY]).decrypt(_text(forged))


def test_a_secret_in_a_format_it_does_not_read_is_refused() -> None:
    raw = _raw(AesGcmSecretEncrypter([KEY]).encrypt(_SECRET))

    with pytest.raises(SecretDecryptionError, match="format it does not read"):
        _ = AesGcmSecretEncrypter([KEY]).decrypt(_text(b"\x02" + raw[1:]))


def test_a_secret_cut_short_is_refused() -> None:
    token = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    with pytest.raises(SecretDecryptionError, match="cut short"):
        _ = AesGcmSecretEncrypter([KEY]).decrypt(token[:20])


def test_text_that_is_no_base64url_is_refused() -> None:
    with pytest.raises(SecretDecryptionError, match="not one this encrypter wrote"):
        _ = AesGcmSecretEncrypter([KEY]).decrypt("not a token!")


def test_text_of_a_length_base64url_never_has_is_refused() -> None:
    with pytest.raises(SecretDecryptionError, match="not one this encrypter wrote"):
        _ = AesGcmSecretEncrypter([KEY]).decrypt("A")


def test_a_refusal_never_quotes_the_stored_text() -> None:
    token = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    with pytest.raises(SecretDecryptionError) as refused:
        _ = AesGcmSecretEncrypter([OTHER_KEY]).decrypt(token)

    assert token not in str(refused.value)


def test_no_key_at_all_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"encryption_keys" is not configured'):
        _ = AesGcmSecretEncrypter([])


def test_one_string_for_every_key_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="takes a tuple of keys"):
        _ = AesGcmSecretEncrypter(KEY)


def test_a_key_that_is_no_base64url_is_refused_by_its_place_never_quoted() -> None:
    with pytest.raises(InvalidConfigurationError, match="position 1") as refused:
        _ = AesGcmSecretEncrypter([KEY, "not base64url!"])

    assert "not base64url!" not in str(refused.value)


def test_a_key_of_another_length_is_refused_naming_its_length() -> None:
    short = base64.urlsafe_b64encode(bytes(16)).decode("ascii")

    with pytest.raises(InvalidConfigurationError, match="decodes to 16 bytes"):
        _ = AesGcmSecretEncrypter([short])


def test_a_key_of_a_length_base64url_never_has_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="position 0"):
        _ = AesGcmSecretEncrypter(["A"])


def test_a_key_that_is_no_text_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="position 0"):
        _ = AesGcmSecretEncrypter([cast("str", cast("object", bytes(32)))])


def test_a_padded_key_is_read_as_the_same_key() -> None:
    padded = base64.urlsafe_b64encode(bytes(range(32))).decode("ascii")
    written = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET)

    assert padded.endswith("=")
    assert AesGcmSecretEncrypter([padded]).decrypt(written) == _SECRET


def test_its_reading_says_how_many_keys_it_holds_never_which() -> None:
    reading = repr(AesGcmSecretEncrypter([KEY, OTHER_KEY]))

    assert reading == "AesGcmSecretEncrypter(keys=2)"


def test_a_secret_bound_to_what_it_belongs_to_reads_back_with_it() -> None:
    encrypter = AesGcmSecretEncrypter([KEY])

    written = encrypter.encrypt(_SECRET, associated_data=b"totp-1")

    assert encrypter.decrypt(written, associated_data=b"totp-1") == _SECRET


@pytest.mark.parametrize("associated_data", [b"", b"totp-2"])
def test_a_secret_bound_to_what_it_belongs_to_reads_back_with_nothing_else(
    associated_data: bytes,
) -> None:
    encrypter = AesGcmSecretEncrypter([KEY])
    written = encrypter.encrypt(_SECRET, associated_data=b"totp-1")

    with pytest.raises(SecretDecryptionError, match="altered"):
        _ = encrypter.decrypt(written, associated_data=associated_data)


def test_what_a_secret_is_bound_to_is_never_written_with_it() -> None:
    written = AesGcmSecretEncrypter([KEY]).encrypt(_SECRET, associated_data=b"totp-1")

    assert b"totp-1" not in _raw(written)
