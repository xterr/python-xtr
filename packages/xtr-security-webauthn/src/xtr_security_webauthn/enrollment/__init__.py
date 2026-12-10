"""The services a signed-in user's passkeys are registered and managed through.

:class:`PasskeyRegistration` registers a passkey in WebAuthn's two steps;
:class:`PasskeyInventory` lists, renames and removes them, a removal answered
as a :class:`PasskeyRemoval`. The passkey routes act through them, and so may a
page of the application's own.
"""

from __future__ import annotations

from .passkey_inventory import PasskeyInventory
from .passkey_registration import PasskeyRegistration
from .passkey_removal import PasskeyRemoval

__all__ = ["PasskeyInventory", "PasskeyRegistration", "PasskeyRemoval"]
