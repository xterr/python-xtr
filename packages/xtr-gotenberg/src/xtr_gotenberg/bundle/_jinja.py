"""The template functions a page uploads what it loads with, while the jinja bundle is active."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import bundle_active

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["register_template_helpers"]


def register_template_helpers(services: ServiceConfigurator, builder: ContainerBuilder) -> None:
    """Register the extension adding the asset and font functions, while jinja is active.

    The jinja bundle hands it to its environment, as it does every extension registered as a
    service. Without that bundle nothing is registered, and xtr-jinja is never imported.
    """
    if not bundle_active(builder, "jinja"):
        return
    # xtr-jinja is optional: its bundle being active proves it installed.
    from xtr_gotenberg.jinja import GotenbergJinjaExtension  # noqa: PLC0415 — optional peer

    _ = services.set(GotenbergJinjaExtension)
