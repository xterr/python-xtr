<div align="center">

# xtr-asset

**Asset URLs and tags from a build's manifest, and in-app delivery of the built files.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

A frontend build writes each file under a name carrying its content hash, and a manifest mapping
the name a template knows to the name on disk. A template should ask for `app.css` and get the
URL of the file the build actually wrote, without knowing the hash.

This package is at an early stage: so far it holds only its base error, `AssetError`. Reading
manifests, building URLs and tags, and delivering the built files arrive in the releases that
follow.

## Install

```sh
uv add xtr-asset
```

## Quick start

There is nothing to call yet beyond the base error every later error derives from:

```python
from xtr_asset import AssetError

try:
    raise AssetError("no such asset")
except AssetError as error:
    print(error)
```

## Use in an application

The package ships no bundle yet, so there is nothing to activate, configure or check. This
section lists the steps once the bundle lands.

- **Install** — `uv add xtr-asset`.
- **Remove** — `uv remove xtr-asset`.

## Kernel / bundle

No bundle ships yet. It will register its services with
[xtr-dependency-injection](../xtr-dependency-injection).

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-asset`; run the commands below from there. The `python-xtr-asset` repository is a
read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest --cov
```

The suite mirrors the source tree: `tests/unit/` holds a `test_<module>.py` for each module,
testing it alone.

## License

[MIT](LICENSE) © xterr
