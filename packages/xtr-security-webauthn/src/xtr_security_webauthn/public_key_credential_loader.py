"""A credential read from the body a browser posted, no larger than one can be."""

from __future__ import annotations

import json
from typing import Final, cast, final

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

__all__ = ["MAX_CREDENTIAL_SIZE", "PublicKeyCredentialLoader"]

MAX_CREDENTIAL_SIZE: Final = 64 * 1024
"""The largest body, in bytes, read as a credential.

A credential is a few kilobytes — an attestation with a certificate chain the
largest of them — so 64 KiB leaves room for any real one while a body sent only
to be parsed is refused before it is.
"""


@final
class PublicKeyCredentialLoader:
    """Reads the credential a ceremony's second request posts, as JSON.

    The body is what a browser's ``credential.toJSON()`` writes; every member
    is checked before a :class:`PublicKeyCredential` is built from it. The
    loader raises :class:`~xtr_security_webauthn.exception.InvalidDataError`,
    which names what was wrong for the log; a caller checking a passport answers
    it with the family's generic refusal.
    """

    __slots__ = ()

    def load(self, body: bytes) -> PublicKeyCredential:
        """Return the credential ``body`` holds.

        Raises:
            InvalidDataError: When the body is over 64 KiB, is no JSON — nested
                deeper than the parser goes included — or holds no credential.
        """
        if len(body) > MAX_CREDENTIAL_SIZE:
            raise InvalidDataError(
                f"A credential is {MAX_CREDENTIAL_SIZE} bytes at most; this body has {len(body)}."
            )
        try:
            document = cast("object", json.loads(body))
        except (ValueError, RecursionError) as error:
            raise InvalidDataError("The body is not JSON.") from error
        return PublicKeyCredential.from_json(document)
