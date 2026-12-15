"""The bundles the served fixture activates: security, its peers, and templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security.bundle import SecurityBundle

from xtr_jinja.bundle import JinjaBundle

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle

BUNDLES: Mapping[type[AnyBundle], Mapping[str, bool]] = {
    SecurityBundle: {"all": True},
    JinjaBundle: {"all": True},
}
