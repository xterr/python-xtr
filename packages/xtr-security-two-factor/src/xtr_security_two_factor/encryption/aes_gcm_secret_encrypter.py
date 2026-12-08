"""AES-256-GCM over the keys the application supplies, the first of them encrypting."""

from __future__ import annotations

import base64
import binascii
import hmac
import re
import secrets
from dataclasses import dataclass
from hashlib import sha256
from typing import TYPE_CHECKING, Final, final, override

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.exception.secret_decryption_error import SecretDecryptionError

from .secret_encrypter_interface import SecretEncrypterInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["AesGcmSecretEncrypter"]

_VERSION: Final = 1
"""The format this encrypter writes, carried first so a later one can tell them apart."""

_KEY_LENGTH: Final = 32
"""How many bytes a key is: AES-256 takes 32."""

_KEY_ID_LENGTH: Final = 4
"""How many bytes of a key's identifier a token carries: enough to tell a handful apart."""

_NONCE_LENGTH: Final = 12
"""How many random bytes each encryption is made unique with: GCM's own nonce size."""

_TAG_LENGTH: Final = 16
"""How many bytes the authentication tag GCM appends takes."""

_HEADER_LENGTH: Final = 1 + _KEY_ID_LENGTH
"""The version and the key's identifier: authenticated with the secret, never encrypted."""

_KEY_ID_LABEL: Final = b"xtr-security-two-factor secret key identifier"
"""What a key's identifier is derived from, keyed with the key: it tells nothing of the key."""

_BASE64URL: Final = re.compile(r"[A-Za-z0-9_-]+={0,2}")
"""Base64url as RFC 4648 section 5 writes it, padding optional."""

_SETTING: Final = "encryption_keys"
"""The setting the keys are configured under, named by every refusal of them."""


@final
@dataclass(frozen=True, slots=True)
class _Key:
    """One key, ready to use: the identifier a token names it by, and its cipher."""

    identifier: bytes
    cipher: AESGCM


@final
class AesGcmSecretEncrypter(SecretEncrypterInterface):
    """Encrypts a secret with AES-256-GCM under the first key; decrypts under any.

    A token is the base64url, unpadded, of a version byte, the identifier of
    the key that wrote it, a nonce drawn at random for this encryption alone,
    and the ciphertext with its authentication tag. The version and the key's
    identifier are authenticated with the secret, so a token whose header was
    changed is refused like one whose ciphertext was; so is whatever the caller
    binds the secret to, which the token never carries.

    Keys are replaced without re-encrypting anything: put the new key first,
    keep the old ones after it, and every token reads back under the key it
    names while every new one is written under the first. A key's identifier
    is derived from the key itself — keyed with it, so it tells nothing of
    the key — never from its place in the list, which changes as keys come and
    go.

    A random nonce of 96 bits is safe for far more encryptions under one key
    than secrets a deployment enrols: each enrolment encrypts one.

    The keys are the application's to supply and are never generated: a key
    nobody chose would be one nobody keeps, and every secret written under it
    would be lost with the process that drew it.
    """

    __slots__ = ("_keys",)

    def __init__(self, keys: Sequence[str]) -> None:
        """Encrypt under the first of ``keys``, and decrypt under any of them.

        Args:
            keys: Each the base64url of 32 random bytes, padding optional — the
                one to encrypt with first, the ones it replaced after it.

        Raises:
            InvalidConfigurationError: When no key is given, or one is not the
                base64url of 32 bytes. The error names the setting and the
                key's place in it, never the key.
        """
        if isinstance(keys, str):
            raise InvalidConfigurationError(
                f'The setting "{_SETTING}" takes a tuple of keys, not one string: write '
                'encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),).',
            )
        if not keys:
            raise InvalidConfigurationError(
                f'The setting "{_SETTING}" is not configured, so a second factor\'s secret cannot '
                "be encrypted for storage. Supply the key as a tuple — "
                'encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),) — the base64url of 32 random '
                "bytes, which secrets.token_urlsafe(32) writes; it is never generated.",
            )
        self._keys: tuple[_Key, ...] = tuple(
            _key(_decoded(key, position)) for position, key in enumerate(keys)
        )

    @override
    def __repr__(self) -> str:
        """Say how many keys are held, never which."""
        return f"{type(self).__name__}(keys={len(self._keys)})"

    @override
    def encrypt(self, plaintext: bytes, *, associated_data: bytes = b"") -> str:
        """Return ``plaintext`` encrypted under the first key, as base64url text."""
        key = self._keys[0]
        header = bytes((_VERSION,)) + key.identifier
        nonce = secrets.token_bytes(_NONCE_LENGTH)
        sealed = key.cipher.encrypt(nonce, plaintext, header + associated_data)

        return base64.urlsafe_b64encode(header + nonce + sealed).rstrip(b"=").decode("ascii")

    @override
    def decrypt(self, token: str, *, associated_data: bytes = b"") -> bytes:
        """Return the secret ``token`` was encrypted from, under the key it names.

        Raises:
            SecretDecryptionError: When ``token`` is not text this encrypter
                wrote, names a key no longer held, or does not decrypt under
                the one it names — it was altered, or bound to something other
                than ``associated_data``.
        """
        raw = _token_bytes(token)
        if len(raw) < _HEADER_LENGTH + _NONCE_LENGTH + _TAG_LENGTH or raw[0] != _VERSION:
            raise SecretDecryptionError(
                "The stored secret is not one this encrypter wrote: it is cut short, or written "
                "in a format it does not read.",
            )
        header = raw[:_HEADER_LENGTH]
        nonce = raw[_HEADER_LENGTH : _HEADER_LENGTH + _NONCE_LENGTH]
        sealed = raw[_HEADER_LENGTH + _NONCE_LENGTH :]
        named = [key for key in self._keys if hmac.compare_digest(key.identifier, header[1:])]
        if not named:
            raise SecretDecryptionError(
                f'The stored secret was encrypted under a key "{_SETTING}" no longer holds; keep '
                "the key it replaced after the new one until every secret is written again.",
            )
        for key in named:
            try:
                return key.cipher.decrypt(nonce, sealed, header + associated_data)
            except InvalidTag:
                continue
        raise SecretDecryptionError(
            "The stored secret does not decrypt under the key it names: it was altered, or "
            "copied from another record.",
        )


def _decoded(key: str, position: int) -> bytes:
    """Read ``key`` as the base64url of the 32 bytes the cipher takes.

    The alphabet is checked before decoding, because a lenient decoder drops
    characters it does not know and would turn a key minted by the wrong
    encoder into a different, silently weaker one.

    Raises:
        InvalidConfigurationError: When ``key`` is not base64url, or decodes to
            another number of bytes. The key itself is never quoted.
    """
    if not isinstance(key, str) or _BASE64URL.fullmatch(key) is None:  # pyright: ignore[reportUnnecessaryIsInstance] -- the keys come from configuration, which nothing type-checks
        raise InvalidConfigurationError(
            f'The key at position {position} of the setting "{_SETTING}" is not base64url; mint '
            "it as the base64url of 32 random bytes, which secrets.token_urlsafe(32) writes.",
        )
    padded = key + "=" * (-len(key) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    except (binascii.Error, ValueError) as error:
        raise InvalidConfigurationError(
            f'The key at position {position} of the setting "{_SETTING}" is not base64url.',
        ) from error
    if len(raw) != _KEY_LENGTH:
        raise InvalidConfigurationError(
            f'The key at position {position} of the setting "{_SETTING}" decodes to {len(raw)} '
            f"bytes; AES-256 takes {_KEY_LENGTH}.",
        )

    return raw


def _key(material: bytes) -> _Key:
    """Return the key ``material`` is, with the identifier a token names it by."""
    identifier = hmac.new(material, _KEY_ID_LABEL, sha256).digest()[:_KEY_ID_LENGTH]

    return _Key(identifier, AESGCM(material))


def _token_bytes(token: str) -> bytes:
    """Return the bytes ``token`` stands for.

    Raises:
        SecretDecryptionError: When ``token`` is not base64url at all.
    """
    if _BASE64URL.fullmatch(token) is None:
        raise SecretDecryptionError("The stored secret is not one this encrypter wrote.")
    padded = token + "=" * (-len(token) % 4)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except (binascii.Error, ValueError) as error:
        raise SecretDecryptionError("The stored secret is not one this encrypter wrote.") from error
