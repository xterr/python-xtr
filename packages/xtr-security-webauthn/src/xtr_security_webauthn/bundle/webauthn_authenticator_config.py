"""A firewall's passkey sign-in: its paths, its profiles and its answers."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime.
from dataclasses import dataclass, field

from xtr_security.bundle import is_configured_redirect_target

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.user_identifier_normalizer_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    UserIdentifierNormalizerInterface,
)
from xtr_security_webauthn.user_verification_requirement import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    UserVerificationRequirement,
)

from .options_throttling_config import OptionsThrottlingConfig

__all__ = ["WebauthnAuthenticatorConfig"]


@dataclass(frozen=True, slots=True)
class WebauthnAuthenticatorConfig:
    """Signs a firewall's users in with a passkey.

    A script asks ``options_path`` for the options of a sign-in — for a
    username typed, or none — hands them to the browser, and posts the
    browser's answer to ``check_path``. With ``login_path``, an
    unauthenticated request is sent to that page; without it, it is answered
    ``401`` in JSON, for a script to start the sign-in itself.

    Attributes:
        options_path: Where a sign-in's options are asked for.
        check_path: Where the browser's answer is posted.
        login_path: The page an unauthenticated request is sent to, or
            ``None`` to answer it ``401`` in JSON.
        request_profile: The request profile a sign-in's options are made of.
        creation_profile: The creation profile this firewall's registrations
            are made of.
        user_verification: Whether the authenticator must verify its user,
            over the request profile's; ``None`` keeps the profile's.
        realm: The realm the firewall's users' passkeys are kept under.
        identifier_normalizer: The rule turning a username typed into the
            identifier the user provider loads, or ``None`` to take it as
            typed.
        remember_me: Whether a passkey sign-in may ask the firewall's
            remember-me for a cookie. Off: a remembered sign-in outlives the
            passkey it started with.
        options_throttling: How each client's requests for options are
            counted, or ``None`` not to count them.
        success_answer: The service type answering a sign-in — the family's
            success-answer contract — or ``None`` to answer in JSON. It is
            answered through the family's wrapper, which takes its lifetime,
            handed the target settings and the firewall's name, and finds the
            page kept for the return
            trip still on the session: one that follows it checks it with
            ``is_same_origin`` and removes it.
        failure_answer: The service type answering a refusal — the family's
            failure-answer contract — or ``None`` to answer in JSON; answered
            through the family's wrapper, handed empty options.
        default_target_path: Where the JSON answer sends a sign-in no page
            was kept for — a path, or an absolute URL such as the origin of a
            single-page application served apart from the sign-in. It is the
            application's own word, so unlike a kept page it may leave the
            request's origin.
        always_use_default_target_path: Whether the JSON answer always names
            ``default_target_path``, whatever page the sign-in was heading for.

    Raises:
        InvalidConfigurationError: When a path, the realm or a profile names
            nothing, the options and check paths overlap, or the default target
            is neither a path opening with one ``/`` nor an absolute
            ``http(s)`` URL.
    """

    options_path: str = "/login/passkey/options"
    check_path: str = "/login/passkey/check"
    login_path: str | None = None
    request_profile: str = "default"
    creation_profile: str = "default"
    user_verification: UserVerificationRequirement | None = None
    realm: str = "default"
    identifier_normalizer: type[UserIdentifierNormalizerInterface] | None = None
    remember_me: bool = False
    options_throttling: OptionsThrottlingConfig | None = field(
        default_factory=OptionsThrottlingConfig
    )
    success_answer: type | None = None
    failure_answer: type | None = None
    default_target_path: str = "/"
    always_use_default_target_path: bool = False

    def __post_init__(self) -> None:
        """Refuse a setting naming nothing, and paths a request could take for each other."""
        # Compared, never tested for truth: a value read from the environment
        # is a placeholder until the service needing it is built.
        for setting, value in (
            ("options_path", self.options_path),
            ("check_path", self.check_path),
            ("login_path", self.login_path),
            ("realm", self.realm),
            ("request_profile", self.request_profile),
            ("creation_profile", self.creation_profile),
            ("default_target_path", self.default_target_path),
        ):
            if value == "":
                raise InvalidConfigurationError(f'The setting "{setting}" names nothing.')
        target = self.default_target_path
        if not is_configured_redirect_target(target):
            raise InvalidConfigurationError(
                f'The setting "default_target_path" {target!r} is neither a path opening with '
                'one "/" nor an absolute http(s) URL: the sign-in answer hands it to the '
                "page, which navigates to it."
            )
        if _overlap(self.options_path, self.check_path):
            raise InvalidConfigurationError(
                f'The settings "options_path" ({self.options_path}) and "check_path" '
                f"({self.check_path}) overlap; give each a path of its own."
            )


def _overlap(first: str, second: str) -> bool:
    """Tell whether one path is the other, or lies under it."""
    first_base, second_base = first.rstrip("/"), second.rstrip("/")
    return (
        first_base == second_base
        or first_base.startswith(second_base + "/")
        or second_base.startswith(first_base + "/")
    )
