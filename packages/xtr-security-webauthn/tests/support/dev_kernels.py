"""A kernel as a service tells it: an environment and a project directory a test chooses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_dependency_injection.diagnostics import KernelReport

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["DevKernel"]


@final
@dataclass(frozen=True, slots=True)
class DevKernel:
    """The kernel of the passkey application, built for ``environment`` over ``project_dir``.

    Attributes:
        project_dir: Where the project lives: a test's own directory.
        environment: The environment it was built for.
    """

    project_dir: Path
    environment: str = "dev"

    @property
    def name(self) -> str:
        """Return the application's name."""
        return "passkey_app"

    @property
    def package(self) -> str:
        """Return the application package."""
        return "tests.fixtures.passkey_app"

    @property
    def debug(self) -> bool:
        """Return true: dev and test run in debug mode."""
        return True

    @property
    def bundles(self) -> tuple[str, ...]:
        """Return the bundles a passkey application runs."""
        return ("kernel", "webauthn", "console")

    @property
    def report(self) -> KernelReport:
        """Return an empty report: nothing reads it here."""
        return KernelReport()
