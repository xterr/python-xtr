"""The second step's library imports none of the edges that sit on top of it.

The providers, the pending token, the listeners, the trusted browsers and the
in-memory stores are built by hand as readily as by the bundle: nothing below
the edges may reach for the security family's bundle, the console or the ORM.
Only the parts that *are* an edge may, and those are the paths named in
``ALLOWED`` — everything else is walked and checked, so a module added
anywhere later is covered without anyone remembering to list it. The web
framework and the container are not among them: the HTTP layer the step plugs
into, xtr-security-http, brings both along whatever the step imports.

Nothing here reaches into another package's private modules either: a module
whose name starts with an underscore is its own package's business, free to
change or go without notice, so the package's code and its tests are read for
an import of one.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

_IMPORT_PACKAGE = "xtr_security_two_factor"
_PACKAGE_ROOT = Path(__file__).resolve().parents[2]
_SOURCE = _PACKAGE_ROOT / "src" / _IMPORT_PACKAGE

#: What a library module must not pull in: the family's bundle the wiring plugs
#: into, the console the commands run in, the ORM only the stored repositories
#: and their mapping know about, and the mailer only the shipped sender of the
#: emailed codes knows about.
FORBIDDEN = (
    "xtr_security",
    "xtr_console",
    "xtr_orm",
    "sqlalchemy",
    "xtr_mailer",
    "xtr_mime",
)

#: The edges allowed to import them, as paths under the import package; a path
#: naming a directory covers every module beneath it.
ALLOWED = (
    "bundle",
    # A console command exists only where xtr-console is installed, and the
    # bundle wires it.
    "command",
    # The one sender of the emailed codes the package ships, which the mailer
    # extra installs.
    "email/mailer",
    "factory",
    "persistence",
    "repository/orm",
)

#: The private modules of other packages the tests may still reach, each with
#: why. xtr-security-http publishes a reader of the session a stateful firewall
#: parks on a request, never a writer: a test parks one the way the context
#: listener does, as the family's other packages' tests do.
TEST_SEAMS = ("xtr_security_http._security_state.security_state_of",)


def _is_edge(relative: str) -> bool:
    """Tell whether a module path under the import package is one of the edges."""
    return any(relative == allowed or relative.startswith(f"{allowed}/") for allowed in ALLOWED)


def _module_name(relative: str) -> str:
    """Return the dotted name a module path under the import package is imported by."""
    parts = relative.removesuffix(".py").split("/")
    if parts[-1] == "__init__":
        _ = parts.pop()
    return ".".join([_IMPORT_PACKAGE, *parts])


def _library_modules() -> tuple[str, ...]:
    """Return every library module of the package, the edges left out."""
    relatives = sorted(path.relative_to(_SOURCE).as_posix() for path in _SOURCE.rglob("*.py"))
    return tuple(_module_name(relative) for relative in relatives if not _is_edge(relative))


LIBRARY_MODULES = _library_modules()


def _private_to_another_package(dotted: str) -> bool:
    """Tell whether ``dotted`` reaches a private module of another ``xtr_`` package."""
    root, *rest = dotted.split(".")

    return (
        root.startswith("xtr_")
        and root != _IMPORT_PACKAGE
        and any(part.startswith("_") for part in rest)
    )


def _imports_private_to_another_package(root: Path, *, seams: tuple[str, ...]) -> list[str]:
    """Return each import under ``root`` of another package's private module, as ``path:line name``.

    A ``from`` import is read with the names it takes, so importing a private
    module by name from its package counts the same as importing it by path.
    The names in ``seams`` are left out.
    """
    found: list[str] = []
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                names = [f"{node.module}.{alias.name}" for alias in node.names]
            else:
                continue
            where = f"{path.relative_to(_PACKAGE_ROOT).as_posix()}:{node.lineno}"
            found.extend(
                f"{where} {name}"
                for name in names
                if _private_to_another_package(name) and name not in seams
            )

    return found


def test_the_library_modules_are_found() -> None:
    assert f"{_IMPORT_PACKAGE}.exception.invalid_configuration_error" in LIBRARY_MODULES
    assert f"{_IMPORT_PACKAGE}.repository.in_memory.totp_credential_repository" in LIBRARY_MODULES


def test_an_edge_is_left_out_of_the_walk() -> None:
    assert _is_edge("bundle/two_factor_bundle.py")
    assert _is_edge("repository/orm/totp_credential_repository.py")
    assert _is_edge("persistence/mapping/driver.py")
    assert _is_edge("email/mailer/mailer_auth_code_mailer.py")
    assert not _is_edge("repository/in_memory/totp_credential_repository.py")
    assert not _is_edge("repository/totp_credential_repository_interface.py")
    assert not _is_edge("email/email_two_factor_provider.py")


def test_a_private_module_of_another_package_is_told_apart_from_a_public_one() -> None:
    assert _private_to_another_package("xtr_security_http._internal.thing")
    assert not _private_to_another_package("xtr_security_http.firewall.thing")
    assert not _private_to_another_package(f"{_IMPORT_PACKAGE}.bundle._refusals")


def test_the_library_imports_no_private_module_of_another_package() -> None:
    assert _imports_private_to_another_package(_SOURCE, seams=()) == []


def test_the_tests_import_no_private_module_of_another_package_but_the_seams_named() -> None:
    assert _imports_private_to_another_package(_PACKAGE_ROOT / "tests", seams=TEST_SEAMS) == []


def test_importing_the_library_pulls_in_none_of_the_edges() -> None:
    program = (
        "import sys\n"
        f"for module in {LIBRARY_MODULES!r}:\n"
        "    __import__(module)\n"
        f"forbidden = {FORBIDDEN!r}\n"
        "leaked = sorted(name for name in forbidden if name in sys.modules)\n"
        "print(','.join(leaked))\n"
    )

    result = subprocess.run(  # noqa: S603 — a fixed program on this interpreter, no untrusted input
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == ""
