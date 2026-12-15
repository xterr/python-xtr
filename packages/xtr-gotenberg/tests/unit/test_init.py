from __future__ import annotations

import subprocess
import sys

import xtr_gotenberg

PUBLIC = {
    "Gotenberg",
    "GotenbergInterface",
    "GotenbergPdf",
    "GotenbergPdfInterface",
    "GotenbergScreenshot",
    "GotenbergScreenshotInterface",
}

# What the package must work without: the template engine, the web framework, the storage
# and the container are each installed by the application, or not at all.
OPTIONAL = (
    "xtr_jinja",
    "jinja2",
    "xtr_http_kernel",
    "starlette",
    "xtr_storage",
    "xtr_dependency_injection",
    "wireup",
)


def test_the_public_api_is_exactly_what_is_declared() -> None:
    assert set(xtr_gotenberg.__all__) == PUBLIC


def test_every_public_name_is_importable() -> None:
    assert [name for name in PUBLIC if not hasattr(xtr_gotenberg, name)] == []


def test_importing_the_package_pulls_in_no_optional_package() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg\n"
        f"optional = {OPTIONAL!r}\n"
        "print(','.join(sorted(name for name in optional if name in sys.modules)))\n"
    )

    result = subprocess.run(  # noqa: S603 — a fixed program on this interpreter, no untrusted input
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == ""
