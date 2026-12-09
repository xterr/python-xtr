"""Options a ceremony issued, kept until its response comes back."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Final, Self, final

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._json_reading import (
    json_object,
    optional_object,
    required_bytes,
    required_text,
)
from xtr_security_webauthn._timeouts import (
    DEFAULT_TIMEOUT,
    MAX_TIMEOUT,
    MIN_TIMEOUT,
    is_allowed_timeout,
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["OptionsItem"]

_WHERE: Final = "a pending ceremony's options"
_USER: Final = "a pending ceremony's user"
_CREATION: Final = "creation"
_REQUEST: Final = "request"


@final
@dataclass(frozen=True, slots=True)
class OptionsItem:
    """The options a ceremony issued, the user and the firewall they belong to, and their end.

    Kept between the two requests of a ceremony — the one issuing the options
    and the one posting the browser's response — and found again by the
    challenge the response signed. It lives as long as the options give the
    browser: an item outlives no ceremony it could still finish, and how long
    one lives bounds what a replay against a restored session can reach.

    Written as plain JSON — the bytes base64url, the instants ISO 8601 — so a
    session or a cache keeps it whatever it serialises values with.

    Attributes:
        options: The options the browser was handed.
        scope: Which firewall and ceremony issued them:
            ``firewall:<name>:login`` or ``firewall:<name>:registration``.
        expires_at: When the ceremony ends, and the item with it.
        user_entity: The user they were issued for; ``None`` for a sign-in
            whose user is not known before the response names them.
    """

    options: PublicKeyCredentialCreationOptions | PublicKeyCredentialRequestOptions
    scope: str
    expires_at: datetime
    user_entity: UserEntityInterface | None = None

    @classmethod
    def issue(
        cls,
        options: PublicKeyCredentialCreationOptions | PublicKeyCredentialRequestOptions,
        scope: str,
        *,
        issued_at: datetime,
        user_entity: UserEntityInterface | None = None,
    ) -> Self:
        """Return the item of ``options``, issued at ``issued_at``, ending with their timeout.

        Options giving the browser no timeout live five minutes.

        Raises:
            InvalidDataError: When the options' timeout is under half a minute
                or over ten: the item must end, and soon enough.
        """
        timeout = options.timeout if options.timeout is not None else DEFAULT_TIMEOUT
        if not is_allowed_timeout(timeout):
            raise InvalidDataError(
                f"{_WHERE} live as long as their timeout, {MIN_TIMEOUT} to {MAX_TIMEOUT} "
                f"milliseconds; not {timeout}."
            )
        return cls(options, scope, issued_at + timedelta(milliseconds=timeout), user_entity)

    def is_expired(self, now: datetime) -> bool:
        """Tell whether the ceremony has ended at ``now``: from its end on, it has."""
        return now >= self.expires_at

    def to_json(self) -> dict[str, object]:
        """Return the item as plain JSON: the options as WebAuthn writes them."""
        creation = isinstance(self.options, PublicKeyCredentialCreationOptions)
        document: dict[str, object] = {
            "type": _CREATION if creation else _REQUEST,
            "options": self.options.to_json(),
            "scope": self.scope,
            "expiresAt": self.expires_at.isoformat(),
        }
        if self.user_entity is not None:
            document["userEntity"] = _user_to_json(self.user_entity)
        return document

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read an item :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When a member is missing, of the wrong type, or
                names a value WebAuthn does not have; when an instant is not
                one, or carries no time zone; or when the user carries the
                placeholder handle.
        """
        members = json_object(document, _WHERE)
        kind = required_text(members, "type", _WHERE)
        options: PublicKeyCredentialCreationOptions | PublicKeyCredentialRequestOptions
        if kind == _CREATION:
            options = PublicKeyCredentialCreationOptions.from_json(members.get("options"))
        elif kind == _REQUEST:
            options = PublicKeyCredentialRequestOptions.from_json(members.get("options"))
        else:
            raise InvalidDataError(f"{_WHERE} are of no ceremony named {kind!r}.")
        user = optional_object(members, "userEntity", _WHERE)
        return cls(
            options,
            required_text(members, "scope", _WHERE),
            _instant(required_text(members, "expiresAt", _WHERE), _WHERE),
            None if user is None else _user_from_json(user),
        )


def _user_to_json(user_entity: UserEntityInterface) -> dict[str, object]:
    """Return ``user_entity`` as plain JSON, its handle base64url."""
    return {
        "userHandle": base64url(user_entity.get_user_handle()),
        "realm": user_entity.get_realm(),
        "userIdentifier": user_entity.get_user_identifier(),
        "displayName": user_entity.get_display_name(),
        "createdAt": user_entity.get_created_at().isoformat(),
    }


def _user_from_json(members: Mapping[str, object]) -> UserEntityInterface:
    """Read a user :func:`_user_to_json` wrote, as the shipped entity.

    Raises:
        InvalidDataError: When a member is missing or of the wrong type, or the
            handle is the placeholder.
    """
    return UserEntity(
        required_bytes(members, "userHandle", _USER),
        required_text(members, "realm", _USER),
        required_text(members, "userIdentifier", _USER),
        display_name=required_text(members, "displayName", _USER),
        created_at=_instant(required_text(members, "createdAt", _USER), _USER),
    )


def _instant(text: str, where: str) -> datetime:
    """Return the instant ISO 8601 ``text`` names, which must carry its time zone.

    Raises:
        InvalidDataError: When ``text`` is no instant, or names no time zone.
    """
    try:
        instant = datetime.fromisoformat(text)
    except ValueError:
        raise InvalidDataError(f"{where} name {text!r}, which is no instant.") from None
    if instant.tzinfo is None:
        raise InvalidDataError(f"{where} name the instant {text!r} in no time zone.")
    return instant
