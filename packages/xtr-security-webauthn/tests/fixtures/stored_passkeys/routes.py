"""The fixture's routes file: the passkey routes at their default paths."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["passkeys"]


@as_routes
def passkeys(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the passkey routes, as the recipe's routes file does."""
    app.include_router(resources["webauthn_enrollment"])
