"""The extension outputs are checked, and a registration records whether its key is discoverable."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_webauthn.extension.extension_output_checker_interface import (
        ExtensionOutputCheckerInterface,
    )

    from .ceremony_context import CeremonyContext

__all__ = ["CheckExtensions"]


@final
class CheckExtensions:
    """Hands the extension outputs to every checker, and records ``credProps.rk``.

    A registration records whether the client reported the new key as
    discoverable — ``credProps.rk``, ``True`` or ``False`` — and ``None`` when
    it reported nothing it could be read from.
    """

    __slots__ = ("_checkers",)

    def __init__(self, checkers: Sequence[ExtensionOutputCheckerInterface] = ()) -> None:
        """Check the outputs with ``checkers``, in order."""
        self._checkers: tuple[ExtensionOutputCheckerInterface, ...] = tuple(checkers)

    def process(self, context: CeremonyContext) -> None:
        """Check the outputs; on a registration, record whether the key is discoverable.

        Raises:
            AuthenticatorResponseVerificationError: When a checker refuses an
                output.
        """
        outputs = context.credential.client_extension_results
        for checker in self._checkers:
            checker.check(
                context.options.extensions, outputs, context.authenticator_data.extensions
            )
        if context.is_registration:
            context.discoverable = _resident_key(outputs.get("credProps"))


def _resident_key(properties: object) -> bool | None:
    """Return the ``rk`` the credential properties report, or ``None`` when none can be read."""
    if not isinstance(properties, dict):
        return None
    resident_key = cast("dict[str, object]", properties).get("rk")
    return resident_key if isinstance(resident_key, bool) else None
