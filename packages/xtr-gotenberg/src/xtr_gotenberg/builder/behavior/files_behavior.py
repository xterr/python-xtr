"""The files a route works on: the documents it converts, the PDFs it edits."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import replace
from typing import TYPE_CHECKING, Final, Self, assert_never

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node, normalize_payload
from xtr_gotenberg.enumeration import FileOrder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

from ._upload import upload

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from xtr_http_client_contracts import MultipartFile

    from ._upload import FileSource

__all__ = ["FilesBehavior"]

_FILES: Final = "files"

# Each counts as files to work on: an archive's entries are unpacked as if uploaded under
# ``files``, and a download is stored as if it had been uploaded.
_FILE_GIVING_FIELDS: Final = (_FILES, "archives", "downloadFrom")

# Up to this many accepted extensions are listed when a file is refused.
_LISTED_EXTENSIONS: Final = 10


class FilesBehavior(BuilderInterface, ABC):
    """The files a route works on, sent under ``files`` in the order the builder chose.

    Gotenberg keys each file by its name, and works on them in the order of their names, numbers
    in a name compared as numbers — never in the order they were sent. To keep the order the
    builder was given them in, :meth:`sort_files_by_call` sends each file under its name
    prefixed with its rank (``000001-``), which only renames the upload: the file on disk is
    left as it is, and so are the files a stage reads.

    A builder mixing this in says which files its route takes in
    :attr:`_allowed_file_extensions`, and calls :meth:`_require_files` from its
    ``_validate()`` when its route cannot do without a file.
    """

    # Instance state set by file_order(); until then, a builder takes Gotenberg's own order.
    _file_order: FileOrder = FileOrder.BY_NAME

    def files(self, *sources: FileSource) -> Self:
        """Give the files to work on, in place of any given before.

        Each is sent under the name Gotenberg keys it by: its last segment, its control
        characters dropped, composed to NFC. A path is found now and read only when the
        request is sent; finding it looks at the file system on the calling thread: from a
        coroutine, call this through :func:`asyncio.to_thread`.

        Args:
            *sources: The files: a path, as text or an ``os.PathLike``, a
                :class:`~xtr_http_client_contracts.MultipartFile`, or a name with its bytes.
                None at all sends no file.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a source is none of these, a path names no
                file, or a file has no name left once sanitized, has an extension the route
                does not take, or shares its name with another — Gotenberg could not tell them
                apart. The files given before are then kept.
        """
        uploads = tuple(upload(source) for source in sources)
        self._check_extensions(uploads)
        names = Counter(file.filename for file in uploads)
        shared = sorted(name for name, count in names.items() if count > 1)
        if shared:
            raise InvalidBuilderConfigurationError(
                "Gotenberg keys each file by its name, and more than one file is named "
                f"{', '.join(map(repr, shared))}: give each file a name of its own"
            )
        if uploads:
            self.get_body_bag().set(_FILES, uploads)
        else:
            self.get_body_bag().unset(_FILES)
        return self

    @configuration_node
    def file_order(self, order: FileOrder) -> Self:
        """Say whether the files are worked on by name, or in the order they were given.

        Args:
            order: :attr:`FileOrder.BY_NAME`, Gotenberg's own, or :attr:`FileOrder.BY_CALL`.

        Returns:
            This builder.
        """
        self._file_order = order
        return self

    def sort_files_by_name(self) -> Self:
        """Have the files worked on in the order of their names, as Gotenberg sorts them.

        The default.

        Returns:
            This builder.
        """
        return self.file_order(FileOrder.BY_NAME)

    def sort_files_by_call(self) -> Self:
        """Have the files worked on in the order they were given to :meth:`files`.

        Returns:
            This builder.
        """
        return self.file_order(FileOrder.BY_CALL)

    @property
    @abstractmethod
    def _allowed_file_extensions(self) -> frozenset[str]:
        """The extensions of the files the route works on, lower-cased with their dot."""

    def _require_files(self) -> None:
        """Refuse a request giving the route no file to work on.

        A file is given by :meth:`files`, or as the entry of an archive or a download, which
        Gotenberg takes as if it had been uploaded.

        Raises:
            MissingRequiredFieldError: When the request gives no file in any of these ways.
        """
        bag = self.get_body_bag()
        if all(bag.get(field) is None for field in _FILE_GIVING_FIELDS):
            raise MissingRequiredFieldError(
                "The route needs a file to work on: give one with files(), archives() or "
                "download_from()"
            )

    def _check_extensions(self, uploads: Iterable[MultipartFile]) -> None:
        """Refuse a file whose extension the route does not take, in any case.

        Raises:
            InvalidBuilderConfigurationError: Naming the files refused, and what is taken.
        """
        allowed = self._allowed_file_extensions
        refused = [file.filename for file in uploads if _extension(file.filename) not in allowed]
        if not refused:
            return
        # A long allow-list (the office route takes over a hundred) would bury the file named.
        given = ", ".join(map(repr, refused))
        if len(allowed) > _LISTED_EXTENSIONS and len(refused) == 1:
            message = f"The route does not take {given}: its extension is not one it reads"
        elif len(allowed) > _LISTED_EXTENSIONS:
            message = f"The route takes none of {given}: their extensions are not ones it reads"
        else:
            message = f"The route takes {', '.join(sorted(allowed))} files only; {given} given"
        raise InvalidBuilderConfigurationError(message)

    @normalize_payload(_FILES)
    def _normalize_files(
        self, field: str, files: tuple[MultipartFile, ...]
    ) -> Iterator[tuple[str, object]]:
        """Send each file, under its name or ranked by its place, as the order chosen says."""
        match self._file_order:
            case FileOrder.BY_NAME:
                for file in files:
                    yield field, file
            case FileOrder.BY_CALL:
                for rank, file in enumerate(files, start=1):
                    yield field, replace(file, filename=f"{rank:06d}-{file.filename}")
            case _:  # pragma: no cover -- exhaustive over FileOrder
                assert_never(self._file_order)


def _extension(name: str) -> str:
    """Return the extension of ``name``, lower-cased with its dot, as Gotenberg reads it."""
    _, dot, extension = name.rpartition(".")
    return f".{extension}".lower() if dot else ""
