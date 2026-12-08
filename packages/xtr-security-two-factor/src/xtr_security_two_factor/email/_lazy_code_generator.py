"""Reaching the sender of the codes only when a code is to be sent.

The sender is built over the mailer, whose transports read their DSN when it is
built. The provider is built with every other provider, the first time a
sign-in asks for any of them: handed the sender itself, a mailer the deployment
misconfigured would fail every second step, the authenticator app's included.
It is handed this stand-in instead, which builds the sender the first time a
code is sent, or the wait before one is read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .code_generator_interface import CodeGeneratorInterface

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["LazyCodeGenerator", "code_generator_on_first_use"]


@final
class LazyCodeGenerator(CodeGeneratorInterface):
    """Stands in for the sender a locator holds, building it the first time it is asked."""

    __slots__ = ("_code_generator", "_code_generators")

    def __init__(self, code_generators: ServiceLocator[CodeGeneratorInterface]) -> None:
        """Stand in for the sender ``code_generators`` holds under no qualifier."""
        self._code_generators = code_generators
        self._code_generator: CodeGeneratorInterface | None = None

    @override
    def __repr__(self) -> str:
        """Name the type; the sender it stands for may not even be built."""
        return f"{type(self).__name__}()"

    @override
    async def generate_and_send(
        self,
        user: UserInterface,
        credential: EmailCredentialInterface,
        purpose: str,
    ) -> int:
        """Have the sender send ``user`` a fresh code for ``purpose``."""
        return await (await self._built()).generate_and_send(user, credential, purpose)

    @override
    async def available_in(self, credential: EmailCredentialInterface, purpose: str) -> int:
        """Have the sender tell how long until a code for ``purpose`` may be sent."""
        return await (await self._built()).available_in(credential, purpose)

    async def _built(self) -> CodeGeneratorInterface:
        """Return the sender, built the first time it is needed."""
        if self._code_generator is None:
            self._code_generator = await self._code_generators.get(None)
        return self._code_generator


def code_generator_on_first_use(
    code_generators: ServiceLocator[CodeGeneratorInterface],
) -> CodeGeneratorInterface:
    """Return the sender ``code_generators`` holds, built the first time a code is sent."""
    return LazyCodeGenerator(code_generators)
