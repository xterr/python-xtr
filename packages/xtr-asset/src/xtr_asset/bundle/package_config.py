"""How one asset package is versioned, where it is served from, and how it is delivered."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, Literal

from xtr_asset._base_url import names_a_host
from xtr_asset.exception import InvalidConfigurationError

__all__ = ["PackageConfig"]

_ORIGIN: Final = re.compile(r"^https?://[^/?#\s]+$", re.IGNORECASE)
"""A scheme, a host and a port at most: what a dev server URL is prefixed with."""


@dataclass(frozen=True, slots=True)
class PackageConfig:
    """One asset package: how its paths are versioned, placed and, optionally, delivered.

    A Vite build the application serves itself, with the dev server used while
    developing:

    ```python
    PackageConfig(
        manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
        root="%kernel.project_dir%/frontend/dist",
        url_prefix="/build",
        cache="immutable",
        dev_server="http://localhost:5173",
    )
    ```

    The files of a Vite build's ``public/`` directory keep their names, so no
    manifest names them: serve them through a second package, with the same
    ``root`` under another ``url_prefix``, and an ``allow`` list of the files
    it may hand out.

    A path relative to no directory — ``manifest`` or ``root`` — is read from
    the project directory.

    Attributes:
        manifest: The manifest the build wrote; its files are the versioned
            paths. ``None`` versions with ``version``, or not at all.
        manifest_format: ``"vite"`` for a Vite manifest, ``"flat"`` for a
            plain map of each path to its built file.
        version: One version every path gets, for files a build does not
            name after their content.
        version_format: How ``version`` is added to a path, a
            :meth:`str.format` template with the fields ``path`` and
            ``version``; ``None`` adds it as a query.
        url_prefix: The path the application serves the package under.
        base_urls: The hosts serving the package instead, one picked per path.
        storage: The storage the files are kept in, whose public URLs are
            used instead; needs the storage bundle.
        root: The directory the application hands the files out of, under
            ``url_prefix``; ``None`` leaves serving them to someone else.
        cache: How long a browser keeps a delivered file: ``"immutable"``
            for good, for files named after their content; ``"validators"``
            until it changed; ``"no_cache"`` asking every time;
            ``"no_store"`` never.
        allow: Patterns of the files under ``root`` a package with no
            manifest hands out; nothing else is.
        dev_server: The origin of the Vite dev server serving the entries
            while developing, such as ``http://localhost:5173``.
        dev_server_probe_enabled: Whether the dev server is used only once
            it answers, rather than whenever the application runs in debug
            mode.
    """

    manifest: str | None = None
    manifest_format: Literal["vite", "flat"] = "vite"
    version: str | None = None
    version_format: str | None = None
    url_prefix: str = ""
    base_urls: tuple[str, ...] = ()
    storage: str | None = None
    root: str | None = None
    cache: Literal["immutable", "validators", "no_cache", "no_store"] = "validators"
    allow: tuple[str, ...] = ()
    dev_server: str | None = None
    dev_server_probe_enabled: bool = True

    def __post_init__(self) -> None:
        """Refuse settings that contradict each other, or a URL a browser cannot reach.

        Raises:
            InvalidConfigurationError: Naming the setting at fault.
        """
        self._check_versioning()
        self._check_placement()
        self._check_delivery()
        self._check_dev_server()

    def _check_versioning(self) -> None:
        if self.manifest is not None and self.version is not None:
            raise InvalidConfigurationError(
                "version",
                "a package is versioned by its manifest or by a version, never both",
            )
        if self.cache == "immutable" and self.manifest is None:
            raise InvalidConfigurationError(
                "cache",
                "only the files a manifest names are named after their content, so only a "
                "package with a manifest may be kept by browsers for good",
            )

    def _check_placement(self) -> None:
        placements = [
            name
            for name, placed in (
                ("url_prefix", bool(self.url_prefix.strip("/"))),
                ("base_urls", bool(self.base_urls)),
                ("storage", self.storage is not None),
            )
            if placed
        ]
        if len(placements) > 1:
            raise InvalidConfigurationError(
                placements[-1],
                f"{' and '.join(placements)} each say where the package is served from: "
                "set only one of them",
            )
        for base_url in self.base_urls:
            if not names_a_host(base_url):
                raise InvalidConfigurationError(
                    "base_urls",
                    f'"{base_url}" names no host: start it with a scheme and "//", as in '
                    '"https://cdn.example.com", or with "//"',
                )

    def _check_delivery(self) -> None:
        if self.allow and self.manifest is not None:
            raise InvalidConfigurationError(
                "allow",
                "a package with a manifest hands out the files the manifest names; an "
                "allow list is for a package without one",
            )
        if self.root is not None and (
            not self.url_prefix.strip("/") or self.base_urls or self.storage is not None
        ):
            raise InvalidConfigurationError(
                "root",
                "the application hands the files out under the package's url_prefix: set a "
                'url_prefix other than "/", and neither base_urls nor storage',
            )
        if self.allow and self.root is None:
            raise InvalidConfigurationError(
                "allow", "an allow list picks files under root to hand out: set root too"
            )

    def _check_dev_server(self) -> None:
        if self.dev_server is None:
            return
        if self.manifest is None or self.manifest_format != "vite":
            raise InvalidConfigurationError(
                "dev_server",
                "a dev server serves the entries of a Vite build: set manifest, in the "
                '"vite" format',
            )
        if _ORIGIN.match(self.dev_server) is None:
            raise InvalidConfigurationError(
                "dev_server",
                f'"{self.dev_server}" is not an origin: write its scheme, host and port '
                'alone, as in "http://localhost:5173"',
            )
