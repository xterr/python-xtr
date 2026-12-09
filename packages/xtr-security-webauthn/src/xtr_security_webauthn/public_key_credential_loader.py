"""A credential read from the body a browser posted, no larger than one can be."""

from __future__ import annotations

import json
from typing import Final, cast, final

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

__all__ = ["MAX_CREDENTIAL_DEPTH", "MAX_CREDENTIAL_SIZE", "PublicKeyCredentialLoader"]

MAX_CREDENTIAL_SIZE: Final = 64 * 1024
"""The largest body, in bytes, read as a credential.

A credential is a few kilobytes — an attestation with a certificate chain the
largest of them — so 64 KiB leaves room for any real one while a body sent only
to be parsed is refused before it is.
"""

MAX_CREDENTIAL_DEPTH: Final = 32
"""The most levels of objects and arrays a credential may nest, itself counted.

A credential nests four or five — its extension results a few more — so 32
leaves room for any real one, while a body nested only to make the package
recurse until Python's stack runs out is refused once it is read.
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
                deeper than 32 levels included — or holds no credential.
        """
        if len(body) > MAX_CREDENTIAL_SIZE:
            raise InvalidDataError(
                f"A credential is {MAX_CREDENTIAL_SIZE} bytes at most; this body has {len(body)}."
            )
        try:
            document = cast("object", json.loads(body))
        except (ValueError, RecursionError) as error:
            raise InvalidDataError("The body is not JSON.") from error
        if _depth(document) > MAX_CREDENTIAL_DEPTH:
            raise InvalidDataError(
                f"A credential nests {MAX_CREDENTIAL_DEPTH} levels at most; this body nests more."
            )
        return PublicKeyCredential.from_json(document)


def _depth(document: object) -> int:
    """Return how many levels of objects and arrays ``document`` nests, itself counted.

    Walked with a list rather than by recursion, so a document nested as deep
    as the parser allows is measured without running out of stack.
    """
    deepest = 0
    pending: list[tuple[object, int]] = [(document, 1)]
    while pending:
        value, level = pending.pop()
        if isinstance(value, dict):
            children: list[object] = list(cast("dict[str, object]", value).values())
        elif isinstance(value, list):
            children = cast("list[object]", value)
        else:
            continue
        deepest = max(deepest, level)
        pending.extend((child, level + 1) for child in children)
    return deepest
