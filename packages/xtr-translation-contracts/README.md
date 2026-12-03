<div align="center">

# xtr-translation-contracts

**The translation contract alone: a translator, a message translated later, a service told the locale, and the plural rules every translator shares.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="core dependencies: 0" src="https://img.shields.io/badge/core%20deps-0-3FB950">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

A library whose messages reach people — the error a login answers with, the line an email opens
with — should not decide where their translations come from. It hands a translator a message and
its parameters, gets back the text in the locale asked for, and leaves catalogues, file formats
and fallback locales to the application that wires it.

That needs the contract, not an implementation. This package is that dependency and nothing more:
the interfaces a translator, a message translated later and a service told the current locale
answer to, the rules that pick a plural form, and a conformance suite a translator runs against
itself. It has no dependencies of its own.

## Install

```sh
uv add xtr-translation-contracts
```

Requires Python 3.14.4+.

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-translation-contracts`; run the commands below from there. The
`python-xtr-translation-contracts` repository is a read-only copy, so send issues and pull
requests to the monorepo.

```sh
uv sync
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest
```

## License

MIT — see [LICENSE](LICENSE).
