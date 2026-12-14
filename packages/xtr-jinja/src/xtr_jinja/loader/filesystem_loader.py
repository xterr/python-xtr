"""Finds a template by name in the directories registered for its namespace."""

from __future__ import annotations

import posixpath
from pathlib import Path
from typing import TYPE_CHECKING, Final, final, override

from jinja2 import BaseLoader, TemplateNotFound
from jinja2.loaders import split_template_path

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from jinja2 import Environment

__all__ = ["FilesystemLoader"]


@final
class FilesystemLoader(BaseLoader):
    """Loads templates from directories grouped into namespaces.

    ``"@<namespace>/<path>"`` names a template of that namespace; any name without the
    leading ``@`` belongs to :attr:`MAIN_NAMESPACE`. A namespace's directories are searched
    in order and the first one holding the file wins, so a directory placed first overrides
    the ones after it — that is how an application's copy of a bundle template shadows the
    bundle's own.

    Registering a directory reads nothing from disk: one that does not exist yet is skipped
    while a template is looked up and searched as soon as it appears, so a container can
    register every place a template may live without touching the disk while it is built.

    A name climbing out of its directory with ``..``, an absolute path, or a name holding a
    NUL byte is never found, whatever is on disk, so a name built from untrusted input
    cannot reach a file outside the template directories.
    """

    __slots__ = ("_encoding", "_paths", "_root_path")

    MAIN_NAMESPACE: Final = "__main__"

    def __init__(
        self, paths: Sequence[str] = (), root_path: str | None = None, encoding: str = "utf-8"
    ) -> None:
        """Create a loader searching ``paths`` for names without a namespace.

        Args:
            paths: The directories of the main namespace, in the order they are searched.
            root_path: The directory a relative path is resolved against — the project's.
                Without it, a relative path is resolved against the working directory at
                the time a template is looked up.
            encoding: The encoding template files are read with.
        """
        self._paths: dict[str, list[str]] = {}
        self._root_path = Path(root_path) if root_path is not None else Path()
        self._encoding = encoding
        if paths:
            self.set_paths(paths)

    def get_paths(self, namespace: str = MAIN_NAMESPACE) -> list[str]:
        """Return the directories of ``namespace``, in the order they are searched."""
        return list(self._paths.get(namespace, ()))

    def get_namespaces(self) -> list[str]:
        """Return every registered namespace, in the order it was first registered."""
        return list(self._paths)

    def set_paths(self, paths: Sequence[str], namespace: str = MAIN_NAMESPACE) -> None:
        """Replace the directories of ``namespace`` with ``paths``, searched in that order."""
        self._paths[namespace] = list(paths)

    def add_path(self, path: str, namespace: str = MAIN_NAMESPACE) -> None:
        """Search ``path`` after every directory ``namespace`` already has."""
        self._paths.setdefault(namespace, []).append(path)

    def prepend_path(self, path: str, namespace: str = MAIN_NAMESPACE) -> None:
        """Search ``path`` before every directory ``namespace`` already has, overriding them."""
        self._paths.setdefault(namespace, []).insert(0, path)

    def exists(self, name: str) -> bool:
        """Return whether ``name`` resolves to a template file, without reading it."""
        try:
            _ = self._find(name)
        except TemplateNotFound:
            return False
        return True

    @override
    def get_source(
        self, environment: Environment, template: str
    ) -> tuple[str, str, Callable[[], bool]]:
        """Return the source of ``template``, its file, and whether that file is unchanged.

        The template counts as changed once its file is modified or removed, so an
        environment reloading changed templates picks up an edit without a restart.

        Raises:
            TemplateNotFound: When the name is malformed or unsafe, names a namespace with
                no directory, or no directory of its namespace holds the file.
        """
        del environment
        filename = self._find(template)
        source = filename.read_text(self._encoding)
        modified = filename.stat().st_mtime

        def uptodate() -> bool:
            try:
                return filename.stat().st_mtime == modified
            except OSError:
                return False

        return source, str(filename), uptodate

    @override
    def list_templates(self) -> list[str]:
        """Return the name of every template file, sorted, each name once.

        A template of a namespace is listed as ``"@<namespace>/<path>"`` and one of the main
        namespace by its bare path; a directory that does not exist lists nothing.
        """
        found: set[str] = set()
        for namespace, paths in self._paths.items():
            prefix = "" if namespace == self.MAIN_NAMESPACE else f"@{namespace}/"
            for path in paths:
                directory = self._root_path / path
                for parent, _, filenames in directory.walk():
                    found.update(
                        prefix + (parent / filename).relative_to(directory).as_posix()
                        for filename in filenames
                    )
        return sorted(found)

    def _find(self, template: str) -> Path:
        """Return the file ``template`` resolves to: the first directory holding it wins."""
        namespace, name = self.MAIN_NAMESPACE, template
        if template.startswith("@"):
            namespace, separator, name = template[1:].partition("/")
            if not separator:
                raise TemplateNotFound(
                    template, f"{template!r} names no template; expected '@<namespace>/<path>'"
                )
        if "\0" in name or name.startswith("/") or ".." in name.split("/"):
            raise TemplateNotFound(template, f"{template!r} reaches outside its directories")
        pieces = split_template_path(name)
        paths = self._paths.get(namespace, [])
        for path in paths:
            # Joined as a POSIX path, a piece such as "C:" cannot switch drives on Windows.
            candidate = Path(posixpath.join(self._root_path / path, *pieces))
            if candidate.is_file():
                return candidate
        searched = ", ".join(paths) if paths else "no directory"
        raise TemplateNotFound(
            template, f"{template!r} was not found (namespace {namespace!r}, searched {searched})"
        )
