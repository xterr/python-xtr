"""Importing the processors pulls in none of the packages an application may leave out."""

from __future__ import annotations

import subprocess
import sys

FORBIDDEN = ("xtr_storage",)


def test_importing_the_processors_pulls_in_no_storage() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg.processor\n"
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
