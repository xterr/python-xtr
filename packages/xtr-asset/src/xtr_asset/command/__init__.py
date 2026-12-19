"""The ``assets:check`` and ``debug:assets`` console commands.

Importing this module declares them. The asset bundle loads it when the
console bundle is active, and the container builds each command from the
packages the bundle registered.

Needs xtr-console installed beside this package.
"""

from __future__ import annotations

from .assets_check_command import AssetsCheckCommand
from .debug_assets_command import DebugAssetsCommand

__all__ = ["AssetsCheckCommand", "DebugAssetsCommand"]
