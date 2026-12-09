"""Where user entities are kept, one per user and realm."""

from __future__ import annotations

from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)


def test_the_store_kept_in_this_process_satisfies_it() -> None:
    assert isinstance(
        in_memory.PublicKeyCredentialUserEntityRepository(),
        PublicKeyCredentialUserEntityRepositoryInterface,
    )


def test_something_else_does_not() -> None:
    assert not isinstance(object(), PublicKeyCredentialUserEntityRepositoryInterface)
