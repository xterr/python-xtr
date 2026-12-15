"""The testing helpers run under any test framework, so importing them pulls in none."""

from __future__ import annotations

import subprocess
import sys

FORBIDDEN = ("pytest", "anyio")


def test_importing_the_testing_helpers_pulls_in_no_test_framework() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg.testing\n"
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
