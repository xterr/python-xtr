"""User entities kept in this process.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
store kept in this process does.
"""

from __future__ import annotations

import pytest

from tests.support.records import a_user_entity
from xtr_security_webauthn.repository.in_memory.public_key_credential_user_entity_repository import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepository,
)


@pytest.mark.anyio
async def test_its_text_form_says_how_many_entities_it_holds_never_whose() -> None:
    repository = PublicKeyCredentialUserEntityRepository()
    assert await repository.save_user_entity(a_user_entity())

    assert repr(repository) == "PublicKeyCredentialUserEntityRepository(held=1)"
