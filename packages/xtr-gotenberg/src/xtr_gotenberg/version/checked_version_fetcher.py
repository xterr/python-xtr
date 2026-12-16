"""A version fetcher whose versions were checked against what this library talks to."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .version_fetcher_interface import VersionFetcherInterface
from .version_policy import check

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.value_object.version import Version

__all__ = ["CheckedVersionFetcher"]


@final
class CheckedVersionFetcher(VersionFetcherInterface):
    """Hands back the version another fetcher gives, once it passed :mod:`.version_policy`.

    A builder lives for one document, so it cannot tell whether the server's version was
    looked at before. This fetcher lives as long as the application and remembers: a version
    is checked the first time it is handed back, and not again while the server keeps
    reporting it. A server older than the pinned release is thus reported once, not once per
    document, while one this library cannot talk to is refused every time.
    """

    __slots__ = ("_checked", "_logger", "_version_fetcher")

    def __init__(
        self,
        version_fetcher: VersionFetcherInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Check the versions ``version_fetcher`` gives; nothing is asked for yet.

        Args:
            version_fetcher: Where the server's version comes from.
            logger: Where a server older than the pinned release is reported. ``None``
                reports nothing.
        """
        self._version_fetcher = version_fetcher
        self._logger = logger
        self._checked: Version | None = None

    @override
    async def get(self) -> Version:
        """Return the version of the Gotenberg server, checked.

        Raises:
            VersionCompatibilityError: When the server is older than the oldest release this
                library talks to.
        """
        version = await self._version_fetcher.get()
        if version != self._checked:
            check(version, self._logger)
            # Kept only once it passed, so a refused version is refused again next time.
            self._checked = version

        return version
