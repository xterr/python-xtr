"""The client data a browser collected for a ceremony, as the server reads it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["CollectedClientData"]


@final
@dataclass(frozen=True, slots=True)
class CollectedClientData:
    """What the browser says about the ceremony it ran: its kind, its challenge, where it ran.

    The authenticator signs a hash of the client data as the browser wrote it,
    so these values are as trustworthy as the signature over them; each
    ceremony step checks one of them against what the server expects.

    Attributes:
        type: ``webauthn.create`` for a registration, ``webauthn.get`` for
            a sign-in.
        challenge: The challenge the browser was handed, decoded.
        origin: The origin of the page that ran the ceremony.
        cross_origin: Whether the page ran in a frame of another origin.
        top_origin: The origin of the top-level page when it did, or
            ``None``.
    """

    type: str
    challenge: bytes
    origin: str
    cross_origin: bool = False
    top_origin: str | None = None
