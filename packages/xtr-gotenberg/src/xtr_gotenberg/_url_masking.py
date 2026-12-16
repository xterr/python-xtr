"""The credential a URL may carry, kept out of what is shown of it.

A URL — of a page, a download, a webhook — may carry a credential before its host, as
``user:password@``, or as a token in the user's place, ``token@``. Shown in an error message or
on the profiler's panel, the password is masked and the user kept; a user with no password is
masked whole, as it may be the token itself. The rest of the URL is kept, so it still says where
it leads.
"""

from __future__ import annotations

import re
from typing import Final

__all__ = ["MASK", "masked_urls"]

MASK: Final = "******"
"""What a credential is shown as."""

# What comes before a host: a scheme, then everything up to the last "@" of the authority — the
# part ending at the first "/", "?", "#", space or quote — whatever the password holds.
_USER_INFO: Final = re.compile(
    r"(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)(?P<user_info>[^\s/?#\"'<>]+)@"
)


def masked_urls(text: str) -> str:
    """Return ``text`` with the credential of every URL in it masked; any other text as it is."""
    return _USER_INFO.sub(_masked, text)


def _masked(found: re.Match[str]) -> str:
    user, colon, _ = found["user_info"].partition(":")
    return f"{found['scheme']}{f'{user}:' if colon else ''}{MASK}@"
