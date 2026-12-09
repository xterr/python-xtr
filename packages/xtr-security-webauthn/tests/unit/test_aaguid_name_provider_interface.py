"""What names the authenticator model an AAGUID stands for."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface

if TYPE_CHECKING:
    from uuid import UUID


@final
class _Names:
    async def name_of(self, aaguid: UUID) -> str | None:
        del aaguid
        return None


def test_a_class_naming_aaguids_satisfies_it() -> None:
    assert isinstance(_Names(), AaguidNameProviderInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), AaguidNameProviderInterface)
