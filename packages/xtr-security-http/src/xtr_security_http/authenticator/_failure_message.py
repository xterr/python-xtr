"""Rendering an authentication failure as the text a client is shown."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_translation_contracts import replace_parameters

if TYPE_CHECKING:
    from xtr_security_core.exception import AuthenticationError
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["SECURITY_DOMAIN", "failure_message"]

#: The translation domain the public texts of authentication failures live in.
SECURITY_DOMAIN: Final = "security"


def failure_message(error: AuthenticationError, translator: TranslatorInterface | None) -> str:
    """Return the public text of ``error``, its data written in, translated when possible.

    Only the public key is ever rendered: the error's internal message may name a user or a
    reason, and belongs in a log. Without a translator the key is shown as it is, its
    parameters still written in, so a client never reads a raw ``%minutes%``.
    """
    key = error.get_message_key()
    data = error.get_message_data()
    if translator is None:
        return replace_parameters(key, data)
    return translator.trans(key, data, SECURITY_DOMAIN)
