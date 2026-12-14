"""A compiled-template cache on disk whose entries belong to one environment configuration."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING, final, override

from jinja2 import FileSystemBytecodeCache

if TYPE_CHECKING:
    from jinja2.bccache import Bucket

__all__ = ["SaltedFileSystemBytecodeCache"]


@final
class SaltedFileSystemBytecodeCache(FileSystemBytecodeCache):
    """Keeps compiled templates in a directory, keyed by template and configuration.

    The engine's own key covers the template name and file only, so code compiled with
    one set of options would be loaded by an environment configured differently. Every
    key here is salted — usually with :func:`~xtr_jinja.cache.environment_salt` — so
    environments sharing a directory never load each other's code.

    The directory is created the first time a template is written, not when the cache is
    built: an application that renders nothing never touches the disk, and one whose
    cache directory was cleared while running recreates it.
    """

    __slots__ = ("_salt",)

    def __init__(self, directory: str, salt: str) -> None:
        """Cache compiled templates in ``directory`` under keys salted with ``salt``.

        Args:
            directory: Where compiled templates are written; created on first write.
            salt: What sets this cache's entries apart from any other configuration's.
        """
        super().__init__(directory)
        self._salt = salt

    @override
    def get_cache_key(self, name: str, filename: str | None = None) -> str:
        """Return the engine's key for this template, salted with this cache's configuration."""
        key = super().get_cache_key(name, filename)
        return hashlib.sha256(f"{self._salt}{key}".encode()).hexdigest()

    @override
    def dump_bytecode(self, bucket: Bucket) -> None:
        """Write a compiled template, creating the directory first if it is missing."""
        Path(self.directory).mkdir(parents=True, exist_ok=True)
        super().dump_bytecode(bucket)

    @override
    def clear(self) -> None:
        """Remove every compiled template; a directory never written to has none."""
        if Path(self.directory).is_dir():
            super().clear()
