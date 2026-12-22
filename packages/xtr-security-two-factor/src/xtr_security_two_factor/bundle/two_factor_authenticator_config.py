"""A firewall's second sign-in step, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass, field

from xtr_security.bundle import is_configured_redirect_target

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from .two_factor_throttling_config import TwoFactorThrottlingConfig

__all__ = ["TwoFactorAuthenticatorConfig"]


@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticatorConfig:
    """A firewall's ``two_factor`` authenticator: the code form, its check, and its answers.

    Listed under a firewall's ``authenticators`` beside the first factor's
    configuration, it asks every user who enrolled a second factor for it
    after the first factor succeeded. The application renders the code form at
    ``auth_form_path`` and has it submitted to ``check_path``; the
    authenticator checks the submission there. A pending sign-in lives in the
    session between the two steps, so the firewall must keep one.

    Attributes:
        check_path: The path the code form is submitted to.
        auth_form_path: The path of the page the application renders the code
            form at; a pending sign-in is sent there.
        post_only: Whether only a POST to ``check_path`` is a submitted code.
        default_target_path: Where a finished sign-in goes when no page it was
            heading for was kept.
        always_use_default_target_path: Whether a finished sign-in always goes
            to ``default_target_path``, whatever page it was heading for.
        auth_code_parameter_name: The field the form carries the code under.
        trusted_parameter_name: The field the form carries the user's wish to
            trust the browser under.
        remember_me_sets_trusted: Whether asking to be remembered also trusts
            the browser.
        multi_factor: Whether a user who enrolled several second factors
            proves every one of them, rather than any one.
        prepare_on_login: Whether a provider that sends something first sends
            it as the first factor succeeds, rather than when the form is first
            shown.
        prepare_on_access_denied: Whether it sends it when a pending sign-in is
            sent to the form.
        enable_csrf: Whether the code form carries a cross-site request forgery
            token, checked against the session's stored one.
        csrf_parameter: The field the form carries the forgery token under.
        csrf_token_id: The id the forgery token is stored under.
        json: Whether the step answers as a machine reads it — JSON bodies, a
            ``401`` naming the providers a code is still owed for — rather than
            with redirects to the form.
        pending_lifetime: How many seconds a pending sign-in lasts before the
            first factor must be proven again.
        realm: The realm the user's second factors are kept under, so two
            firewalls whose users' identifiers overlap never share them.
        throttling: How many codes an account's pending sign-in may submit
            before the rest are refused — on unless told otherwise, and
            needing a secret the application supplies; ``None`` counts no
            code at all, and leaves the step to the guesses of whoever holds
            a password.
        success_handler: The application's own service type answering a
            finished sign-in, or ``None`` for the default.
        failure_handler: The application's own service type answering a code
            that failed, or ``None`` for the default.
        authentication_required_handler: The application's own service type
            answering a sign-in that still owes a code, or ``None`` for the
            default. Any lifetime: a denial is answered per call.

    Raises:
        InvalidConfigurationError: When a path, a field name, the forgery
            token's id or the realm is empty, the pending lifetime is not
            positive, or the default target is neither a path opening with
            one ``/`` nor an absolute ``http(s)`` URL.
    """

    check_path: str = "/2fa_check"
    auth_form_path: str = "/2fa"
    post_only: bool = True
    default_target_path: str = "/"
    always_use_default_target_path: bool = False
    auth_code_parameter_name: str = "_auth_code"
    trusted_parameter_name: str = "_trusted"
    remember_me_sets_trusted: bool = False
    multi_factor: bool = False
    prepare_on_login: bool = False
    prepare_on_access_denied: bool = False
    enable_csrf: bool = False
    csrf_parameter: str = "_csrf_token"
    csrf_token_id: str = "two_factor"  # noqa: S105 -- the default id of the form's forgery token, not a credential
    json: bool = False
    pending_lifetime: int = 600
    realm: str = "default"
    throttling: TwoFactorThrottlingConfig | None = field(
        default_factory=TwoFactorThrottlingConfig,
    )
    success_handler: type | None = None
    failure_handler: type | None = None
    authentication_required_handler: type | None = None

    def __post_init__(self) -> None:
        """Refuse a setting that names nothing, and a pending sign-in that cannot last."""
        # Compared, never tested for truth: a value read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        for setting, value in (
            ("check_path", self.check_path),
            ("auth_form_path", self.auth_form_path),
            ("default_target_path", self.default_target_path),
            ("auth_code_parameter_name", self.auth_code_parameter_name),
            ("trusted_parameter_name", self.trusted_parameter_name),
            ("csrf_parameter", self.csrf_parameter),
            ("csrf_token_id", self.csrf_token_id),
            ("realm", self.realm),
        ):
            if value == "":
                raise InvalidConfigurationError(
                    f'The second step\'s "{setting}" must not be empty.',
                )
        target = self.default_target_path
        if not is_configured_redirect_target(target):
            raise InvalidConfigurationError(
                f'The second step\'s "default_target_path" {target!r} is neither a path opening '
                'with one "/" nor an absolute http(s) URL.',
            )
        if self.pending_lifetime < 1:
            raise InvalidConfigurationError(
                f'The second step\'s "pending_lifetime" is {self.pending_lifetime}; a pending '
                "sign-in must last at least a second.",
            )
