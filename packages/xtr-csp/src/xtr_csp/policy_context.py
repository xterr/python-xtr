"""What one request's page asks its content security policy to allow."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, final

from .exception import PolicySealedError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .nonce_generator import NonceGenerator
    from .sha_computer import ShaComputer

__all__ = ["PolicyContext"]

type _Directive = Literal["script-src", "style-src"]


@final
class PolicyContext:
    """The nonce and the hashes one request's inline scripts and styles need.

    One lives per request, in its unit of work: a template asks it for the
    nonce, or hands it an inline block to hash, and the listener writing the
    policy header reads what was asked for. A nonce is minted once and shared
    by scripts and styles alike, so every tag of the page carries the same one.

    A response's headers leave before a streamed body renders, so the listener
    writing them mints the nonce first and then seals the context: the nonce a
    streamed template asks for afterwards is the one already sent. A hash
    cannot follow that path — the code it names is only known once rendered —
    so one asked for after the seal is refused, rather than left out of a
    policy that is already gone.

    Every method is synchronous: nothing here waits, and a template asks for
    the nonce in the middle of rendering.
    """

    __slots__ = ("_nonce", "_nonce_generator", "_sealed", "_sha_computer", "_signatures")

    def __init__(self, nonce_generator: NonceGenerator, sha_computer: ShaComputer) -> None:
        """Mint the nonce with ``nonce_generator`` and hash inline code with ``sha_computer``."""
        self._nonce_generator = nonce_generator
        self._sha_computer = sha_computer
        self._nonce: str | None = None
        self._signatures: dict[str, list[str]] = {}
        self._sealed = False

    def nonce(self, usage: Literal["script", "style"]) -> str:
        """Return the request's nonce, and let it sign the ``usage`` directive.

        Asked for after the seal, the nonce minted before is returned. When
        none was, the policy sent needed none, so a fresh one is as good.
        """
        if self._nonce is None:
            self._nonce = self._nonce_generator.generate()
        self._sign(f"{usage}-src", f"'nonce-{self._nonce}'")
        return self._nonce

    def add_hash(self, directive: _Directive, signature: str) -> None:
        """Allow the inline code whose hash is ``signature`` under ``directive``.

        Args:
            directive: ``script-src`` or ``style-src``.
            signature: The hash as :meth:`ShaComputer.compute
                <xtr_csp.ShaComputer.compute>` returns it, unquoted:
                ``sha256-…``.

        Raises:
            PolicySealedError: The policy was already sent.
        """
        if self._sealed:
            raise PolicySealedError(directive)
        self._sign(directive, f"'{signature}'")

    def add_script(self, html: str) -> None:
        """Allow the one inline ``<script>`` element ``html`` holds, by its hash.

        Raises:
            InvalidInlineContentError: ``html`` is not exactly one ``<script>``
                element.
            PolicySealedError: The policy was already sent.
        """
        self.add_hash("script-src", self._sha_computer.compute_for_tag(html, "script"))

    def add_style(self, html: str) -> None:
        """Allow the one inline ``<style>`` element ``html`` holds, by its hash.

        Raises:
            InvalidInlineContentError: ``html`` is not exactly one ``<style>``
                element.
            PolicySealedError: The policy was already sent.
        """
        self.add_hash("style-src", self._sha_computer.compute_for_tag(html, "style"))

    def signatures(self) -> Mapping[str, list[str]]:
        """Return a copy of the quoted nonces and hashes, under ``script-src`` and ``style-src``."""
        return {directive: list(signed) for directive, signed in self._signatures.items()}

    def nonce_issued(self) -> bool:
        """Tell whether the nonce was minted: the response then carries a per-request value."""
        return self._nonce is not None

    def seal(self) -> None:
        """Mark the policy sent: a hash asked for from now on can no longer reach it."""
        self._sealed = True

    def _sign(self, directive: str, token: str) -> None:
        signed = self._signatures.setdefault(directive, [])
        if token not in signed:
            signed.append(token)
