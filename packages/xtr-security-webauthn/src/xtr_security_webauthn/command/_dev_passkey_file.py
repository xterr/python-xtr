"""The files the dev commands keep a virtual authenticator's passkeys in.

One file per passkey, under ``var/dev/passkeys`` in the project, named
``<user>-<credential id, hex>.json``, readable by its owner alone: it holds the
passkey's private key, PEM, beside what an authenticator keeps of it — the
credential id, the user handle, the RP id, the realm and the counter.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_security_http.util import base64url

from xtr_security_webauthn._json_reading import (
    json_object,
    required_bytes,
    required_integer,
    required_text,
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

if TYPE_CHECKING:
    from pathlib import Path

__all__ = [
    "DevPasskey",
    "dev_passkeys_dir",
    "dev_passkeys_of",
    "rewrite_dev_passkey",
    "write_dev_passkey",
]

_OWNER_ONLY: Final = 0o600
"""A key file is read and written by its owner alone."""

_WHERE: Final = "A dev passkey file"


@final
@dataclass(frozen=True, slots=True, kw_only=True, repr=False)
class DevPasskey:
    """A passkey the dev commands' virtual authenticator holds.

    Attributes:
        private_key: The credential's private key, PKCS #8 PEM; never shown.
        credential_id: The credential id.
        user_handle: The handle of the user it signs in.
        rp_id: The relying party id it was made for.
        realm: The realm it signs in to.
        sign_count: The counter of its last signature.
    """

    private_key: str
    credential_id: bytes
    user_handle: bytes
    rp_id: str
    realm: str
    sign_count: int

    @override
    def __repr__(self) -> str:
        """Name the passkey by its credential id, its private key left out."""
        return f"DevPasskey(credential_id={self.credential_id.hex()!r}, realm={self.realm!r})"


def dev_passkeys_dir(project_dir: Path) -> Path:
    """Return the directory a project's dev passkeys are kept in."""
    return project_dir / "var" / "dev" / "passkeys"


def write_dev_passkey(directory: Path, user: str, passkey: DevPasskey) -> Path:
    """Write ``passkey`` of ``user`` to a new file in ``directory``; return its path.

    The file is made readable by its owner alone, and never replaces another.
    """
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / f"{user}-{passkey.credential_id.hex()}.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _OWNER_ONLY)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        _ = file.write(_document(passkey))
    return path


def rewrite_dev_passkey(path: Path, passkey: DevPasskey) -> None:
    """Write ``passkey`` over its file at ``path``, which stays readable by its owner alone."""
    descriptor = os.open(path, os.O_WRONLY | os.O_TRUNC)
    os.fchmod(descriptor, _OWNER_ONLY)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        _ = file.write(_document(passkey))


def dev_passkeys_of(directory: Path, user: str, realm: str) -> list[tuple[Path, DevPasskey]]:
    """Return every passkey of ``user`` in ``realm`` kept in ``directory``, with its file.

    Raises:
        InvalidDataError: When a file of the user's does not hold a passkey.
    """
    if not directory.is_dir():
        return []
    found: list[tuple[Path, DevPasskey]] = []
    for path in sorted(directory.glob("*.json")):
        if not path.name.startswith(f"{user}-"):
            continue
        passkey = _read(path)
        # A file of "ada-x" starts with "ada-" too: the name must be exactly this user's.
        if path.name == f"{user}-{passkey.credential_id.hex()}.json" and passkey.realm == realm:
            found.append((path, passkey))
    return found


def _document(passkey: DevPasskey) -> str:
    """Return the JSON a passkey's file holds."""
    return json.dumps(
        {
            "private_key": passkey.private_key,
            "credential_id": passkey.credential_id.hex(),
            "user_handle": base64url(passkey.user_handle),
            "rp_id": passkey.rp_id,
            "realm": passkey.realm,
            "sign_count": passkey.sign_count,
        },
        indent=2,
    )


def _read(path: Path) -> DevPasskey:
    """Return the passkey the file at ``path`` holds.

    Raises:
        InvalidDataError: When it holds none.
    """
    where = f"{_WHERE} ({path.name})"
    try:
        document = cast("object", json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, RecursionError) as error:
        raise InvalidDataError(f"{where} is not JSON.") from error
    members = json_object(document, where)
    try:
        credential_id = bytes.fromhex(required_text(members, "credential_id", where))
    except ValueError as error:
        raise InvalidDataError(f"{where}'s credential_id is not hex.") from error
    return DevPasskey(
        private_key=required_text(members, "private_key", where),
        credential_id=credential_id,
        user_handle=required_bytes(members, "user_handle", where),
        rp_id=required_text(members, "rp_id", where),
        realm=required_text(members, "realm", where),
        sign_count=required_integer(members, "sign_count", where),
    )
