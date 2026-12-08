"""Codes sent by email as a second factor, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["EmailConfig"]


@dataclass(frozen=True, slots=True)
class EmailConfig:
    """Whether users may prove the second factor with a code sent to their email address.

    Off unless switched on: an application asks for the factors it offers.
    Switched on, the persistence keeps the users' addresses and the codes sent
    to them — their repositories, their tables and their part in the revoker.

    Attributes:
        enabled: Whether the factor is offered.
    """

    enabled: bool = False
