"""The kernel a test chooses the environment and the project directory of."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import KernelInterface

from tests.support.dev_kernels import DevKernel

if TYPE_CHECKING:
    from pathlib import Path


def test_it_is_a_kernel_as_a_service_tells_it(tmp_path: Path) -> None:
    assert isinstance(DevKernel(tmp_path), KernelInterface)


def test_it_tells_the_environment_and_the_project_it_was_given(tmp_path: Path) -> None:
    kernel = DevKernel(tmp_path, environment="prod")

    assert (kernel.environment, kernel.project_dir) == ("prod", tmp_path)


def test_it_is_built_for_dev_unless_told_otherwise(tmp_path: Path) -> None:
    assert DevKernel(tmp_path).environment == "dev"
