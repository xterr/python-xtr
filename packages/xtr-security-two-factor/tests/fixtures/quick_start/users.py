"""The quick start's one user, with a real hash of her password."""

from __future__ import annotations

from typing import Final

from xtr_password_hasher import create_auto_password_hasher

__all__ = ["PASSWORD", "USERS"]

#: Ada's password, as she types it.
PASSWORD: Final = "correct horse battery staple"

#: The users, as the README's quick start declares them.
USERS: Final = {
    "ada": {"password": create_auto_password_hasher().hash(PASSWORD), "roles": ["ROLE_USER"]},
}
