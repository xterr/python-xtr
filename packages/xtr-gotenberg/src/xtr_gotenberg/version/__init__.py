"""The version of the Gotenberg server, and which versions this library talks to.

A :class:`VersionFetcherInterface` says which release the server runs: a
:class:`StaticVersionFetcher` from the application's configuration, or an
:class:`HttpVersionFetcher` asking the server once. :mod:`.version_policy` decides what
that release means — refused below Gotenberg 9, a warning below the pinned release — and a
:class:`CheckedVersionFetcher` applies it to each version another fetcher gives, once.
"""

from __future__ import annotations

from .checked_version_fetcher import CheckedVersionFetcher
from .http_version_fetcher import HttpVersionFetcher
from .static_version_fetcher import StaticVersionFetcher
from .version_fetcher_interface import VersionFetcherInterface

__all__ = [
    "CheckedVersionFetcher",
    "HttpVersionFetcher",
    "StaticVersionFetcher",
    "VersionFetcherInterface",
]
