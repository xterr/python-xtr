"""The configuration the recipe writes builds and boots, and offers the factors it names.

The template is written into an application of its own, as the recipe writes
it. With none of the variables it reads set, the application builds and boots;
the key is asked for, by name, when an app's enrolment is first needed. With
the key set, an authenticator app and backup codes are offered.
"""

from __future__ import annotations

import sys
from importlib.resources import files
from typing import TYPE_CHECKING

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception import ServiceResolutionError

from tests.support.encryption import KEY
from xtr_security_two_factor import BackupCodeManagerInterface, TotpEnrollment
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _kernel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, environ: Mapping[str, str]) -> Kernel:
    """Return the kernel of an application holding only the written configuration."""
    template = files("xtr_security_two_factor").joinpath("recipe/files/config/two_factor.py.tmpl")
    application = tmp_path / "recipe_app"
    (application / "config").mkdir(parents=True)
    _ = (application / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "two_factor.py").write_text(
        template.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    return Kernel(
        "recipe_app",
        env="test",
        bundles={TwoFactorBundle: {"all": True}},
        environ=dict(environ),
    )


async def test_the_written_configuration_boots_with_no_variable_set(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kernel = _kernel(tmp_path, monkeypatch, {})

    async with await kernel.boot() as booted:
        with pytest.raises(ServiceResolutionError, match="TWO_FACTOR_ENCRYPTION_KEY"):
            _ = await booted.container.get(TotpEnrollment)


async def test_the_written_configuration_offers_an_app_and_backup_codes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kernel = _kernel(tmp_path, monkeypatch, {"TWO_FACTOR_ENCRYPTION_KEY": KEY})

    async with await kernel.boot() as booted:
        enrollment = await booted.container.get(TotpEnrollment)
        backup_codes = await booted.container.get(BackupCodeManagerInterface)

    assert isinstance(enrollment, TotpEnrollment)
    assert isinstance(backup_codes, BackupCodeManagerInterface)
