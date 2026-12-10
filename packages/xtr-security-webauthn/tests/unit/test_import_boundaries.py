"""The passkey library imports none of the edges that sit on top of it, and fido2 in one place.

The value objects, the ceremony steps, the stores and the listeners are built by
hand as readily as by the bundle: nothing below the edges may reach for the
security family's bundle, the console, the ORM or the second sign-in step. Only
the parts that *are* an edge may, and those are the paths named in ``ALLOWED`` —
everything else is walked and checked, so a module added anywhere later is
covered without anyone remembering to list it. The web framework and the
container are not among them: the HTTP layer the package plugs into,
xtr-security-http, brings both along whatever the package imports.

python-fido2 reads the binary formats, and only one module may import it: the
types it hands out never reach the package's public values, and a new release
of it is checked against one module rather than hunted through all of them.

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

_IMPORT_PACKAGE = "xtr_security_webauthn"
_PACKAGE_ROOT = Path(__file__).resolve().parents[2]
_SOURCE = _PACKAGE_ROOT / "src" / _IMPORT_PACKAGE

#: What a library module must not pull in: the family's bundle the wiring plugs
#: into, the console the commands run in, the ORM only the stored repositories
#: and their mapping know about, and the second sign-in step, which a passkey
#: meets only through the security family's shared seam.
FORBIDDEN = (
    "xtr_security",
    "xtr_console",
    "xtr_orm",
    "sqlalchemy",
    "xtr_security_two_factor",
)

#: The edges allowed to import them, as paths under the import package; a path
#: naming a directory covers every module beneath it.
ALLOWED = (
    "bundle",
    # A console command exists only where xtr-console is installed, and the
    # bundle wires it.
    "command",
    "factory",
    "persistence",
    "repository/orm",
)

#: The one module allowed to import python-fido2, as a path under the import
#: package.
FIDO2_ADAPTER = "_fido2.py"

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


def _imported_names(path: Path) -> list[tuple[int, str]]:
    """Return every absolute name a module imports, as ``(line, dotted name)``.

    A ``from`` import is read with the names it takes, so importing a module by
    name from its package counts the same as importing it by path. A relative
    import names a module of the package itself, so it is left out.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None and node.level == 0:
            found.extend((node.lineno, f"{node.module}.{alias.name}") for alias in node.names)
    return found


def _is_fido2(dotted: str) -> bool:
    """Tell whether ``dotted`` names python-fido2 or anything inside it."""
    return dotted == "fido2" or dotted.startswith("fido2.")


def _fido2_importers(root: Path) -> list[str]:
    """Return each import of python-fido2 under ``root`` outside the adapter, as ``path:line``."""
    return [
        f"{path.relative_to(root).as_posix()}:{line}"
        for path in sorted(root.rglob("*.py"))
        if path.relative_to(root).as_posix() != FIDO2_ADAPTER
        for line, name in _imported_names(path)
        if _is_fido2(name)
    ]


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

    The names in ``seams`` are left out.
    """
    return [
        f"{path.relative_to(_PACKAGE_ROOT).as_posix()}:{line} {name}"
        for path in sorted(root.rglob("*.py"))
        for line, name in _imported_names(path)
        if _private_to_another_package(name) and name not in seams
    ]


def test_the_library_modules_are_found() -> None:
    assert _IMPORT_PACKAGE in LIBRARY_MODULES
    assert f"{_IMPORT_PACKAGE}.exception.invalid_data_error" in LIBRARY_MODULES
    assert f"{_IMPORT_PACKAGE}.public_key_credential_loader" in LIBRARY_MODULES
    assert f"{_IMPORT_PACKAGE}._fido2" in LIBRARY_MODULES


def test_an_edge_is_left_out_of_the_walk() -> None:
    assert _is_edge("bundle/webauthn_bundle.py")
    assert _is_edge("command/disable_command.py")
    assert _is_edge("factory/webauthn_authenticator_factory.py")
    assert _is_edge("persistence/mapping/driver.py")
    assert _is_edge("repository/orm/credential_record_repository.py")
    assert not _is_edge("repository/in_memory/credential_record_repository.py")
    assert not _is_edge("repository/credential_record_repository_interface.py")
    assert not _is_edge("bundled.py")


def test_a_private_module_of_another_package_is_told_apart_from_a_public_one() -> None:
    assert _private_to_another_package("xtr_security_http._internal.thing")
    assert not _private_to_another_package("xtr_security_http.firewall.thing")
    assert not _private_to_another_package(f"{_IMPORT_PACKAGE}._fido2")


def test_the_library_imports_no_private_module_of_another_package() -> None:
    assert _imports_private_to_another_package(_SOURCE, seams=()) == []


def test_the_tests_import_no_private_module_of_another_package_but_the_seams_named() -> None:
    assert _imports_private_to_another_package(_PACKAGE_ROOT / "tests", seams=TEST_SEAMS) == []


def test_an_import_of_fido2_outside_the_adapter_is_found(tmp_path: Path) -> None:
    _ = (tmp_path / FIDO2_ADAPTER).write_text("import fido2.cose\n", encoding="utf-8")
    _ = (tmp_path / "plain.py").write_text("import fido2\n", encoding="utf-8")
    nested = tmp_path / "ceremony_step"
    nested.mkdir()
    _ = (nested / "taken.py").write_text(
        "from json import loads\nfrom fido2.webauthn import AuthenticatorData\n",
        encoding="utf-8",
    )
    _ = (nested / "relative.py").write_text("from .fido2 import thing\n", encoding="utf-8")

    assert _fido2_importers(tmp_path) == ["ceremony_step/taken.py:2", "plain.py:1"]


def test_only_the_adapter_imports_fido2() -> None:
    assert _fido2_importers(_SOURCE) == []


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
