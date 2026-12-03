<div align="center">

# xtr-translation

**Messages translated from catalogues in YAML, JSON, XLIFF, gettext and other formats — fallbacks to related locales, ICU plurals, numbers and dates, and the commands that find what is missing.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

An application that speaks more than one language keeps its texts out of its code. Each message
gets an id, each locale a catalogue of what that id reads as there, and the code asks a translator
for the id in the locale at hand. A catalogue that lacks the id is not the end of it: the
translator looks in related locales first — `fr_CA` in `fr`, `es_AR` in Latin-American Spanish —
before falling back to the id itself.

The catalogues are files a translator, or a translation service, already works with: YAML, JSON,
CSV, INI, XLIFF, gettext and Qt. A message can choose its words by number or by gender and format
numbers and dates for the locale, with the rules every language actually has rather than a
two-form plural. Commands list what a locale is missing, pull the messages out of the source code,
check the files, and push them to and pull them from a translation service whose provider is
installed.

## Install

```sh
uv add xtr-translation
uv add "xtr-translation[yaml]"    # catalogues in YAML
uv add "xtr-translation[xliff]"   # XLIFF files checked against their schemas
```

Requires Python 3.14.4+. The interfaces a library translates through are
[xtr-translation-contracts](../xtr-translation-contracts), installed with this package.

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-translation`; run the commands below from there. The `python-xtr-translation`
repository is a read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest
```

## License

MIT — see [LICENSE](LICENSE).
