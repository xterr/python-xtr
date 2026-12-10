"""Every origin a ceremony may run on lies under the relying party id."""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["refuse_origins_outside"]


def refuse_origins_outside(
    rp_id: str, allowed_origins: Sequence[str], *, allow_subdomains: bool
) -> None:
    """Refuse an allowed origin outside the relying party id, or that is not https.

    A browser makes a passkey only for its page's own domain or one the page's
    domain lies under; an origin elsewhere would need related origins, which
    this version does not serve. A ceremony runs on https alone, save
    ``http://localhost`` when the relying party id is ``localhost``, for
    development.

    Raises:
        InvalidConfigurationError: When an origin's host is neither
            ``rp_id`` nor — with ``allow_subdomains`` — a name ending in
            ``.<rp_id>``, or its scheme is not https (nor ``http://localhost``
            for a ``localhost`` relying party), naming both settings.
    """
    for origin in allowed_origins:
        parsed = urlsplit(origin)
        host = parsed.hostname or ""
        if not (host == rp_id or (allow_subdomains and host.endswith(f".{rp_id}"))):
            raise InvalidConfigurationError(
                f'The setting "allowed_origins" holds {origin!r}, which does not lie under the '
                f'setting "rp_id" ({rp_id!r}): name origins whose host is the relying party id'
                + (", or below it." if allow_subdomains else ", or set allow_subdomains=True.")
            )
        scheme = parsed.scheme.lower()
        localhost_http = rp_id == "localhost" and host == "localhost" and scheme == "http"
        if scheme != "https" and not localhost_http:
            raise InvalidConfigurationError(
                f'The setting "allowed_origins" holds {origin!r}, which is not https: a passkey '
                'ceremony runs on https, save "http://localhost" when "rp_id" is "localhost".'
            )
