---
name: xtr-translation
description: How to translate an application's messages with xtr-translation — a translator reading catalogue files (YAML, JSON, XLIFF, gettext, CSV, INI, Qt) per domain and locale, falling back along CLDR parent locales, choosing plural forms with the pipe syntax or ICU message format, answering each request in its own locale, plus the commands that lint, debug, extract and push or pull translations. Use when an application must speak more than one language, translate a message or a TranslatableMessage, add a catalogue file or format, write an ICU plural or select, follow the request's Accept-Language or a /{_locale}/ route, switch the locale for a block of code, find missing or unused messages, extract messages from the code, test code that translates, or add TranslationBundle to an application.
---

# xtr-translation

A translator maps a message id, in a domain, to its text in a locale. The texts are catalogue
files named `<domain>.<locale>.<format>`; a locale lacking a message falls back to related
locales, then to the id itself.

## Quick reference

- Translate — `translator.trans("hello", {"%name%": "Ana"}, domain=None, locale=None)`; the
  domain defaults to `messages`, the locale to the translator's (the request's, under the
  bundle). Inject `TranslatorInterface` from `xtr_translation_contracts`.
- By hand — `Translator("fr")`, `add_loader("json", JsonFileLoader())`,
  `add_resource("json", path, "fr", "messages")`, `set_fallback_locales(["en"])`.
- Plurals — `"{0} none|{1} one|]1,Inf[ %count% many"` with `%count%`; ICU messages go in a
  `<domain>+intl-icu` domain: `{count, plural, one {# file} other {# files}}`.
- Later — `t("id", params, "domain")` builds a `TranslatableMessage`; `.trans(translator, locale)`.
  `StaticMessage("text")` is never translated.
- Locale — per task: `translator.set_locale("fr")` holds for the calling context only.
  `LocaleSwitcher.run_with_locale("fr", callback)` / `arun_with_locale` switch for a block.
- Request — with the http kernel bundle, `HttpKernelConfig(default_locale=, enabled_locales=,
  set_locale_from_accept_language=True)`, or `RouteLocale()` on a `/{_locale}/...` router.
- Formats — see [formats](references/formats.md); commands — see [commands](references/commands.md).
- Every error derives from `TranslationError` (`xtr_translation.exception`).

## Translate in a service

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

With the bundle, `<project>/translations/messages.fr.yaml` holds `hello: "Bonjour %name%"`. A
message found nowhere comes back as its id, its parameters filled in.

## Write plurals and ICU messages

```python
from datetime import date

from xtr_translation import ArrayLoader, Translator

translator = Translator("fr")
translator.add_loader("array", ArrayLoader())
translator.add_resource("array", {"apples": "{0} Aucune pomme|]1,Inf[ %count% pommes"}, "fr")
translator.add_resource(
    "array",
    {"files": "{count, plural, one {# fichier} other {# fichiers}} le {day, date, long}"},
    "fr",
    "messages+intl-icu",
)
translator.trans("apples", {"%count%": 3})  # '3 pommes'
translator.trans("files", {"count": 2, "day": date(2026, 12, 4)})  # '2 fichiers le 4 décembre 2026'
```

ICU parameters are named without percent signs; the call names the plain domain.

## Answer each request in its language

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

A route's `_locale` outside `enabled_locales` is answered 404; without a route locale the
`Accept-Language` header picks one when `set_locale_from_accept_language` is on.

## Configure the bundle

```python
from xtr_dependency_injection import configure
from xtr_translation.bundle import TranslationConfig


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(
        fallbacks=("en",),
        code_paths=("%kernel.project_dir%/src",),
        globals={"%%site%%": "Bookshop"},  # doubled: one % names a container parameter
    )
```

Catalogues are read from every active bundle's `translations` directory, then `paths`, then
`default_path` (`<project>/translations`), a later one winning.

## Testing

```python
from xtr_translation import ArrayLoader, IdentityTranslator, Translator


def test_the_greeting_is_translated() -> None:
    translator = Translator("fr")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"hello": "Bonjour %name%"}, "fr")

    assert translator.trans("hello", {"%name%": "Ana"}) == "Bonjour Ana"


def test_code_that_only_needs_a_translator() -> None:
    assert IdentityTranslator().trans("Hi %name%", {"%name%": "Ana"}) == "Hi Ana"
```

A translator of your own checks itself against the shared contract by subclassing
`xtr_translation_contracts.testing.TranslatorTestCase` (the contracts' `testing` extra).

## Use in an application

1. **Install** — `uv add "xtr-translation[yaml,xliff]" xtr-dependency-injection`; xtr-http-kernel
   for the request's locale, xtr-console for the commands, xtr-logging to log missing messages.
2. **Recipe** — `uv run xtr-recipes recipes:sync` lists the bundle and writes
   `<app>/config/packages/translation.py`; it prints the steps below it cannot make.
3. **Activate** — `TranslationBundle: {"all": True}` in `<app>/config/bundles.py`, from
   `xtr_translation.bundle`.
4. **Brings along** — the http kernel, logging and console bundles when installed.
5. **Configure** — `<app>/config/packages/translation.py` (`TranslationConfig`); the catalogues
   in `<project>/translations`; the locales on `HttpKernelConfig`.
6. **Environment** — nothing.
7. **Ignore** — nothing: catalogues are cached under `kernel.cache_dir`.
8. **Check** — `debug:bundles` shows `translation` active; `lint:translations` passes.
9. **Remove** — drop the `BUNDLES` entry, `uv run xtr-recipes recipes:remove xtr-translation`,
   then `uv remove xtr-translation`.

## Errors

- `InvalidArgumentError` (also a `ValueError`) — a malformed locale, a plural message without a
  form for the count, an ICU message that does not parse or format, a bad configuration.
- `InvalidResourceError` — a catalogue file that cannot be read in its format.
- `NotFoundResourceError` — a catalogue file that does not exist.
- `LogicError` — a format whose extra is not installed, catalogues of different locales merged.
- `UnsupportedSchemeError`, `IncompleteDsnError`, `MissingRequiredOptionError` — a provider DSN
  no factory serves, or one missing a part; `ProviderError` — a provider failing.

## Do not

- Do not build a sentence from translated pieces: translate the whole sentence with parameters.
- Do not write `%name%` in configuration strings unescaped: write `%%name%%`.
- Do not share a translator's locale through a global: `set_locale` is per context, and a
  request's locale is the kernel's to set.
- Do not put ICU messages in a plain domain, or pipe plurals in an `+intl-icu` one.
- Do not list `TranslationBundle` without the `xliff` extra when any catalogue — the security
  messages' included — is XLIFF.
