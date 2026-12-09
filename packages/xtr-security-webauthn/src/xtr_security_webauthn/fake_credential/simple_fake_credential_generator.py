"""Decoy credentials stable per username, and recognised by the server from the id alone."""

from __future__ import annotations

import hmac
from typing import Final, final, override

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor

from .fake_credential_generator_interface import FakeCredentialGeneratorInterface

__all__ = ["SimpleFakeCredentialGenerator"]

_COUNTS: Final = (1,) * 8 + (2,) * 6 + (3,) * 3 + (4,) * 2 + (5,)
"""How many decoys a username gets, by its draw: 1 to 5, weighted 8, 6, 3, 2 and 1."""

_LENGTHS: Final = (16, 20, 32, 64)
"""The credential-id lengths platform, synced and roaming authenticators use."""

_ROAMING_LENGTH: Final = 64
"""The one length only a roaming security key uses."""

_SHORT: Final = 20
"""The longest id whose nonce is 8 bytes; a longer one's is 16."""

_MIN_SECRET_LENGTH: Final = 32
"""The fewest bytes a secret may have."""

_COUNT_LABEL: Final = b"webauthn_decoy|v1|count|"
_ID_LABEL: Final = b"webauthn_decoy|v1|id|"
_TAG_LABEL: Final = b"webauthn_decoy|v1|tag|"


@final
class SimpleFakeCredentialGenerator(FakeCredentialGeneratorInterface):
    """Derives each username's decoys from a secret, each id carrying a tag only it could make.

    The layout, where ``k`` is the first secret, ``u`` the username in UTF-8,
    ``||`` concatenation, and every HMAC input labelled:

    - the count: ``c = HMAC-SHA256(k, "webauthn_decoy|v1|count|" || u)``; its
      first two bytes, big-endian, modulo 20 pick 1, 2, 3, 4 or 5 decoys with
      weights 8, 6, 3, 2, 1 — most accounts hold one or two passkeys, a few up
      to five;
    - decoy ``i`` (from 0, in ASCII decimal):
      ``s = HMAC-SHA256(k, "webauthn_decoy|v1|id|" || u || "|" || i)``; its
      length ``L = (16, 20, 32, 64)[s[31] mod 4]``; its nonce the first
      ``m`` bytes of ``s``, ``m = 8`` when ``L <= 20``, else 16; its tag
      ``HMAC-SHA512(k, "webauthn_decoy|v1|tag|" || L || "|" || nonce)`` cut to
      ``L - m`` bytes (``L`` in ASCII decimal); the id is nonce then tag;
    - the transports follow the length: ``internal`` and ``hybrid`` for 16,
      20 or 32 bytes (platform and synced passkeys), ``usb`` and ``nfc`` for
      64 (roaming security keys).

    An id is a decoy when its tag, recomputed from its length and nonce under
    any configured secret, matches; a random id passes with a chance of 2^-64
    at most. The first secret makes decoys and every one recognises them, so a
    rotation puts the new secret first and keeps the previous ones after it:
    dropping one lets anyone holding a decoy it made post it and be told the
    server does not hold it. A rotation also changes every username's decoys
    while real ids stay, so whoever sampled a username before and after learns
    it holds no passkey: rotate on exposure only.
    """

    __slots__ = ("_secrets",)

    def __init__(self, secret: str | tuple[str, ...] | None) -> None:
        """Make decoys from ``secret``, never generated here.

        Args:
            secret: The secret decoys are made with, or several — the first
                makes them, every one recognises them; ``None`` for none,
                which leaves nothing a decoy. Checked when a decoy is first
                made, so a deployment that makes none never needs one.
        """
        configured = () if not secret else (secret,) if isinstance(secret, str) else secret
        self._secrets: tuple[bytes, ...] = tuple(text.encode() for text in configured)

    @override
    def generate(self, normalised_username: str) -> tuple[PublicKeyCredentialDescriptor, ...]:
        """Return the decoys of ``normalised_username``, the same ones every time.

        Raises:
            InvalidConfigurationError: When no secret is configured, or one is
                shorter than 32 bytes.
        """
        key = self._first_secret()
        user = normalised_username.encode()
        counted = hmac.digest(key, _COUNT_LABEL + user, "sha256")
        count = _COUNTS[int.from_bytes(counted[:2], "big") % len(_COUNTS)]
        return tuple(_decoy(key, user, index) for index in range(count))

    @override
    def check_secret(self) -> None:
        """Refuse when no usable secret is configured, making no decoy."""
        _ = self._first_secret()

    @override
    def is_fake(self, credential_id: bytes) -> bool:
        """Tell whether ``credential_id`` is a decoy of any configured secret.

        Every secret is tried, whatever an earlier one answered, and each tag
        compared in constant time.
        """
        length = len(credential_id)
        if length not in _LENGTHS:
            return False
        nonce_length = _nonce_length(length)
        nonce, tag = credential_id[:nonce_length], credential_id[nonce_length:]
        recognised = False
        for key in self._secrets:
            recognised |= hmac.compare_digest(_tag(key, length, nonce), tag)
        return recognised

    def _first_secret(self) -> bytes:
        """Return the secret decoys are made with, every configured one checked.

        Raises:
            InvalidConfigurationError: When none is configured, or one is
                shorter than 32 bytes.
        """
        if not self._secrets:
            raise InvalidConfigurationError(
                'The setting "fake_credentials_secret" is not configured, and a username-first '
                "sign-in offers decoys for a username holding no passkey; set it to a secret of "
                "32 bytes at least, kept like a password."
            )
        if any(len(key) < _MIN_SECRET_LENGTH for key in self._secrets):
            raise InvalidConfigurationError(
                'The setting "fake_credentials_secret" holds a secret under 32 bytes; each one '
                "has 32 bytes at least."
            )
        return self._secrets[0]


def _decoy(key: bytes, user: bytes, index: int) -> PublicKeyCredentialDescriptor:
    """Return decoy ``index`` of the username ``user``, made under ``key``."""
    seed = hmac.digest(key, _ID_LABEL + user + b"|" + str(index).encode(), "sha256")
    length = _LENGTHS[seed[31] % len(_LENGTHS)]
    nonce = seed[: _nonce_length(length)]
    transports = (
        (AuthenticatorTransport.USB, AuthenticatorTransport.NFC)
        if length == _ROAMING_LENGTH
        else (AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID)
    )
    return PublicKeyCredentialDescriptor(id=nonce + _tag(key, length, nonce), transports=transports)


def _nonce_length(length: int) -> int:
    """Return how many leading bytes of an id of ``length`` bytes are its nonce."""
    return 8 if length <= _SHORT else 16


def _tag(key: bytes, length: int, nonce: bytes) -> bytes:
    """Return the tag an id of ``length`` bytes carries after ``nonce``, under ``key``."""
    tagged = hmac.digest(key, _TAG_LABEL + str(length).encode() + b"|" + nonce, "sha512")
    return tagged[: length - len(nonce)]
