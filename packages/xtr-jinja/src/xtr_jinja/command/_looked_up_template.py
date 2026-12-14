"""A template name ``debug:jinja`` looks up, and what the loader finds for it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_jinja.loader import FilesystemLoader

from ._project_paths import ProjectPaths, close_matches

__all__ = ["LookedUpTemplate"]


@final
@dataclass(frozen=True, slots=True)
class LookedUpTemplate:
    """A template name, the files it matches, and the directories of its namespace.

    Attributes:
        name: The template name looked up.
        namespace: The namespace it reads from.
        files: Every file it matches, relative to the project; the first is the one loaded.
        loader_paths: The directories of its namespace, relative to the project; empty when no
            directory is registered for it.
        loader: The loader it was looked up in.
        paths: The loader's directories, as they are shown.
    """

    name: str
    namespace: str
    files: list[str]
    loader_paths: dict[str, list[str]]
    loader: FilesystemLoader
    paths: ProjectPaths

    @classmethod
    def find(
        cls, name: str, loader: FilesystemLoader, paths: ProjectPaths
    ) -> LookedUpTemplate | None:
        """Look ``name`` up in ``loader``; ``None`` when it names a namespace and no path."""
        namespace = FilesystemLoader.MAIN_NAMESPACE
        if name.startswith("@"):
            namespace, _, path = name[1:].partition("/")
            if not path:
                return None
        return cls(
            name=name,
            namespace=namespace,
            files=[paths.relative(file) for file in loader.find_all_templates(name)],
            loader_paths=paths.of(namespace),
            loader=loader,
            paths=paths,
        )

    def described(self) -> dict[str, object]:
        """Return the files and the namespace's directories, as a tool reads them."""
        described: dict[str, object] = {}
        if self.files:
            described["matched_file"] = self.files[0]
            if len(self.files) > 1:
                described["overridden_files"] = self.files[1:]
        else:
            described["matched_file"] = self.not_found()
        described["loader_paths"] = self.loader_paths
        return described

    def not_found(self) -> str:
        """Say that the name matches no file."""
        return f'Template name "{self.name}" not found'

    def close_names(self) -> list[str]:
        """Return the template names of the same namespace closest to this one.

        Compared without the namespace, which every one of them shares.
        """
        prefix = self._prefix()
        paths = [
            name.removeprefix(prefix)
            for name in self.loader.list_templates()
            if name.startswith(prefix) and (prefix or not name.startswith("@"))
        ]
        return [
            f"{prefix}{close}" for close in close_matches(self.name.removeprefix(prefix), paths)
        ]

    def unconfigured(self) -> str:
        """Say that no directory is registered for the namespace."""
        if self.namespace == FilesystemLoader.MAIN_NAMESPACE:
            return "No template paths configured for your application"
        return f'No template paths configured for "@{self.namespace}" namespace'

    def close_namespaces(self) -> list[str]:
        """Return the registered namespaces closest to this one, as a template names them."""
        if self.namespace == FilesystemLoader.MAIN_NAMESPACE:
            return []
        namespaces = self.loader.get_namespaces()
        return [f"@{close}" for close in close_matches(self.namespace, namespaces)]

    def _prefix(self) -> str:
        """Return what every name of the namespace starts with; nothing for the main one."""
        if self.namespace == FilesystemLoader.MAIN_NAMESPACE:
            return ""
        return f"@{self.namespace}/"
