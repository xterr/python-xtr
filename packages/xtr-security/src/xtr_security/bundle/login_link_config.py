"""A login-link authenticator, described as inert data.

A link mailed to a user is signed — over the user's covered properties,
until a lifetime from when it was minted — and the request that follows it is
the login it carries. The secret the link is signed with is the
application's to supply: the bundle builds and boots without it, and the
handler that needs it fails naming it the first time it is asked for.
"""

from __future__ import annotations

from collections.abc import Sequence  # noqa: TC003 -- field type read at runtime
from dataclasses import dataclass

from xtr_security.exception import InvalidConfigurationError

from .is_configured_redirect_target import is_configured_redirect_target

__all__ = ["LoginLinkConfig"]


@dataclass(frozen=True, slots=True)
class LoginLinkConfig:
    """A login-link authenticator: the signed link a request follows to log in.

    Attributes:
        check_path: The literal path a followed link arrives at — required,
            and refused when empty.
        path: The literal path every minted link leads to — required, and
            refused when empty.
        secret: The secret the link's hash is signed with — the
            application's to supply, never generated. Checked where it is
            used: the bundle builds and boots without it, and the handler
            fails naming it the first time it is asked for.
        lifetime: How many seconds a minted link counts until.
        check_post_only: Whether only a POST to the check path is a followed
            link.
        signature_properties: The user properties whose digest the link's
            hash carries, retiring the link when any of them changes.
        success_handler: The application's own success-handler service type,
            or ``None`` for the default redirect by the target ladder.
        failure_handler: The application's own failure-handler service type,
            or ``None`` for the default answer of a failed login.
        max_uses: How many times one link signs in, counted per link in the
            application's rate-limiter ``StorageInterface`` service for as
            long as the link lasts; ``None`` — the default — leaves a link
            usable until it expires. ``1`` makes every link single-use.
        login_path: The application's login page: where a failed link goes
            when no failure path is set, and a page a successful one never
            returns to.
        default_target_path: Where a followed link goes when no target was
            asked for, kept on the session or taken from the referer — a
            path, or an absolute URL such as the origin of a single-page
            application served apart from the login. It is the application's
            own word, so unlike the other targets it may leave the request's
            origin.
        always_use_default_target_path: Whether a followed link always goes
            to ``default_target_path``, whatever page it was heading for.
        target_path_parameter: The parameter — of the query string, or of a
            submitted form — a link may name its target under, followed only
            on the request's own origin.
        use_referer: Whether a followed link returns to the page of the
            request's own origin it came from, when no other target is kept;
            a failed one keeps that page as the return trip's target.
        failure_path: Where a failed link goes, or ``None`` for the login
            page.
        failure_path_parameter: The parameter — of the query string, or of a
            submitted form — a failed link may name its target under, followed
            only on the request's own origin.

    Raises:
        InvalidConfigurationError: When the check path, the link path, the
            login path, the default target, a parameter name or the failure
            path is empty, the default target or the failure path is neither
            a path opening with one ``/`` nor an absolute ``http(s)`` URL, or
            ``max_uses`` is below one.
    """

    check_path: str
    path: str
    secret: str | None = None
    lifetime: int = 600
    check_post_only: bool = False
    signature_properties: Sequence[str] = ("password",)
    success_handler: type | None = None
    failure_handler: type | None = None
    max_uses: int | None = None
    login_path: str = "/login"
    default_target_path: str = "/"
    always_use_default_target_path: bool = False
    target_path_parameter: str = "_target_path"
    use_referer: bool = False
    failure_path: str | None = None
    failure_path_parameter: str = "_failure_path"

    def __post_init__(self) -> None:
        """Refuse a path, a target or a parameter name that names nothing."""
        # Compared, never tested for truth: a path read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        if self.check_path == "":
            raise InvalidConfigurationError(
                "A login link needs the literal check path a followed link arrives at.",
            )
        if self.path == "":
            raise InvalidConfigurationError(
                "A login link needs the literal path every minted link leads to.",
            )
        for setting, value in (
            ("login_path", self.login_path),
            ("default_target_path", self.default_target_path),
            ("target_path_parameter", self.target_path_parameter),
            ("failure_path", self.failure_path),
            ("failure_path_parameter", self.failure_path_parameter),
        ):
            if value == "":
                raise InvalidConfigurationError(
                    f'A login link\'s "{setting}" must not be empty.',
                )
        for setting, value in (
            ("default_target_path", self.default_target_path),
            ("failure_path", self.failure_path),
        ):
            if value is not None and not is_configured_redirect_target(value):
                raise InvalidConfigurationError(
                    f'A login link\'s "{setting}" {value!r} is neither a path opening with '
                    'one "/" nor an absolute http(s) URL.',
                )
        if self.max_uses is not None and self.max_uses < 1:
            raise InvalidConfigurationError(
                f"The login link's max_uses is {self.max_uses}; a link must sign in at least "
                "once, or leave max_uses at None for no limit.",
            )
