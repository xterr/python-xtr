<div align="center">

# xtr-csp

**Content security policy and browser security headers for every response.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

A browser obeys what a response's headers tell it: which origins a page may load scripts and
styles from, whether another site may frame it, how much of its URL a link may leak. Those
headers belong on every response, error pages included, and an inline script the policy allows
needs a nonce minted for that one request.

This package builds a policy from configuration, checks every directive when it is built, mints
the request's nonce, hashes inline code, and — through its bundle — writes the policy and the
other security headers on every response the [HTTP kernel](../xtr-http-kernel) answers, and
receives the violation reports browsers send back.

## Install

```sh
uv add xtr-csp
```

## Quick start

A policy is configured with its keywords bare; they are quoted when the header is written, and
the page's nonces and hashes are added to `script-src` and `style-src`:

```python
from xtr_csp import NonceGenerator, Policy, PolicyContext, ShaComputer

policy = Policy.from_mapping({"default-src": ["self"], "object-src": ["none"]})
context = PolicyContext(NonceGenerator(), ShaComputer("sha256"))

nonce = context.nonce("script")
print(policy.directives.build_header_value(context.signatures()))
# default-src 'self'; object-src 'none'; script-src 'self' 'nonce-…'
```

A misspelt directive is refused when the policy is built, never ignored by the browser later:
`Policy.from_mapping({"scritp-src": ["self"]})` raises `InvalidDirectiveError`, suggesting
`script-src`.

In an application the bundle does this for every response: list `CspBundle`, write the policy
under `enforce`, and the header and its nonce follow each request. Start with the same policy under
`report` — the browser reports what it would block, and blocks nothing — then move it to `enforce`
once the reports stop. See [Kernel / bundle](#kernel--bundle).

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what
removing it undoes.

- **Install** — `uv add xtr-csp`.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `CspBundle` and writes `<app>/config/packages/csp.py`, which sends `nosniff` and holds a
  strict starting policy commented out. There is no environment or ignore line to write, and no
  routes file. It prints the steps to write your policy in that file and to receive violation
  reports, neither of which a recipe can make for you.
- **Activate** — `CspBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`, imported
  from `xtr_csp.bundle`.
- **Brings along** — the HTTP kernel bundle, which it requires, and through it the event
  dispatcher bundle.
- **Configure** — with no configuration nothing is sent. The recipe writes
  `<app>/config/packages/csp.py`, a `@configure` function returning `CspConfig` with
  `content_type_nosniff=True` and the starting policy — `default-src 'self'`, `object-src 'none'`,
  `base-uri 'self'`, `frame-ancestors 'none'` — commented out. See
  [Kernel / bundle](#kernel--bundle).
  To receive violation reports, include `resources["csp_report"]` from a routes file —
  `app.include_router(resources["csp_report"])`, with no prefix — and point `report-uri`, or
  `reporting_endpoints` plus `report-to`, at `/_csp/report`. See
  [Violation reports](#violation-reports).
- **Environment** — nothing.
- **Ignore** — nothing: the bundle writes no file.
- **Remove** — drop the `BUNDLES` entry and any `resources["csp_report"]` include;
  `uv run xtr-recipes recipes:remove xtr-csp` deletes `<app>/config/packages/csp.py`, unless you
  edited it, in which case it is moved aside to `csp.py.removed`. Then `uv remove xtr-csp`.
- **Check** — `debug:bundles` shows `csp` as `listed` and `active`; once included, `debug:router`
  lists `csp_report` at `POST /_csp/report`.

## Kernel / bundle

List the bundle and write the policy:

```python
# app/config/bundles.py
from xtr_csp.bundle import CspBundle

BUNDLES = {CspBundle: {"all": True}}
```

```python
# app/config/packages/csp.py
from xtr_dependency_injection import configure

from xtr_csp.bundle import ClickjackingConfig, CspConfig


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

Each header is written by a listener of the kernel's `ResponseEvent`, registered only when its
setting is configured, so every response the kernel answers carries it — a failure nothing
answered included (see [xtr-http-kernel](../xtr-http-kernel/README.md#failures-nothing-answered)).
A header the response already carries is kept. A redirect gets no policy.

**The nonce.** Each request has a `PolicyContext` in its unit of work. A route or a template asks
it for the nonce — `policy_context.nonce("script")`, or `"style"` — and the policy written for the
response carries it. When the response is an HTML document (`text/html` or
`application/xhtml+xml`) and either policy restricts inline code (it sets `default-src`,
`script-src` or `style-src`), the nonce is minted as the response starts even if nothing asked for
it yet, so a streamed page rendering after the headers left gets the one they carry. Any other
response — a built script or stylesheet, JSON, an image — gets no nonce it did not ask for: it is
sent the policy with only what its handling collected, and keeps its caching, so a file sent
`public, max-age=31536000, immutable` stays cacheable everywhere. A response carrying a nonce —
minted for a document, or asked for by its route — is made `private`, so no shared cache hands one
visitor's nonce to another, and the nonce is kept on the request's state bag under `csp_nonce`
(`xtr_csp.event_listener.NONCE_STATE_KEY`).

A directive that is `'none'` alone stays closed: no nonce or hash joins it, and none is made from a
`default-src 'none'`, so `default-src 'none'` blocks every script and style, as written. A policy
whose script and style directives are all closed mints no nonce, and its responses stay
cacheable.

```python
from xtr_dependency_injection import Injected

from xtr_csp import PolicyContext


@router.get("/")
async def home(policy_context: Injected[PolicyContext]) -> HTMLResponse:
    nonce = policy_context.nonce("script")
    return HTMLResponse(f'<script nonce="{nonce}">start()</script>')
```

**Hashes.** `policy_context.add_script(html)` and `add_style(html)` allow one inline element by
its hash instead. A hash can only join the policy before the headers leave, so in a streamed
response it raises `PolicySealedError`: use the nonce there.

`CspConfig`:

| Field | Default | What it sets |
|---|---|---|
| `enforce` | `{}` | the policy the browser enforces |
| `report` | `{}` | a policy the browser only reports breaches of |
| `hosts` | `()` | the hosts whose responses carry the policies, matched exactly; none is every host |
| `content_types` | `()` | the media types of the responses that carry them; none is every type |
| `hash_algorithm` | `"sha256"` | the hash inline code is allowed by |
| `reporting_endpoints` | `{}` | each reporting group mapped to its URL, sent as `Reporting-Endpoints` |
| `report_endpoint` | `ReportEndpointConfig()` | what the violation report endpoint drops and logs — see [Violation reports](#violation-reports) |
| `clickjacking` | `ClickjackingConfig()` | `X-Frame-Options` by path pattern: `DENY`, `SAMEORIGIN` or `ALLOW` |
| `content_type_nosniff` | `False` | `X-Content-Type-Options: nosniff` on every response |
| `referrer_policy` | `()` | `Referrer-Policy`, the preferred policy last |
| `permissions_policy` | `{}` | `Permissions-Policy`: each feature mapped to the origins allowed it |
| `cross_origin_isolation` | `CrossOriginIsolationConfig()` | the embedder, opener and resource policies by path pattern |

Every value is checked when the configuration is built, so one a header cannot carry fails the
container's build rather than every response:

- `InvalidDirectiveError`, naming the directive, for a directive that does not exist, a value of
  the wrong shape, a source or token — a `report-to` group included — holding whitespace, `;`, `,`
  or any character other than visible ASCII, and `'none'` beside another source, which a browser
  ignores there.
- `InvalidConfigurationError`, naming the setting, for any other value a header cannot carry: a
  hash, referrer policy, framing option or cross-origin policy a browser does not know; a
  `reporting_endpoints` group or `permissions_policy` feature that is not a lowercase letter or `*`
  followed by lowercase letters, digits, `_`, `-`, `.` and `*`; and a `reporting_endpoints` URL,
  `permissions_policy` origin or `report_to` group that is empty or holds whitespace, `"`, `\` or
  any character other than visible ASCII.

**Directives.** `enforce` and `report` map a directive to its sources as a tuple, a flag to a
`bool`, and `report-to` to a group name. Keywords, nonces and hashes are written bare and quoted
as the header is written; one already quoted is kept. These are the directives a policy may use. A
source list identical to `default-src` is left out of the header where the browser would fall back
to it anyway, and `script-src` and `style-src` are made from `default-src` when a nonce or hash has
to join a policy that sets neither. Nothing here ever adds `'unsafe-inline'`.

| Kind | Directives |
|---|---|
| Source lists | `default-src`, `script-src`, `script-src-elem`, `script-src-attr`, `style-src`, `style-src-elem`, `style-src-attr`, `img-src`, `font-src`, `connect-src`, `media-src`, `object-src`, `frame-src`, `child-src`, `worker-src`, `manifest-src` |
| Source lists with no fallback | `base-uri`, `form-action`, `frame-ancestors` |
| Other lists | `sandbox`, `trusted-types`, `report-uri`, `require-trusted-types-for` |
| A name | `report-to` |
| Flags | `upgrade-insecure-requests`, `block-all-mixed-content` |

**In templates.** With [xtr-jinja](../xtr-jinja) and this bundle active, `{{ csp_nonce("script") }}`
is the request's nonce, and `{% csp_script %}` and `{% csp_style %}` allow the one inline element
they enclose by its hash. The entry tags of [xtr-asset](../xtr-asset) carry the nonce on their own.

### The other security headers

Each is a setting of its own, written only when set, and kept when the response already has it:

| Header | Setting | Written |
|---|---|---|
| `X-Frame-Options` | `clickjacking` | on the pages whose path matches a pattern — a regular expression searched in the path, the first match winning — as `DENY` or `SAMEORIGIN`; `ALLOW` sends none |
| `X-Content-Type-Options` | `content_type_nosniff` | `nosniff`, on every response |
| `Referrer-Policy` | `referrer_policy` | the policies joined by commas; a browser uses the last it knows |
| `Permissions-Policy` | `permissions_policy` | `camera=(), microphone=(self), geolocation=*`: no origin, `self`, other origins quoted, or `("*",)` for every origin |
| `Cross-Origin-Embedder-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy` | `cross_origin_isolation` | on the pages whose path matches a pattern, as its `CrossOriginPathConfig` says; `report_only=True` sends the first two as `-Report-Only`, to the `report_to` group |
| `Reporting-Endpoints` | `reporting_endpoints` | each group and its URL, with the policies |

```python
CspConfig(
    clickjacking=ClickjackingConfig(paths={"^/embed/": "ALLOW", "^/": "DENY"}),
    referrer_policy=("no-referrer", "strict-origin-when-cross-origin"),
    cross_origin_isolation=CrossOriginIsolationConfig(
        paths={"^/editor/": CrossOriginPathConfig(coep="require-corp", coop="same-origin")}
    ),
)
```

An enforced policy applies to the HTTP kernel's debug traceback page like any other: one that
allows no inline style or script leaves it unstyled.

### Violation reports

A browser breaching the policy reports it to the URL the policy names. The bundle registers the
endpoint receiving those reports, `POST /_csp/report`, as the route resource `csp_report`; it is
served once a routes file includes it, with no prefix — the path is written into every page's
policy, so it must not move:

```python
# app/config/routes/csp.py
from collections.abc import Mapping

from fastapi import APIRouter, FastAPI
from xtr_http_kernel.routing.decorator import as_routes


@as_routes
def csp(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    app.include_router(resources["csp_report"])
```

```python
CspConfig(
    enforce={"default-src": ("self",), "report-uri": ("/_csp/report",), "report-to": "csp"},
    reporting_endpoints={"csp": "https://shop.example.com/_csp/report"},
)
```

It reads both formats browsers send: a legacy `application/csp-report` body (`report-uri`), and an
`application/reports+json` batch (`report-to`), whose reports of other types are left out. A body
under any other media type is read as a legacy report. The browser is answered `204`; a body that
is empty gets `411`, one over 64 KiB `413`, and one that is not a report `400` (`InvalidReportError`).
A body whose `Content-Length` is over 64 KiB is refused unread; any other is read a chunk at a time,
no further than its 64 KiB and one byte, so one sent without a length, or longer than it declared,
is refused as soon as it passes the limit. The HTTP kernel's served request buffers a body whole on
its first read, so set its `max_body_size` to bound what a body sent without a length costs the
server before the endpoint sees it.

Each report is put to every noise detector tagged `csp.report_filter`
(`xtr_csp.bundle.REPORT_FILTER_TAG`); one any detector calls noise is dropped, unlogged. Each
report kept is dispatched as a `ReportEvent` (`xtr_csp.violation.event`), carrying the `Report`
and the request, then logged on the `csp` channel — declared to the logging bundle while it is
active, nowhere otherwise — with the context `{"csp-report": {...}, "user-agent": ...}`.

```python
from xtr_event_dispatcher import as_event_listener

from xtr_csp.violation.event import ReportEvent


@as_event_listener(ReportEvent)
def count(event: ReportEvent) -> None:
    metrics.increment("csp.violation", tags={"directive": event.report.effective_directive})
```

Anyone can post to the endpoint, so a report is a hint, never evidence: nothing is stored,
authenticated or rate limited. A listener forwarding reports somewhere costly limits them itself.

`ReportEndpointConfig`:

| Field | Default | What it sets |
|---|---|---|
| `log_level` | `"notice"` | the level each report kept is logged at |
| `filters` | `("schemes", "injected_scripts")` | the noise detectors selected: what extensions and the browser load, and the inline scripts extensions inject |
| `dismiss` | `{}` | each domain — or, between slashes, regular expression of the blocked URL — mapped to the directives its reports are dropped for; `("*",)` is every directive |

## Errors

Everything this library raises derives from `CspError`, and carries what went wrong as typed
attributes rather than only a message.

| Error | Raised when |
|---|---|
| `InvalidDirectiveError` | a policy names a directive that does not exist, or gives one a value it does not take or its header cannot carry, or `'none'` beside another source; `directive` and `reason` say which, and an unknown name suggests the closest — also a `ValueError` |
| `InvalidConfigurationError` | any other setting holds a value its header cannot carry, such as a referrer policy a browser does not know or a reporting URL holding a line break; `setting` names it — also a `ValueError` |
| `InvalidInlineContentError` | the content to hash is not exactly one `<script>` or `<style>` element — also a `ValueError` |
| `PolicySealedError` | a hash is asked for after the response's policy was written, as in a streamed response: use the nonce there — also a `RuntimeError` |
| `InvalidReportError` | a violation report is not JSON, holds no report, or has fields of the wrong type; the endpoint answers it `400` — also a `ValueError` |

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-csp`; run the commands below from there. The `python-xtr-csp` repository is a
read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest --cov
```

The suite mirrors the source tree: `tests/unit/` holds a `test_<module>.py` for each module,
testing it alone, and `tests/integration/` serves applications through the HTTP kernel.

## License

[MIT](LICENSE) © xterr
