"""What the dev commands refuse before they read or write anything."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from xtr_dependency_injection import KernelInterface

    from xtr_security_webauthn.bundle.webauthn_config import WebauthnConfig

__all__ = ["DEV_ENVIRONMENT", "dev_refusal"]

DEV_ENVIRONMENT: Final = "dev"
"""The one environment the dev commands run in, and are registered in."""


def dev_refusal(kernel: KernelInterface, config: WebauthnConfig) -> str | None:
    """Return why a dev command refuses to run here, or ``None`` when it may.

    Outside ``dev`` it refuses whatever else holds: a passkey no person's
    authenticator made has no place in a store real users sign in from. In
    ``dev``, it refuses an empty RP id, which every passkey is made for.
    """
    if kernel.environment != DEV_ENVIRONMENT:
        return (
            f'This command runs in the "{DEV_ENVIRONMENT}" environment alone; '
            f'this is "{kernel.environment}".'
        )
    if not config.rp_id:
        return (
            'The setting "rp_id" is empty: write the site\'s domain in '
            "<app>/config/packages/webauthn.py — every passkey is made for it."
        )
    return None
