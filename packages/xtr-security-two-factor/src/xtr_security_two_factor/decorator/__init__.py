"""The decorators the second step reads off an application's classes and routes.

:func:`as_two_factor_provider` declares a provider class under the name a
pending token waits on it by and the method its proof is recorded under;
:func:`two_factor_providers_declared_on` reads each
:class:`TwoFactorProviderDeclaration` back, and :data:`TWO_FACTOR_PROVIDER_TAG`
is the tag a provider's service carries.

:class:`TwoFactorForm` is the route marker injecting the
:class:`TwoFactorFormContext` the code form of a pending sign-in is rendered
from; :func:`two_factor_form_context_of` reads it off a request.

:class:`EmailResendForm` is the route marker injecting the
:class:`EmailResendContext` a code page offers the emailed code again from;
:func:`email_resend_context_of` reads it off a request.

:class:`TwoFactorEnrollmentForm` is the route marker injecting the
:class:`TwoFactorEnrollmentContext` an enrolment page is rendered from.
"""

from __future__ import annotations

from .as_two_factor_provider import (
    TWO_FACTOR_PROVIDER_TAG,
    as_two_factor_provider,
    two_factor_providers_declared_on,
)
from .email_resend_context import EmailResendContext
from .email_resend_form import EmailResendForm, email_resend_context_of
from .two_factor_enrollment_context import TwoFactorEnrollmentContext
from .two_factor_enrollment_form import TwoFactorEnrollmentForm
from .two_factor_form import TwoFactorForm, two_factor_form_context_of
from .two_factor_form_context import TwoFactorFormContext
from .two_factor_provider_declaration import TwoFactorProviderDeclaration

__all__ = [
    "TWO_FACTOR_PROVIDER_TAG",
    "EmailResendContext",
    "EmailResendForm",
    "TwoFactorEnrollmentContext",
    "TwoFactorEnrollmentForm",
    "TwoFactorForm",
    "TwoFactorFormContext",
    "TwoFactorProviderDeclaration",
    "as_two_factor_provider",
    "email_resend_context_of",
    "two_factor_form_context_of",
    "two_factor_providers_declared_on",
]
