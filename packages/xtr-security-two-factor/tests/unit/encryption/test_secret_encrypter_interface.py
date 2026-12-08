"""What encrypts a second factor's secret for storage, and reads it back."""

from __future__ import annotations

from tests.support.encryption import KEY
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.encryption.secret_encrypter_interface import (
    SecretEncrypterInterface,
)


def test_the_shipped_encrypter_answers_to_it() -> None:
    assert isinstance(AesGcmSecretEncrypter([KEY]), SecretEncrypterInterface)


def test_an_object_encrypting_nothing_does_not() -> None:
    assert not isinstance(object(), SecretEncrypterInterface)
