"""A provider's connection string, split into its parts."""

from __future__ import annotations

from typing import final, override
from urllib.parse import parse_qsl, unquote, urlsplit

from xtr_translation.exception import InvalidArgumentError, MissingRequiredOptionError

__all__ = ["Dsn"]

_MASK = "****"


@final
class Dsn:
    """A provider DSN — ``scheme://user:password@host:port/path?option=value``.

    The scheme picks the provider factory, the host names the service (``default`` where the
    service has only one), and the query carries the provider's options. The user and password
    are percent-decoded; an empty one reads as ``None``.

    ``str()`` and ``repr()`` never show a credential: the user and password become ``****``,
    and so does every option value, as a token is as often an option as a password. The DSN as
    written stays in :attr:`original_dsn`, for the provider to connect with.

    Example:
        >>> dsn = Dsn("service://key:secret@default?project=docs")
        >>> dsn.password, dsn.get_required_option("project")
        ('secret', 'docs')
        >>> str(dsn)
        'service://****@default?project=****'
    """

    __slots__ = (
        "_host",
        "_options",
        "_original_dsn",
        "_password",
        "_path",
        "_port",
        "_scheme",
        "_user",
    )

    def __init__(self, dsn: str) -> None:
        """Split ``dsn`` into its parts.

        Args:
            dsn: The DSN, as configured.

        Raises:
            InvalidArgumentError: If the DSN does not parse, or has no scheme or no host. The
                message never quotes the DSN.
        """
        self._original_dsn = dsn
        try:
            parts = urlsplit(dsn)
            port = parts.port
        except ValueError:
            raise InvalidArgumentError("The translation provider DSN is invalid.") from None
        if not parts.scheme:
            raise InvalidArgumentError("The translation provider DSN must contain a scheme.")
        if not (parts.netloc or parts.path or parts.query):
            raise InvalidArgumentError("The translation provider DSN is invalid.")
        user_info, _, host_port = parts.netloc.rpartition("@")
        host = (
            host_port[: host_port.index("]") + 1]
            if host_port.startswith("[")
            else host_port.partition(":")[0]
        )
        if not host:
            raise InvalidArgumentError(
                'The translation provider DSN must contain a host (use "default" by default).'
            )
        user, _, password = user_info.partition(":")
        self._scheme = parts.scheme
        self._host = host
        self._user = unquote(user) or None
        self._password = unquote(password) or None
        self._port = port
        self._path = parts.path or None
        self._options = dict(parse_qsl(parts.query, keep_blank_values=True))

    @property
    def scheme(self) -> str:
        """The scheme, lowercased: what picks the provider factory."""
        return self._scheme

    @property
    def host(self) -> str:
        """The host, as written."""
        return self._host

    @property
    def user(self) -> str | None:
        """The user, decoded, or ``None`` when there is none."""
        return self._user

    @property
    def password(self) -> str | None:
        """The password, decoded, or ``None`` when there is none."""
        return self._password

    @property
    def path(self) -> str | None:
        """The path, from its leading ``/``, or ``None`` when there is none."""
        return self._path

    @property
    def options(self) -> dict[str, str]:
        """Every query option, in the order written; a repeated option keeps its last value."""
        return dict(self._options)

    @property
    def original_dsn(self) -> str:
        """The DSN as given, credentials included: never log it."""
        return self._original_dsn

    def get_port(self, default: int | None = None) -> int | None:
        """Return the port, or ``default`` when the DSN names none."""
        return default if self._port is None else self._port

    def get_option(self, key: str, default: str | None = None) -> str | None:
        """Return the option ``key``, or ``default`` when the DSN does not set it."""
        return self._options.get(key, default)

    def get_required_option(self, key: str) -> str:
        """Return the option ``key``, which the provider cannot work without.

        Raises:
            MissingRequiredOptionError: If the option is absent or blank.
        """
        value = self._options.get(key)
        if value is None or not value.strip():
            raise MissingRequiredOptionError(key)
        return value

    @override
    def __str__(self) -> str:
        credentials = f"{_MASK}@" if self._user is not None or self._password is not None else ""
        port = "" if self._port is None else f":{self._port}"
        query = "&".join(f"{key}={_MASK}" for key in self._options)
        query = f"?{query}" if query else ""
        return f"{self._scheme}://{credentials}{self._host}{port}{self._path or ''}{query}"

    @override
    def __repr__(self) -> str:
        return f"Dsn({str(self)!r})"
