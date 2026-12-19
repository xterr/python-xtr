"""What answers the HTTP kernel's events: the files of a package, handed out before routing."""

from __future__ import annotations

from .asset_request_listener import PRIORITY, AssetRequestListener

__all__ = ["PRIORITY", "AssetRequestListener"]
