"""Two classes declared under one name: a pending token could not tell them apart."""

from __future__ import annotations

from typing import final

from tests.fixtures.tagged_services.silent import SilentProvider
from xtr_security_two_factor import as_two_factor_provider

__all__ = ["OtherSmsProvider", "SmsProvider"]


@final
@as_two_factor_provider("sms", method="sms")
class SmsProvider(SilentProvider):
    """The first provider answering to ``sms``."""


@final
@as_two_factor_provider("sms", method="sms")
class OtherSmsProvider(SilentProvider):
    """The second provider answering to ``sms``."""
