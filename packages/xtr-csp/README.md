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
other security headers on every response the [HTTP kernel](../xtr-http-kernel) answers.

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

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what
removing it undoes.

- **Install** — `uv add xtr-csp`.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `CspBundle` and writes `<app>/config/packages/csp.py`, which sends `nosniff` and holds a
  strict starting policy commented out. There is no environment or ignore line to write; it
  prints the step to write your policy in that file, which a recipe cannot make for you.
- **Activate** — `CspBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`, imported
  from `xtr_csp.bundle`.
- **Brings along** — the HTTP kernel bundle, which it requires, and through it the event
  dispatcher bundle.
- **Configure** — with no configuration nothing is sent. The recipe writes
  `<app>/config/packages/csp.py`, a `@configure` function returning `CspConfig` with
  `content_type_nosniff=True` and the starting policy — `default-src 'self'`, `object-src 'none'`,
  `base-uri 'self'`, `frame-ancestors 'none'` — commented out. See
  [Kernel / bundle](#kernel--bundle).
- **Environment** — nothing.
- **Ignore** — nothing: the bundle writes no file.
- **Remove** — drop the `BUNDLES` entry; `uv run xtr-recipes recipes:remove xtr-csp` deletes
  `<app>/config/packages/csp.py`, unless you edited it, in which case it is moved aside to
  `csp.py.removed`. Then `uv remove xtr-csp`.
- **Check** — `debug:bundles` shows `csp` as `listed` and `active`.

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
response carries it. When either policy restricts inline code (it sets `default-src`, `script-src`
or `style-src`), the nonce is minted as the response starts even if nothing asked for it yet, so a
streamed page rendering after the headers left gets the one they carry. A response carrying a
nonce is made `private`, so no shared cache hands one visitor's nonce to another, and the nonce is
kept on the request's state bag under `csp_nonce`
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
| `report_endpoint` | `ReportEndpointConfig()` | the violation report endpoint; it holds no setting yet |
| `clickjacking` | `ClickjackingConfig()` | `X-Frame-Options` by path pattern: `DENY`, `SAMEORIGIN` or `ALLOW` |
| `content_type_nosniff` | `False` | `X-Content-Type-Options: nosniff` on every response |
| `referrer_policy` | `()` | `Referrer-Policy`, the preferred policy last |
| `permissions_policy` | `{}` | `Permissions-Policy`: each feature mapped to the origins allowed it |
| `cross_origin_isolation` | `CrossOriginIsolationConfig()` | the embedder, opener and resource policies by path pattern |

Every value is checked when the configuration is built: an unknown directive raises
`InvalidDirectiveError`, any other value a header cannot carry `InvalidConfigurationError`.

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
