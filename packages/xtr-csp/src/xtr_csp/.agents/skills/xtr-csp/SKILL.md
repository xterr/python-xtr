---
name: xtr-csp
description: How to send a content security policy and the browser security headers with xtr-csp. Use when responses need a Content-Security-Policy with a per-request nonce for inline scripts and styles, a hash for one inline element, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy or cross-origin isolation headers, when CSP violation reports must be received and filtered, when a policy must be built or merged in code, or when adding CspBundle to an application on xtr-dependency-injection.
---

# xtr-csp

A browser obeys what a response's headers say. This package builds a policy from configuration,
checks every directive when it is built, mints the request's nonce, hashes inline code, and writes
the policy and the other security headers on every response the HTTP kernel answers, error pages
included. A header the response already carries is kept; a redirect gets no policy.

## Quick reference

- Configure: `CspConfig(enforce={...}, report={...}, content_type_nosniff=True, ...)`. With no
  configuration nothing is sent.
- Directives: a tuple of sources, a `bool` for a flag, a group name for `report-to`. Write keywords
  bare (`"self"`, `"none"`); they are quoted in the header.
- The nonce: `policy_context.nonce("script")` or `"style"`, from `Injected[PolicyContext]`; in a
  template `{{ csp_nonce("script") }}`. One nonce per request, shared by both.
- One inline element by hash: `policy_context.add_script(html)` and `add_style(html)`, or the
  `{% csp_script %}` and `{% csp_style %}` template tags.
- Try a policy under `report=` before `enforce=`.
- Violation reports: include `resources["csp_report"]` from a routes file; it serves
  `POST /_csp/report`.
- Everything is checked when the configuration is built, so a bad value fails the container's
  build, never a response: an unknown directive, a source or `report-to` group holding whitespace,
  `;`, `,` or a non-visible-ASCII character, or `'none'` beside another source raises
  `InvalidDirectiveError`; any other value a header cannot carry — a reporting URL, permissions
  origin or `report_to` group that is empty or holds whitespace, `"`, `\` or a non-visible-ASCII
  character, a reporting group or permissions feature that is not lowercase letters, digits and
  `_-.*` (starting with a letter or `*`) — raises `InvalidConfigurationError`.

## Write the policy

```python
# <app>/config/packages/csp.py
from xtr_csp.bundle import ClickjackingConfig, CspConfig
from xtr_dependency_injection import configure


@configure
def csp() -> CspConfig:
    return CspConfig(
        enforce={
            "default-src": ("self",),
            "object-src": ("none",),
            "base-uri": ("self",),
            "frame-ancestors": ("none",),
        },
        content_types=("text/html",),
        clickjacking=ClickjackingConfig(paths={"^/": "DENY"}),
        content_type_nosniff=True,
        referrer_policy=("strict-origin-when-cross-origin",),
        permissions_policy={"camera": (), "microphone": ("self",)},
    )
```

`hosts` and `content_types` pick the responses that carry the policies; empty means every one.
`hash_algorithm` is `"sha256"`, `"sha384"` or `"sha512"`. `reporting_endpoints` maps a group to the
URL sent as `Reporting-Endpoints`. `clickjacking` and `cross_origin_isolation`
(`CrossOriginIsolationConfig`, `CrossOriginPathConfig`) map a path pattern — a regular expression,
the first match winning — to what the page is sent.

## Use the nonce

```python
from fastapi.responses import HTMLResponse
from xtr_csp import PolicyContext
from xtr_dependency_injection import Injected


@router.get("/")
async def home(policy_context: Injected[PolicyContext]) -> HTMLResponse:
    nonce = policy_context.nonce("script")
    return HTMLResponse(f'<script nonce="{nonce}">start()</script>')
```

When the response is an HTML document (`text/html` or `application/xhtml+xml`) and a policy
restricts inline code (it sets `default-src`, `script-src` or `style-src`), the nonce is minted as
the response starts, so a streamed page gets the one the header carries. Any other response — a
built asset, JSON — gets no nonce it did not ask for, and keeps its caching. A response with a
nonce is made `private`, and the nonce is on the request's state under
`xtr_csp.event_listener.NONCE_STATE_KEY` (`"csp_nonce"`). A directive that is `'none'` alone stays
closed and gets no nonce or hash. The `entry_*_tags` of xtr-asset carry the nonce on their own.

A hash can only join the policy before the headers leave: `add_script` and `add_style` in a
streamed response raise `PolicySealedError`. Use the nonce there.

## Build a policy by hand

```python
from xtr_csp import NonceGenerator, Policy, PolicyContext, ShaComputer

policy = Policy.from_mapping({"default-src": ["self"], "object-src": ["none"]})
context = PolicyContext(NonceGenerator(), ShaComputer("sha256"))
context.nonce("script")

policy.directives.build_header_value(context.signatures())
# default-src 'self'; object-src 'none'; script-src 'self' 'nonce-…'
```

`Policy.merge_into(header_value, signatures, add_unsafe_inline)` adds signatures to a policy header
that already exists, as the web profiler's toolbar does. xtr-csp itself never adds
`'unsafe-inline'`. `ShaComputer("sha256").compute_for_tag(html, "script")` hashes the one element
`html` holds.

## Receive violation reports

```python
# <app>/config/routes/csp.py
from collections.abc import Mapping

from fastapi import APIRouter, FastAPI
from xtr_http_kernel.routing.decorator import as_routes


@as_routes
def csp(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    app.include_router(resources["csp_report"])
```

Point `report-uri`, or `reporting_endpoints` plus `report-to`, at `/_csp/report`; include it with
no prefix. It reads `application/csp-report` and `application/reports+json`, answers `204`, and
drops what a noise detector calls noise. A body over 64 KiB gets `413`: unread when its
`Content-Length` says so, otherwise read no further than the limit. The HTTP kernel buffers a body
whole on its first read, so its `max_body_size` bounds a body sent without a length. Each report kept is dispatched as a `ReportEvent`
(`xtr_csp.violation.event`) and logged on the `csp` channel; listen with
`@as_event_listener(ReportEvent)`. `ReportEndpointConfig` sets the `log_level`, the built-in
`filters` (`"schemes"`, `"injected_scripts"`) and `dismiss` rules; a service implementing
`NoiseDetectorInterface` and tagged `xtr_csp.bundle.REPORT_FILTER_TAG` adds a detector. Reports
come from anyone: treat them as hints.

## Testing

Build the pieces by hand; no container is needed:

```python
import pytest
from xtr_csp import InvalidDirectiveError, NonceGenerator, Policy, PolicyContext, ShaComputer
from xtr_csp.bundle import CspBundle
from xtr_dependency_injection.testing import assert_zero_config


def test_the_nonce_joins_script_src() -> None:
    context = PolicyContext(NonceGenerator(), ShaComputer("sha256"))
    nonce = context.nonce("script")

    header = Policy.from_mapping({"default-src": ["self"]}).directives.build_header_value(
        context.signatures()
    )

    assert f"'nonce-{nonce}'" in header


def test_a_misspelt_directive_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError):
        Policy.from_mapping({"scritp-src": ["self"]})


async def test_zero_config() -> None:
    await assert_zero_config(CspBundle)
```

To check a served response, serve the application through `setup(app, kernel)` with an
`httpx.ASGITransport` and read `content-security-policy` and the nonce in the body.

## Use in an application

`uv run xtr-recipes recipes:sync` applies the recipe shipped with this package: it lists `CspBundle`
and writes `<app>/config/packages/csp.py`. That is the steps below a recipe can do; the others it
prints for you to make.

1. **Install** — `uv add xtr-csp`.
2. **Activate** — `CspBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`
   (`from xtr_csp.bundle import CspBundle`). It brings the HTTP kernel bundle with it.
3. **Configure** — write the policy in `<app>/config/packages/csp.py`; the recipe sends `nosniff`
   and holds a strict starting policy commented out. To receive reports, include
   `resources["csp_report"]` from a routes file. Environment and ignore lines: nothing.
4. **Check** — `debug:bundles` shows `csp` as `active`; `debug:router` lists `csp_report` at
   `POST /_csp/report` once included.
5. **Remove** — drop the `BUNDLES` entry, the routes include and `<app>/config/packages/csp.py`,
   then `uv remove xtr-csp`.

## Errors

All derive from `CspError`:

- `InvalidDirectiveError` — an unknown directive, a value it does not take or its header cannot
  carry, or `'none'` beside another source (`.directive`, `.reason`); also a `ValueError`.
- `InvalidConfigurationError` — any other setting a header cannot carry (`.setting`, `.reason`);
  also a `ValueError`.
- `InvalidInlineContentError` — content to hash is not exactly one `<script>` or `<style>`.
- `PolicySealedError` — a hash asked for after the policy was written (`.directive`); also a
  `RuntimeError`.
- `InvalidReportError` — a violation report no browser sends; the endpoint answers `400`.

## Do not

- Do not write `'unsafe-inline'` into `enforce` to make a page work: give the inline code a nonce or
  a hash.
- Do not write `"none"` beside other sources: it is refused, as a browser ignores it there.
- Do not ask for a hash in a streamed response; use the nonce.
- Do not cache a page carrying a nonce in a shared cache: the bundle makes it `private`; do not undo
  that.
- Do not trust a violation report: anyone can post one, and nothing is stored or authenticated.
- Do not put a prefix on the `csp_report` routes: the path is written into every policy.
