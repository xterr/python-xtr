"""The ZIP archives Gotenberg unpacks, their entries counting as files sent with the request."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import normalize_payload

from ._upload import upload

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_http_client_contracts import MultipartFile

    from ._upload import FileSource

__all__ = ["ArchivesBehavior"]

_ARCHIVES: Final = "archives"


class ArchivesBehavior(BuilderInterface, ABC):
    """ZIP archives sent under ``archives``, which Gotenberg unpacks before the route runs.

    Each entry counts as a file uploaded under ``files``, keyed by its own name: many files go
    as one upload. The archive's own name keys nothing, so two archives may share it.
    Gotenberg reads an archive by its content, whatever its name ends with.
    """

    def archives(self, *sources: FileSource) -> Self:
        """Give the archives to unpack, in place of any given before.

        A path is found now, on the calling thread, and read only when the request is sent.

        Args:
            *sources: The archives: a path, as text or an ``os.PathLike``, a
                :class:`~xtr_http_client_contracts.MultipartFile`, or a name with its bytes.
                None at all sends no archive.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a source is none of these, a path names no
                file, or an archive has no name left once sanitized. The archives given before
                are then kept.
        """
        archives = tuple(upload(source) for source in sources)
        if archives:
            self.get_body_bag().set(_ARCHIVES, archives)
        else:
            self.get_body_bag().unset(_ARCHIVES)
        return self

    @normalize_payload(_ARCHIVES)
    def _normalize_archives(
        self, field: str, archives: tuple[MultipartFile, ...]
    ) -> Iterator[tuple[str, object]]:
        """Send each archive as a part of its own under ``archives``."""
        for archive in archives:
            yield field, archive
