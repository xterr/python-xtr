"""Importing the results pulls in none of the packages an application may leave out."""

from __future__ import annotations

import subprocess
import sys

FORBIDDEN = ("xtr_http_kernel", "starlette", "fastapi", "xtr_storage")


def test_importing_the_results_and_their_builder_pulls_in_no_web_framework() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg.result\n"
        "import xtr_gotenberg.builder.abstract_file_builder\n"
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
