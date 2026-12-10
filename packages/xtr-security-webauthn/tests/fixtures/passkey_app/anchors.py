"""The authority the fixture's trusted environment takes attestations under.

Minted once per process: the configuration names its root, and a test's
virtual authenticator attests under it.
"""

from __future__ import annotations

from typing import Final

from tests.support.certificates import CertificateAuthority

__all__ = ["AUTHORITY"]

AUTHORITY: Final = CertificateAuthority.mint("Passkey App Attestation Root")
"""The root the trusted environment configures, and the authority attesting under it."""
