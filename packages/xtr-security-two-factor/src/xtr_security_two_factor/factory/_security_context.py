"""The security context a firewall keeps its token in, as the session names it."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xtr_security.bundle import FirewallConfig

__all__ = ["security_context_of"]


def security_context_of(name: str, firewall: FirewallConfig) -> str:
    """Return the security context the firewall ``name`` keeps its token in.

    Its ``context_key`` when it names one, its own name otherwise. Firewalls
    naming one context restore one another's sign-ins — a pending one among
    them, which any of them finishes — so what the second step keeps for a
    sign-in, it keeps per context rather than per firewall.
    """
    return firewall.context_key if firewall.context_key is not None else name
