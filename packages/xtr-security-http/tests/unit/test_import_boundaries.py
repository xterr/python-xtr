"""Importing the HTTP edge pulls in none of the JWT dependencies, nor a package built on it."""

from __future__ import annotations

import subprocess
import sys

FORBIDDEN = (
    "joserfc",
    "httpx",
    "xtr_security",
    "xtr_security_jwt",
    "xtr_security_two_factor",
    "xtr_security_webauthn",
)

SHARED_HELPERS = (
    "xtr_security_http.util.base64url",
    "xtr_security_http.util.client_address",
    "xtr_security_http.util.json_answers",
    "xtr_security_http.util.request_forgery",
    "xtr_security_http.util.same_origin",
    "xtr_security_http.util.state_bag",
)


def test_importing_the_http_edge_pulls_in_no_jwt_dependency_nor_a_package_built_on_it() -> None:
    program = (
        "import sys\n"
        "import importlib\n"
        "import xtr_security_http\n"
        f"for name in {SHARED_HELPERS!r}:\n"
        "    importlib.import_module(name)\n"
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
