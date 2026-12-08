"""What a code page offers the emailed code again from."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["EmailResendContext"]


@final
@dataclass(frozen=True, slots=True)
class EmailResendContext:
    """Everything a code page needs to offer a pending sign-in its emailed code again.

    The markup is the application's own: this says where the button posts,
    how long until it works, what became of the last email, where the code
    went, and the code form's forgery token to post with it. The route
    rendering the code form receives it through
    :class:`~xtr_security_two_factor.decorator.email_resend_form.EmailResendForm`.

    The address is shown masked — ``a***@e***.com`` — and never whole: the
    sign-in asking has proven a password and nothing else.

    Attributes:
        path: Where the form asking for the code again posts, or ``None``
            when no route serves it — the routes file leaves it out, or the
            sign-in is not asked for a code by email now.
        available_in: How many seconds until a code may be sent again; ``0``
            when one may be now.
        resent: Whether a code was just sent again, told once.
        send_failed: Whether the mailer could not send the last code, told
            until a code goes out: the code sent before, if any, still works,
            and another factor may be proven meanwhile.
        recipient: The address the code went to, masked, or ``None`` when
            the sign-in is not asked for a code by email now.
        csrf_token_id: The id the code form's forgery token is minted under,
            or ``None`` when the form carries none — a form then cannot ask
            for the code again, a client speaking JSON still can.
        csrf_parameter_name: The field the forgery token is posted under.
    """

    path: str | None
    available_in: int = 0
    resent: bool = False
    send_failed: bool = False
    recipient: str | None = None
    csrf_token_id: str | None = None
    csrf_parameter_name: str = "_csrf_token"
