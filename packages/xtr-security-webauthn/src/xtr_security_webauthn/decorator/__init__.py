"""The marker a passkey page is rendered through.

Used as ``Annotated[PasskeyManagementContext, PasskeyManagement()]`` on the
application's own route rendering the page.
"""

from __future__ import annotations

from .passkey_management import PasskeyManagement
from .passkey_management_context import PasskeyManagementContext

__all__ = ["PasskeyManagement", "PasskeyManagementContext"]
