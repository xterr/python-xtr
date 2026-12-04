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

## Quick start

```python
from xtr_translation import ArrayLoader, Translator

translator = Translator("fr")
translator.add_loader("array", ArrayLoader())
translator.add_resource("array", {"hello": "Bonjour %name%"}, "fr")

translator.trans("hello", {"%name%": "Ana"})  # 'Bonjour Ana'
translator.trans("goodbye")  # 'goodbye' — a message found nowhere reads as its id
```

A message lives in a **domain** — `messages` unless the call names another — and each locale
has a **catalogue** of the domains' messages. Parameters are written into the translation as
named, `%name%` here: any text is a parameter name, replaced longest first.

## Catalogue files

A file holds one domain in one locale, and is named for both: `<domain>.<locale>.<format>`.

```python
from xtr_translation import JsonFileLoader, Translator

translator = Translator("fr")
translator.add_loader("json", JsonFileLoader())
translator.add_resource("json", "translations/messages.fr.json", "fr")
translator.add_resource("json", "translations/security.fr.json", "fr", "security")
```

Or hand the translator its directories and let it find the files itself, the first time it
translates — each searched through its subdirectories, a later directory's message winning:

```python
translator = Translator("fr", resource_directories=[("translations", ("json",))])
translator.add_loader("json", JsonFileLoader())
```

| Format | Extension | Loader | Dumper |
|---|---|---|---|
| YAML (the `yaml` extra) | `yaml`, `yml` | `YamlFileLoader` | `YamlFileDumper` |
| JSON | `json` | `JsonFileLoader` | `JsonFileDumper` |
| XLIFF 1.2 and 2.0 (the `xliff` extra) | `xlf`, `xliff` | `XliffFileLoader` | `XliffFileDumper` |
| gettext | `po`, `mo` | `PoFileLoader`, `MoFileLoader` | `PoFileDumper`, `MoFileDumper` |
| CSV, INI | `csv`, `ini` | `CsvFileLoader`, `IniFileLoader` | `CsvFileDumper`, `IniFileDumper` |
| Qt | `ts` | `QtFileLoader` | `QtFileDumper` |
| a mapping in memory | — | `ArrayLoader` | — |

A nested YAML or JSON document is read with dotted ids: `{"menu": {"home": "Accueil"}}` holds
`menu.home`. An XLIFF file is checked against its schema; one with a document type declaration
is refused, so an external entity is never read. With `cache_dir`, the translator keeps each
locale's catalogue there as JSON once built; in `debug` mode it rebuilds one whose files changed.

## Plurals

A message choosing its words by number lists them separated by `|`, picked by the `%count%`
parameter and the plural rule of the locale — or by an interval written before a form:

```python
translator.add_resource(
    "array",
    {"apples": "{0} Aucune pomme|{1} Une pomme|]1,Inf[ %count% pommes"},
    "fr",
)
translator.trans("apples", {"%count%": 3})  # '3 pommes'
```

A domain whose name ends in `+intl-icu` holds messages in the ICU message format, with every
language's own plural categories, gender-like selects, ordinals, and numbers and dates
formatted for the locale:

```python
translator.add_resource(
    "array",
    {"files": "{count, plural, one {# fichier} other {# fichiers}} le {day, date, long}"},
    "fr",
    "messages+intl-icu",
)
translator.trans("files", {"count": 2, "day": date(2026, 12, 4)})  # '2 fichiers le 4 décembre 2026'
```

The call still names the plain domain: a message is looked up in its ICU variant first.

## Fallbacks

A message a locale lacks is looked up in the locales it falls back to — its parent by the
Unicode CLDR (`es_AR` falls back to `es_419`, `en_AU` to `en_001`), then each wider one (`fr_CA`
to `fr`) — and then in the fallback locales:

```python
translator.set_fallback_locales(["en"])
```

Global parameters fill every message of every locale:
`translator.add_global_parameter("%site%", "Bookshop")`.

## Translatable messages

A message translated later — by whoever knows the locale — is a `TranslatableMessage`, `t()`
for short. A parameter may itself be one, translated in the same locale:

```python
from xtr_translation import StaticMessage, t

notice = t("order.shipped", {"%carrier%": t("carrier.post")}, "orders")
notice.trans(translator, "fr")
StaticMessage("Order #12").trans(translator)  # 'Order #12' — never translated
```

## Switching the locale

The translator keeps its locale in the context it runs in: `set_locale` holds for the task
that called it, never for another served at the same time. `LocaleSwitcher` switches every
locale-aware service at once, for a block of code:

```python
from xtr_translation import LocaleSwitcher

switcher = LocaleSwitcher("en", [translator])
text = switcher.run_with_locale("fr", lambda locale: translator.trans("hello", {"%name%": "Ana"}))
```

`arun_with_locale` does the same around a coroutine; either restores the locale however the
block ends.

## Extracting messages from the code

`PythonAstExtractor` reads Python source without running it, and finds every `trans()` and
`t()` call and every `TranslatableMessage` built with a literal id:

```python
from xtr_translation import MessageCatalogue, PythonAstExtractor
from xtr_translation.extractor.visitor import TransMethodVisitor, TranslatableMessageVisitor

catalogue = MessageCatalogue("fr")
PythonAstExtractor([TransMethodVisitor(), TranslatableMessageVisitor()]).extract("src", catalogue)
```

Each message found carries where it was found, as `sources` metadata.

## Providers

A provider keeps the translations at a translation service, reached by DSN; `translation:push`
sends the local files there and `translation:pull` writes what it holds back. A provider is a
`ProviderInterface` with a `ProviderFactoryInterface` serving its DSN scheme — tag the factory
`translation.provider_factory`; `null://null` is the one built in, holding nothing.

## Pseudo-localization

`PseudoLocalizationTranslator` disguises every translation — accented look-alike letters,
padding, brackets — so a layout that breaks on a longer language, or a text left
untranslated, shows in development: `TranslationConfig(pseudo_localization=PseudoLocalizationConfig(enabled=True))`.

## Commands

With [xtr-console](../xtr-console) installed and the bundle active:

| Command | Does |
|---|---|
| `debug:translation <locale>` | lists each message the code uses or the files hold, as missing, unused or the same as its fallback; the exit code says which were found |
| `translation:extract <locale>` | finds the messages the code uses, and writes those the files lack (`--force`) or prints them (`--dump-messages`) |
| `lint:translations` | formats every message of every catalogue, reporting the ones that fail |
| `lint:xliff <path>` | checks XLIFF files against their schemas, as text, JSON or GitHub annotations |
| `translation:push` / `translation:pull` | exchange the files with a configured provider |
| `translation:update-xliff-sources` | writes the default locale's text as the source of every XLIFF unit |

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what removing
it undoes.

- **Install** — `uv add xtr-translation xtr-dependency-injection`, with the `yaml` and `xliff`
  extras for catalogues in those formats: the bundle needs the container installed beside it,
  never as an extra. Install [xtr-http-kernel](../xtr-http-kernel) for the translator to follow
  the request's locale, [xtr-console](../xtr-console) for the commands, and
  [xtr-logging](../xtr-logging) to log missing messages.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `TranslationBundle` and writes `<app>/config/packages/translation.py` holding the
  bundle's own defaults. There is no environment variable and no ignore line to write; it prints
  the steps it cannot make, which are creating the translations directory and its catalogues,
  installing the extras of the formats they are in, and setting the locales on the http kernel.
- **Activate** — `TranslationBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`,
  imported from `xtr_translation.bundle`.
- **Brings along** — the [http kernel](../xtr-http-kernel), [logging](../xtr-logging) and
  [console](../xtr-console) bundles whenever those packages are installed: required peers, pulled
  in and made active without being listed. With the http kernel the translator answers in each
  request's locale; with a console come the commands; with logging, the `translation` channel.
- **Configure** — `<app>/config/packages/translation.py`, where the settings are a
  `TranslationConfig`; see [Kernel / bundle](#kernel--bundle). The catalogues themselves go in
  `<project>/translations`, named `<domain>.<locale>.<format>`.
- **Environment** — nothing.
- **Ignore** — nothing: the catalogues are cached under `kernel.cache_dir`.
- **Remove** — drop the `BUNDLES` entry and every call translating a message;
  `uv run xtr-recipes recipes:remove xtr-translation` deletes
  `<app>/config/packages/translation.py`, unless you edited it, in which case it is moved aside
  to `translation.py.removed`. Then `uv remove xtr-translation`.
- **Check** — `debug:bundles` lists `translation` as active; `lint:translations` formats every
  message of every catalogue.

## Kernel / bundle

With [xtr-dependency-injection](../xtr-dependency-injection) installed beside the package — it is
not a dependency, and nothing outside `xtr_translation.bundle` imports it — list the bundle and
ask for `TranslatorInterface`:

```python
# app/config/bundles.py
from xtr_translation.bundle import TranslationBundle

BUNDLES = {TranslationBundle: {"all": True}}
```

```python
from xtr_dependency_injection import as_service
from xtr_translation_contracts import TranslatorInterface


@as_service
class Greeter:
    def __init__(self, translator: TranslatorInterface) -> None:
        self._translator = translator

    def greet(self, name: str) -> str:
        return self._translator.trans("hello", {"%name%": name})
```

The catalogues are read from every active bundle's own `translations` directory, then from
`paths`, then from `default_path` — a later directory's message winning — each searched through
its subdirectories. Nothing is read until the first translation, and each locale's catalogue is
then cached in `cache_dir`: in debug mode, a cached catalogue is rebuilt when one of its files
changed. The locale translated into is the request's, when the http kernel bundle is active —
its `default_locale`, and the one each request settles on — else `en`.

| `TranslationConfig` field | Default | What it sets |
|---|---|---|
| `enabled` | `True` | disabled, the translator returns each message as written, its parameters filled in |
| `fallbacks` | `()` | the locales a missing message is looked up in last; the default locale when empty |
| `logging` | `False` | log every message missing from its locale on the `translation` channel |
| `cache_dir` | `"%kernel.cache_dir%/translations"` | where each locale's catalogue is kept; `None` keeps them in memory |
| `default_path` | `"%kernel.project_dir%/translations"` | the application's catalogues, read last; the commands write here |
| `paths` | `()` | more catalogue directories, read before `default_path` |
| `code_paths` | `()` | the source directories `translation:extract` and `debug:translation` search |
| `pseudo_localization` | `PseudoLocalizationConfig()` | translations disguised, to show where a layout breaks |
| `providers` | `{}` | the translation providers `translation:push` and `translation:pull` use, by name |
| `globals` | `{}` | parameters every message can use: a string, or a `GlobalParameterConfig` |

A configuration string names a container parameter between percent signs, so a global
parameter written `%site%` in the messages is configured as `"%%site%%"`.

The bundle registers each loader tagged `translation.loader` and each dumper tagged
`translation.dumper`, the tag's `alias` naming the extension or format; an application adds a
format, or replaces one, by tagging its own. Source extractors are tagged
`translation.extractor`, provider factories `translation.provider_factory`. The
`LocaleSwitcher` switches the locale for a block of code, and `TranslationCacheWarmer` builds
every catalogue on `cache:warmup`.

### The request's locale

With the [http kernel](../xtr-http-kernel#the-request-locale) bundle active, the translator
answers each request in the locale the request settles on — the default, the one its
`Accept-Language` header asks for, or the one its route names with `RouteLocale` — with no
argument to pass:

```python
from fastapi import APIRouter
from xtr_dependency_injection import Injected
from xtr_http_kernel.routing import RouteLocale
from xtr_translation_contracts import TranslatorInterface

localized = APIRouter(prefix="/{_locale}", dependencies=[RouteLocale()])


@localized.get("/hello")
async def hello(translator: Injected[TranslatorInterface]) -> dict[str, str]:
    return {"text": translator.trans("hello", {"%name%": "Ana"})}
```

The translator keeps the locale in the request's own context, so requests served at the same
time never see each other's, and each unit of work starts again from the default.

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
