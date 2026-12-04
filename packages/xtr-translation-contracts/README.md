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

- 🔁 **`TranslatorInterface`** — hand over a message, its parameters and a locale; get text.
- 🕗 **`TranslatableInterface`** — a message that translates itself once a translator and a
  locale are known.
- 🌍 **`LocaleAwareInterface`** — the seam locale propagation runs through.
- 🧩 **`TranslatorMixin`** — plural selection, parameter replacement and the locale, ready to
  derive from.
- ✍️ **`replace_parameters`** — one-pass parameter replacement on its own.
- ✅ **`TranslatorTestCase`** — the contract read as behaviour, run against your translator.

## Install

```sh
uv add xtr-translation-contracts
```

Requires Python 3.14.4+.

## Who installs what

|  | Depends on |
| --- | --- |
| **A library with messages to translate** | `xtr-translation-contracts` at runtime. |
| **An application** | `xtr-translation`, which implements this contract with catalogues, file formats and fallback locales, and wires a translator from configuration. |
| **A translator implementation's test suite** | `xtr-translation-contracts[testing]`, which brings the conformance suite and the runner it is written for. |

`xtr-translation` **re-exports** every symbol here rather than redefining it, so
`xtr_translation.TranslatorInterface is xtr_translation_contracts.TranslatorInterface`. That
identity is what lets a container register a translator under the interface and a library,
which never imported `xtr-translation`, receive it.

## Translating a message

```python
from xtr_translation_contracts import TranslatorInterface


class SignupMailer:
    def __init__(self, translator: TranslatorInterface) -> None:
        self._translator = translator

    def subject(self, locale: str) -> str:
        return self._translator.trans("signup.subject", {"%name%": "Ana"}, locale=locale)
```

`trans(id, parameters=None, domain=None, locale=None)` answers the translated message with the
parameters written in; `get_locale()` names the locale used when a call names none. Parameter
values that are themselves translatable are translated first, then written in.

### Plural forms

When `parameters` carries a number under `%count%`, the message is read as plural forms
separated by a pipe, and the form matching the number is the one returned:

```python
translator.trans(
    "{0} There are no apples|{1} There is one apple|]1,Inf] There are %count% apples",
    {"%count%": 5},
)  # "There are 5 apples"
```

A form may name the counts it covers with an interval — a finite set (`{1,2,3,4}`) or two
bounds (`[1, +Inf]`, `]-1,2[`, where a bracket turned away from the number excludes it) — or
leave the choice to the locale's plural rules (`There is one apple|There are %count% apples`),
optionally behind a label that changes nothing (`one: There is one apple`). A doubled pipe
(`||`) is a literal pipe, not a form separator. A count no form covers raises
`InvalidArgumentError`.

## A message translated later

A flash notice stored on one request and shown on the next, a label built where no translator
is at hand: such code returns a `TranslatableInterface` instead of text, and whoever renders it
calls `trans(translator, locale)` at that moment.

```python
class GoodbyeNotice:
    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        return translator.trans("goodbye", locale=locale)
```

## Following the current locale

Whatever decides the locale — a request, a command option — tells every `LocaleAwareInterface`
service once, through `set_locale`, and each service answers from then on in that locale
without being passed it call by call.

## Implementing a translator

Derive from `TranslatorMixin` and the plural syntax, parameter replacement and the locale are
handled; what is left to you is where translations come from. On its own the mixin already is
a complete translator that answers every message with itself.

```python
from xtr_translation_contracts import TranslatorMixin


class CatalogueTranslator(TranslatorMixin): ...
```

`replace_parameters(message, parameters)` is the replacement step on its own: one pass, the
longest name wins at each position, what a value put in is never scanned again, and values are
written with `str`. `get_pluralization_rule(number, locale)` is the shared plural-form table:
the position a locale's rules pick for a number.

Then prove the implementation with the conformance suite, shipped under the `testing` extra:

```python
from xtr_translation_contracts.testing import TranslatorTestCase


class TestCatalogueTranslator(TranslatorTestCase):
    def create_translator(self) -> TranslatorInterface:
        return CatalogueTranslator()
```

## Errors

| Error | Raised when |
| --- | --- |
| `TranslationError` | Never directly — the base every translation error derives from, an implementation's included |
| `InvalidArgumentError` | A locale is malformed, or no plural form covers the count (also a `ValueError`) |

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
