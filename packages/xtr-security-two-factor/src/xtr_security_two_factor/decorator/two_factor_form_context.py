"""What the code form of a pending sign-in is rendered from."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_security_core.exception import AuthenticationError

__all__ = ["TwoFactorFormContext"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorFormContext:
    """Everything a page needs to render the code form of a pending sign-in.

    The provider asked for now, the others still pending the user may prove
    instead, the error the last code failed with, and the form's own names:
    the fields the code, the wish to trust the browser and the forgery token
    are submitted under, where the form is submitted, and where the user may
    abandon the step. The route rendering the form receives it through
    :class:`~xtr_security_two_factor.decorator.two_factor_form.TwoFactorForm`.

    Attributes:
        firewall_name: The firewall the sign-in is pending on.
        provider_name: The provider a code is asked for now, or ``None`` when
            none is pending.
        other_provider_names: The other providers still pending, in the order
            they are offered.
        auth_code_parameter_name: The field the code is submitted under.
        trusted_parameter_name: The field the wish to trust the browser is
            submitted under.
        csrf_parameter_name: The field the forgery token is submitted under.
        csrf_token_id: The id the form's forgery token is minted under, or
            ``None`` when the form carries none.
        check_path: The path the form is submitted to.
        logout_path: The path the user abandons the step on, or ``None`` when
            the firewall has no logout.
        error: The error the last code failed with, or ``None``: shown once,
            the form forgets it as it reads it.
        display_trusted_option: Whether the form offers to trust the browser:
            only where users may trust one, this user may, and the code asked
            for is the last the sign-in owes.
    """

    firewall_name: str
    provider_name: str | None
    other_provider_names: tuple[str, ...]
    auth_code_parameter_name: str
    trusted_parameter_name: str
    csrf_parameter_name: str
    csrf_token_id: str | None
    check_path: str
    logout_path: str | None
    error: AuthenticationError | None = None
    display_trusted_option: bool = False
