"""``webauthn:dev:assert``: answer a sign-in's options as a virtual authenticator, in ``dev``."""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Final, cast, final

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_dependency_injection import (
    KernelInterface,  # noqa: TC002 -- the container hydrates this constructor at runtime
)
from xtr_security_http.util import base64url

from xtr_security_webauthn._json_reading import (
    PUBLIC_KEY,
    json_array,
    json_object,
    required_bytes,
    required_text,
)
from xtr_security_webauthn.bundle.webauthn_config import (
    WebauthnConfig,  # noqa: TC001 -- the container hydrates this constructor at runtime
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

from ._dev_only import dev_refusal
from ._dev_passkey_file import DevPasskey, dev_passkeys_dir, dev_passkeys_of, rewrite_dev_passkey
from ._registry import WEBAUTHN_COMMANDS

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["WebauthnDevAssertCommand"]

_STANDARD_INPUT: Final = "-"
"""The ``--options`` value naming standard input."""

_USER_PRESENT: Final = 0x01
"""The flag telling the user was present."""

_USER_VERIFIED: Final = 0x04
"""The flag telling the user was verified."""

_WHERE: Final = "The options document"


@as_command("webauthn:dev:assert", registry=WEBAUTHN_COMMANDS)
@final
class WebauthnDevAssertCommand:
    """Answers a sign-in's options with a passkey ``webauthn:dev:register`` made, in ``dev`` alone.

    It reads the options the firewall's options path answered, signs them with
    the passkey of the user the options allow — or the user's only one, when
    they allow any — as an authenticator does, and prints the whole answer the
    check path takes, as JSON. Nothing is sent: the sign-in runs through the
    application's own paths, one cookie jar kept between them — the help shows
    the loop. The passkey's counter rises in its file at each answer. Neither the private
    key nor anything but the answer is printed. It refuses to run in any
    environment but ``dev``, before reading anything, and is registered in
    ``dev`` alone.
    """

    __slots__ = ("_config", "_kernel")

    def __init__(self, kernel: KernelInterface, config: WebauthnConfig) -> None:
        """Read key files under ``kernel``'s project; sign for ``config``'s RP id."""
        self._kernel = kernel
        self._config = config

    async def __call__(  # noqa: PLR0913 -- the user, then one option per switch of the answer
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user signing in.")],
        *,
        options: Annotated[
            str, Option(help='The sign-in options the options path answered: a file, or "-".')
        ],
        realm: Annotated[str, Option(help="The realm the passkey signs in to.")] = "default",
        origin: Annotated[
            str | None, Option(help="The page's origin; https://<rp_id> when left out.")
        ] = None,
        no_uv: Annotated[
            bool, Option(name="--no-uv", help="Leave the user unverified: present alone.")
        ] = False,
    ) -> int:
        """Answer a sign-in's options with a dev passkey, in dev alone.

        Nothing is sent: fetch the options, answer them here, post the answer to the check path, one cookie jar between the two requests:

        [green]curl -s -c jar -b jar -H 'Content-Type: application/json' -d '{}' https://<rp_id>/login/passkey/options | <script> webauthn:dev:assert ada --options - | curl -s -c jar -b jar -H 'Content-Type: application/json' -d @- https://<rp_id>/login/passkey/check[/green]
        """  # noqa: E501 -- the help shows the command line whole, as it is typed
        refusal = dev_refusal(self._kernel, self._config)
        if refusal is not None:
            io.error(refusal)
            return ExitCode.FAILURE
        try:
            challenge, allowed = _read_options(_options_text(options))
            path, passkey = _chosen(
                dev_passkeys_of(dev_passkeys_dir(self._kernel.project_dir), user, realm), allowed
            )
            answer = _answer(
                passkey,
                client_data_json=json.dumps(
                    {
                        "type": "webauthn.get",
                        "challenge": challenge,
                        "origin": origin or f"https://{self._config.rp_id}",
                        "crossOrigin": False,
                    },
                    separators=(",", ":"),
                ).encode(),
                rp_id=self._config.rp_id,
                flags=_USER_PRESENT if no_uv else _USER_PRESENT | _USER_VERIFIED,
            )
            rewrite_dev_passkey(path, replace(passkey, sign_count=passkey.sign_count + 1))
        except (InvalidDataError, OSError) as error:
            io.error(
                f'No answer for "{escape(user)}" in the realm "{escape(realm)}": '
                f"{escape(str(error))}"
            )
            return ExitCode.FAILURE
        # Raw, never wrapped nor marked up: a script pipes it to the check path.
        io.console.out(json.dumps(answer, separators=(",", ":")), highlight=False)

        return ExitCode.SUCCESS


def _options_text(options: str) -> str:
    """Return the options document named by ``options``: a file, or standard input for ``-``."""
    if options == _STANDARD_INPUT:
        return sys.stdin.read()
    return Path(options).read_text(encoding="utf-8")


def _read_options(text: str) -> tuple[str, list[bytes]]:
    """Return the challenge the options carry, as given, and the credential ids they allow.

    Raises:
        InvalidDataError: When the document is no sign-in's options.
    """
    try:
        document = cast("object", json.loads(text))
    except (ValueError, RecursionError) as error:
        raise InvalidDataError(f"{_WHERE} is not JSON.") from error
    members = json_object(document, _WHERE)
    _ = required_bytes(members, "challenge", _WHERE)
    allowed = [
        required_bytes(json_object(descriptor, f"{_WHERE}'s allowCredentials"), "id", _WHERE)
        for descriptor in json_array(members, "allowCredentials", _WHERE)
    ]
    return required_text(members, "challenge", _WHERE), allowed


def _chosen(
    held: Sequence[tuple[Path, DevPasskey]], allowed: Sequence[bytes]
) -> tuple[Path, DevPasskey]:
    """Return the passkey to answer with: the one the options allow, or the user's only one.

    Raises:
        InvalidDataError: When none is, or several are.
    """
    if allowed:
        matching = [each for each in held if each[1].credential_id in allowed]
        if len(matching) == 1:
            return matching[0]
        if not matching:
            raise InvalidDataError("the options allow no passkey of theirs kept here.")
        raise InvalidDataError("the options allow several passkeys of theirs kept here.")
    if len(held) == 1:
        return held[0]
    if not held:
        raise InvalidDataError("no passkey of theirs is kept here; run webauthn:dev:register.")
    raise InvalidDataError(
        "several passkeys of theirs are kept here, and the options allow any; "
        "ask for options naming the user."
    )


def _answer(
    passkey: DevPasskey, *, client_data_json: bytes, rp_id: str, flags: int
) -> dict[str, object]:
    """Return the check path's answer: ``client_data_json`` signed by ``passkey``, counted on.

    Raises:
        InvalidDataError: When the passkey's private key does not load.
    """
    authenticator_data = (
        hashlib.sha256(rp_id.encode()).digest()
        + bytes([flags])
        + (passkey.sign_count + 1).to_bytes(4, "big")
    )
    signature = _signed(
        passkey.private_key, authenticator_data + hashlib.sha256(client_data_json).digest()
    )
    return {
        "id": base64url(passkey.credential_id),
        "rawId": base64url(passkey.credential_id),
        "type": PUBLIC_KEY,
        "clientExtensionResults": {},
        "response": {
            "clientDataJSON": base64url(client_data_json),
            "authenticatorData": base64url(authenticator_data),
            "signature": base64url(signature),
            "userHandle": base64url(passkey.user_handle),
        },
    }


def _signed(private_key_pem: str, data: bytes) -> bytes:
    """Return the ECDSA-SHA256 signature of ``data`` by the PEM ``private_key_pem``.

    Raises:
        InvalidDataError: When the key is no P-256 private key.
    """
    try:
        key = serialization.load_pem_private_key(private_key_pem.encode("ascii"), password=None)
    except (ValueError, TypeError) as error:
        raise InvalidDataError("The dev passkey's private key does not load.") from error
    if not isinstance(key, ec.EllipticCurvePrivateKey):
        raise InvalidDataError("The dev passkey's private key is no elliptic-curve key.")
    return key.sign(data, ec.ECDSA(hashes.SHA256()))
