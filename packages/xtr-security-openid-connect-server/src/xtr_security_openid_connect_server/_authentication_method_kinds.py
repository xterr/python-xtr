"""The kind of factor each authentication method proves: something known, held, or inherent.

RFC 8176 names the methods an ID token's ``amr`` claim lists, ``mfa`` among them
for a sign-in made with more than one factor. Two methods of one kind are one
factor proven twice — a password and a PIN are both something the end-user
knows — so what counts is the kinds a sign-in proved, never how many methods.
A method proving no factor of its own — geolocation, a risk score, a test of
the user's presence, the claim of several factors itself — counts for none.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from xtr_security_core.authentication.authentication_method import AuthenticationMethod

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

__all__ = ["FACTOR_KINDS", "INHERENCE", "KNOWLEDGE", "POSSESSION", "proves_several_factors"]

#: Something the end-user knows.
KNOWLEDGE: Final = "knowledge"

#: Something the end-user holds.
POSSESSION: Final = "possession"

#: Something the end-user is.
INHERENCE: Final = "inherence"

#: The kind of factor each method proves, for the methods that prove one.
#: Read-only: the listener stating ``amr`` reads it and does not own it.
FACTOR_KINDS: Final[Mapping[str, str]] = MappingProxyType(
    {
        AuthenticationMethod.PASSWORD: KNOWLEDGE,
        AuthenticationMethod.PIN: KNOWLEDGE,
        AuthenticationMethod.KNOWLEDGE_BASED: KNOWLEDGE,
        AuthenticationMethod.ONE_TIME_PASSWORD: POSSESSION,
        AuthenticationMethod.HARDWARE_KEY: POSSESSION,
        AuthenticationMethod.SOFTWARE_KEY: POSSESSION,
        AuthenticationMethod.PROOF_OF_POSSESSION: POSSESSION,
        AuthenticationMethod.SMS: POSSESSION,
        AuthenticationMethod.TELEPHONE_CALL: POSSESSION,
        AuthenticationMethod.SMART_CARD: POSSESSION,
        AuthenticationMethod.FINGERPRINT: INHERENCE,
        AuthenticationMethod.FACE: INHERENCE,
        AuthenticationMethod.IRIS: INHERENCE,
        AuthenticationMethod.RETINA: INHERENCE,
        AuthenticationMethod.VOICE: INHERENCE,
    },
)


def proves_several_factors(methods: Iterable[str]) -> bool:
    """Tell whether ``methods`` prove factors of two kinds or more, or one already says so.

    A method stating ``mfa`` stands for a sign-in its authenticator knows
    proved several factors at once — a passkey checking who holds it, say —
    so it is taken at its word.
    """
    kinds: set[str] = set()
    for method in methods:
        if method == AuthenticationMethod.MULTIPLE_FACTORS:
            return True
        kind = FACTOR_KINDS.get(method)
        if kind is not None:
            kinds.add(kind)
    return len(kinds) > 1
