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

This package is at an early stage: so far it holds only its base error, `CspError`. The policy,
the security headers, the per-request nonce and the violation reports arrive in the releases that
follow.

## Install

```sh
uv add xtr-csp
```

## Quick start

There is nothing to call yet beyond the base error every later error derives from:

```python
from xtr_csp import CspError

try:
    raise CspError("no such directive")
except CspError as error:
    print(error)
```

## Use in an application

The package ships no bundle yet, so there is nothing to activate, configure or check. This
section lists the steps once the bundle lands.

- **Install** — `uv add xtr-csp`.
- **Remove** — `uv remove xtr-csp`.

## Kernel / bundle

No bundle ships yet. It will register its services with
[xtr-dependency-injection](../xtr-dependency-injection) and write its headers through the
response events of [xtr-http-kernel](../xtr-http-kernel).

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-csp`; run the commands below from there. The `python-xtr-csp` repository is a
read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest --cov
```

The suite mirrors the source tree: `tests/unit/` holds a `test_<module>.py` for each module,
testing it alone.

## License

[MIT](LICENSE) © xterr
