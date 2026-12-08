"""Whether a deployment lets users trust a browser, and how that browser's cookie is set."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field
from typing import Final

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.trusted_device import TrustedDevice

__all__ = ["TrustedDeviceConfig"]

#: The cross-site rules a browser knows for a cookie.
_SAME_SITE_VALUES: Final = ("lax", "strict", "none")

#: A cookie name a browser keeps only for a secure cookie sent to this host alone.
_HOST_PREFIX: Final = "__Host-"

#: A cookie name a browser keeps only for a secure cookie.
_SECURE_PREFIX: Final = "__Secure-"


@dataclass(frozen=True, slots=True)
class TrustedDeviceConfig:
    """Whether users may trust a browser to skip the second step, and how it is remembered.

    Off unless switched on. A user who finished a second step and asked to
    trust the browser is given a cookie of two random halves; the server keeps
    a record of the browser — whose it is, until when, under which of the
    user's second factors — and a keyed hash of the cookie's second half, so
    one browser or all of a user's can be forgotten. A later sign-in of the
    same user from that browser skips the second step until the trust ends,
    the user's second factors change, or a re-authentication is asked for.

    The cookie is ``__Host-`` prefixed by default: sent over https only, to
    this host only, on every path. A browser drops a prefixed cookie whose
    attributes promise less than its name, so such a setting is refused here.

    Attributes:
        classname: The class trusted browsers are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractTrustedDevice`'s
            behaviour. The shipped
            :class:`~xtr_security_two_factor.model.TrustedDevice` is enough for
            a deployment needing nothing of its own; one needing columns
            beside the browser names its own class, mapped in a database with
            :class:`~xtr_security_two_factor.persistence.mapping.TrustedDeviceMappingMixin`.
        enabled: Whether users may trust a browser at all. Off, the bundle
            keeps no trusted browser — no repository, no table — and no
            sign-in skips its step for one.
        secret: The secret the cookie's validator is hashed with where it is
            stored — the application's to supply, never generated, 32 bytes
            at least. A tuple
            replaces it without forgetting a browser: the first hashes, every
            one verifies. Checked where it is used: the step builds and boots
            without it, and the manager of the trusted browsers refuses to be
            built naming ``trusted_device.secret``. Left out of the
            configuration's text form.
        lifetime: How many seconds a browser stays trusted — fourteen days
            unless told otherwise. Honouring the browser never extends it.
        cookie_name: The name of the cookie the browser keeps.
        cookie_secure: Whether the cookie travels over https only.
        cookie_same_site: The cookie's cross-site rule: ``"lax"``,
            ``"strict"`` or ``"none"``.
        cookie_path: The path the cookie is sent on.
        cookie_domain: The domain the cookie is sent to; this host alone when
            ``None``.
        signature_properties: Names of the user's properties a trusted browser
            is bound to besides the second factors — ``("password",)`` has a
            changed password retire every browser the user trusted. Only a
            checksum of each value is kept, never the value.
        honored_on_re_authentication: Whether a trusted browser skips the
            second step of a re-authentication too — a sign-in forced again
            by ``prompt=login`` or an exceeded ``max_age``. Off: a sign-in
            asked for afresh proves every factor again.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractTrustedDevice``; when ``lifetime`` is not positive; when
            ``signature_properties`` is one string rather than a tuple; when
            the cookie's name is empty, or prefixed without what the prefix
            asks for — ``__Host-`` a secure cookie on the path ``/`` with no
            domain, ``__Secure-`` a secure one; or when its cross-site rule is
            none of the three.
    """

    classname: type[AbstractTrustedDevice] = field(default=TrustedDevice)
    enabled: bool = False
    secret: str | tuple[str, ...] | None = field(default=None, repr=False)
    lifetime: int = 14 * 86400
    cookie_name: str = "__Host-two_factor_trusted"
    cookie_secure: bool = True
    cookie_same_site: str = "lax"
    cookie_path: str = "/"
    cookie_domain: str | None = None
    signature_properties: tuple[str, ...] = ()
    honored_on_re_authentication: bool = False

    def __post_init__(self) -> None:
        """Refuse a class that is not a trusted browser, and a cookie a browser would drop."""
        _refuse_unless_a_trusted_device(self.classname)
        # A list of secrets reads as the tuple it stands for: the configuration
        # is frozen, and so is what it holds.
        if isinstance(self.secret, list):
            object.__setattr__(self, "secret", tuple(self.secret))
        if isinstance(self.signature_properties, str):
            raise InvalidConfigurationError(
                'The setting "trusted_device.signature_properties" takes a tuple of property '
                'names, not one string: write signature_properties=("password",).',
            )
        if self.lifetime < 1:
            raise InvalidConfigurationError(
                f'The setting "trusted_device.lifetime" is {self.lifetime}; a browser must stay '
                "trusted for at least a second.",
            )
        _refuse_a_cookie_a_browser_drops(self)


def _refuse_a_cookie_a_browser_drops(config: TrustedDeviceConfig) -> None:
    """Refuse a cookie whose name or cross-site rule a browser would not honour.

    Only what is written as text is weighed: a value read from the environment
    is a placeholder until the service needing it is built, and refuses to
    decide.

    Raises:
        InvalidConfigurationError: When the cross-site rule is none a browser
            knows, or the name is empty or prefixed without what its prefix
            asks for.
    """
    same_site = config.cookie_same_site
    if isinstance(same_site, str) and same_site.lower() not in _SAME_SITE_VALUES:  # pyright: ignore[reportUnnecessaryIsInstance] -- a placeholder read from the environment is no string
        raise InvalidConfigurationError(
            f'The setting "trusted_device.cookie_same_site" is {same_site!r}; use "lax", '
            '"strict" or "none".',
        )
    name = config.cookie_name
    if not isinstance(name, str):  # pyright: ignore[reportUnnecessaryIsInstance] -- a placeholder read from the environment is no string
        return
    if name == "":
        raise InvalidConfigurationError(
            'The setting "trusted_device.cookie_name" must not be empty.',
        )
    if name.startswith((_HOST_PREFIX, _SECURE_PREFIX)) and not config.cookie_secure:
        raise InvalidConfigurationError(
            f'The trusted-device cookie "{name}" is prefixed, and a browser keeps a prefixed '
            'cookie only when it is secure: set "trusted_device.cookie_secure" to True, or '
            'rename "trusted_device.cookie_name".',
        )
    if not name.startswith(_HOST_PREFIX):
        return
    if config.cookie_path != "/":
        raise InvalidConfigurationError(
            f'The trusted-device cookie "{name}" is "{_HOST_PREFIX}" prefixed, and a browser '
            'keeps such a cookie only on the path "/": set "trusted_device.cookie_path" to "/", '
            'or rename "trusted_device.cookie_name".',
        )
    if config.cookie_domain is not None:
        raise InvalidConfigurationError(
            f'The trusted-device cookie "{name}" is "{_HOST_PREFIX}" prefixed, and a browser '
            'keeps such a cookie only for this host: leave "trusted_device.cookie_domain" unset, '
            'or rename "trusted_device.cookie_name".',
        )


def _refuse_unless_a_trusted_device(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying a trusted browser's behaviour.

    Takes a plain object on purpose: the field's annotation says what a trusted
    browser class is, but a configuration is written in an application that
    may never be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractTrustedDevice``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractTrustedDevice):
        raise InvalidConfigurationError(
            f'The setting "trusted_device.classname" is {configured!r}, which is not a subclass '
            f"of {AbstractTrustedDevice.__module__}.{AbstractTrustedDevice.__qualname__}; a "
            "trusted browser class carries that base's behaviour.",
        )
