"""The controllers of the passkey routes.

:class:`PasskeyRegistrationController` registers a passkey for the signed-in
user; :class:`PasskeyController` lists, renames and removes their passkeys.
An application replaces one by registering its own definition of the type.
"""

from __future__ import annotations

from .passkey_controller import PasskeyController
from .passkey_registration_controller import PasskeyRegistrationController

__all__ = ["PasskeyController", "PasskeyRegistrationController"]
