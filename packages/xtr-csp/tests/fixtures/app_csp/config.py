"""A strict policy, a reporting group, and every other security header configured."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_csp.bundle import (
    ClickjackingConfig,
    CrossOriginIsolationConfig,
    CrossOriginPathConfig,
    CspConfig,
)


@configure
def csp() -> CspConfig:
    return CspConfig(
        enforce={"default-src": ("self",), "object-src": ("none",)},
        reporting_endpoints={"csp": "https://served.test/_csp/report"},
        clickjacking=ClickjackingConfig(paths={"^/embed": "ALLOW", "^/": "DENY"}),
        content_type_nosniff=True,
        referrer_policy=("no-referrer", "strict-origin-when-cross-origin"),
        permissions_policy={"camera": (), "microphone": ("self",)},
        cross_origin_isolation=CrossOriginIsolationConfig(
            paths={"^/editor": CrossOriginPathConfig(coep="require-corp", coop="same-origin")}
        ),
    )
