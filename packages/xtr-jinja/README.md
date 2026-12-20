<div align="center">

# xtr-jinja

**Templates rendered through one shared async Jinja environment: a template folder per bundle the application can override, extensions, lint and debug commands, a compiled template cache and a profiler panel.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="asyncio" src="https://img.shields.io/badge/asyncio-native-1f6feb">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

Every library that draws a page, a mail body or a generated file ends up with the same chores.
Find the template. Let the application change it without editing the package. Escape what must be
escaped. Compile once, not on every request. Say a template is broken before a user finds out.
Done package by package, each one gets a slightly different answer.

This package is the one answer. It builds a single async `jinja2.Environment` for the application
and reads every template through one loader that has a namespace per bundle. `@blog/post.html.j2`
is the `post.html.j2` the `blog` bundle ships, and a copy in the application's
`templates/bundles/blog/` replaces it without anyone touching the package. The rest hangs off that
environment: extensions that are plain services, bridges to the other xtr libraries, `lint:jinja`
and `debug:jinja`, a compiled-template cache and a `jinja` panel in the web profiler.

The web profiler's pages and every panel any package ships render through it. xtr-maker builds its
own synchronous environment from the same loader and factory.

## Install

```sh
uv add xtr-jinja
```

Requires Python 3.14.4+. The package depends on Jinja2 (held to `>=3.1.6,<3.2`, because the
profiler hooks subclass engine internals), `markupsafe`, [xtr-clock](../xtr-clock) and
[xtr-dependency-injection](../xtr-dependency-injection).

Nothing else is needed. The commands, the template extensions of the other libraries and the
profiler panel are wired when the package they belong to is installed and its bundle is active:
[xtr-console](../xtr-console), [xtr-translation](../xtr-translation),
[xtr-serializer](../xtr-serializer), [xtr-workflow](../xtr-workflow),
[xtr-security](../xtr-security), [xtr-security-csrf](../xtr-security-csrf),
[xtr-stopwatch](../xtr-stopwatch), [xtr-asset](../xtr-asset), [xtr-csp](../xtr-csp) and
[xtr-http-kernel](../xtr-http-kernel). Any of them can be missing; the rest keeps working.

## Quick start

With the bundle listed (see [Use in an application](#use-in-an-application)), a template under the
project's `templates/` directory is a name away:

```jinja
{# templates/hello.html.j2 #}
<p>{% block greeting %}Hello {{ name }}{% endblock %}, welcome to {{ site_name }}.</p>
```

```python
import asyncio

from xtr_dependency_injection import Kernel
from xtr_jinja import TemplateRendererInterface


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        print(await renderer.render("hello.html.j2", {"name": "<Ana>"}))
        # <p>Hello &lt;Ana&gt;, welcome to Bookshop.</p>


asyncio.run(main())
```

`TemplateRendererInterface` is what application code asks for. It has three methods:

| Method | Returns |
|---|---|
| `await render(name, context=None)` | the template as one string |
| `stream(name, context=None)` | an async generator of the pieces, as they render; the template is loaded now and renders as they are read. A reader stopping early closes it, `async with contextlib.aclosing(renderer.stream(...)) as pieces:` |
| `await render_block(name, block, context=None)` | one block of the template, rendered alone: a block inherited from the layout renders as the layout has it, and `super()` works. A block no template of the chain defines renders as `""` |

`render_block` follows the layout a constant `{% extends "layout.html.j2" %}` at the top of the
template names, up the whole chain. A template that picks its layout as it renders, from a variable
or inside a condition, renders its own blocks only. What a template does outside its blocks (an
`{% import %}`, a top-level `{% set %}`) does not run, in it or in its layouts: pass what a block
needs in its context.

A service takes it by type, like any other:

```python
# app/welcome.py
from xtr_dependency_injection import as_service
from xtr_jinja import TemplateRendererInterface


@as_service
class Welcome:
    def __init__(self, renderer: TemplateRendererInterface) -> None:
        self._renderer = renderer

    async def greeting(self, name: str) -> str:
        return await self._renderer.render_block("hello.html.j2", "greeting", {"name": name})
```

In a route, ask for it the same way: `renderer: Injected[TemplateRendererInterface]`. The
`jinja2.Environment` itself is a service too, for the rare thing the renderer does not cover.

The environment is async. A filter, a function or a variable that returns an awaitable is awaited
for the template, so a template can reach a service that answers asynchronously. The other side of
that: never call `Template.render()` on it. It starts an event loop of its own and fails inside a
running one. Go through the renderer, or call `render_async()` on a template yourself.

### Without the container

Nothing in the library needs the container; only `xtr_jinja.bundle` does. By hand, an environment is
three objects:

```python
import asyncio

from xtr_jinja import EnvironmentOptions, FilesystemLoader, TemplateRenderer, create_environment

environment = create_environment(
    EnvironmentOptions(strict_variables=True, trim_blocks=True, lstrip_blocks=True),
    FilesystemLoader(["templates"]),
    extensions=[],
    globals_={"site_name": "Bookshop"},
)
renderer = TemplateRenderer(environment)

print(asyncio.run(renderer.render("hello.html.j2", {"name": "Ana"})))
# <p>Hello Ana, welcome to Bookshop.</p>
```

`TemplateRenderer` refuses an environment that is not async, with a `LogicError`.
`EnvironmentOptions` takes the engine's own defaults (no whitespace trimming, say) except that
templates compile to coroutines and escaping follows each template's file name. The bundle sets
its own, listed under [Configuration](#configuration).

## Templates and namespaces

A template name is a path, optionally prefixed with a namespace:

| Name | Read from, the first directory holding the file winning |
|---|---|
| `page.html.j2` | the configured `paths` that name no namespace, then `default_path` |
| `@blog/post.html.j2` | `paths` configured for `blog`, then `<default_path>/bundles/blog/`, then the `templates/` directory of the bundle named `blog` |
| `@!blog/post.html.j2` | the `templates/` directory of the bundle named `blog`, and nothing else |
| `@emails/welcome.txt.j2` | the directories configured under `emails`, in order |

Every active bundle is a namespace named after it, the name given to `@as_bundle("blog")`. Its
templates live in a `templates` directory beside the package's code: the directory
`Bundle.get_path()` names, the top-level import package of the module that defines the bundle
unless the bundle overrides it. The bundle needs to declare nothing:

```python
# acme_blog/bundle.py
from xtr_dependency_injection import Bundle, as_bundle


@as_bundle("blog")
class BlogBundle(Bundle): ...
```

```
acme_blog/
├── bundle.py
└── templates/
    └── post.html.j2          <h1>{{ title }}</h1> from the bundle
templates/
└── bundles/
    └── blog/
        └── post.html.j2      <h1>{{ title }}</h1> from the application, over
                              {% include '@!blog/post.html.j2' %}
```

The application's copy under `templates/bundles/<bundle name>/` is searched first, so it replaces
the bundle's. `@!blog/...` is how that copy still reaches the original, to wrap it or to
extend it:

```python
import asyncio

from xtr_dependency_injection import Kernel
from xtr_jinja import TemplateRendererInterface


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        context = {"title": "Hello"}
        print(await renderer.render("@blog/post.html.j2", context))
        # <h1>Hello</h1> from the application, over <h1>Hello</h1> from the bundle
        print(await renderer.render("@!blog/post.html.j2", context))
        # <h1>Hello</h1> from the bundle
        print(await renderer.render("@emails/welcome.txt.j2", {"name": "Ana"}))
        # Welcome, Ana


asyncio.run(main())
```

`include`, `extends`, `import` and `from` take the same names, so a layout a bundle ships is
`{% extends "@blog/layout.html.j2" %}` in the application, and its own copy of that layout wins
the same way.

- **Nothing is read from disk while the container is built.** Every directory a template may live
  in is handed to the loader by name and looked at when a template is asked for. A directory that
  does not exist is skipped, and is searched as soon as it appears, so a bundle that ships no
  templates costs nothing and an override directory can be created while the application runs.
- **A name cannot leave its directories.** A name with a `..` segment, an absolute name, one with
  a NUL byte, an unknown namespace, and `@name` with no path all raise `jinja2.TemplateNotFound`,
  whatever is on disk. A name built from user input cannot reach another file.
- **A relative directory** in `paths` is the project directory's (`kernel.project_dir`).
- **Editing a file** is noticed when `auto_reload` is on, which it is in debug mode: the template
  is compiled again once its file changes or disappears.
- **`debug:jinja @blog/post.html.j2`** shows which copy wins and which it hides; see
  [Commands](#commands).

## Configuration

Settings are a frozen `JinjaConfig`, built with no arguments and valid that way, returned from a
`@configure` function:

```python
# app/config/packages/jinja.py
from xtr_dependency_injection import configure
from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        paths={"%kernel.project_dir%/emails": "emails"},
        globals={"site_name": "Bookshop"},
        extensions=("jinja2.ext.do",),
    )
```

| Field | Default | What it sets |
|---|---|---|
| `default_path` | `"%kernel.project_dir%/templates"` | the application's templates; also the parent of `bundles/<bundle name>/`, where its overrides live. Published as the parameter `jinja.default_path` |
| `paths` | `{}` | more template directories, each mapped to the namespace it serves, or to `None` for names without one. Searched before `default_path` and before a bundle's own directories |
| `globals` | `{}` | variables every template sees, plain values only. One named `app` replaces the application variable |
| `autoescape_service` | `None` | a service class deciding from a template's name whether its output is HTML-escaped; without one the file name decides, see [Escaping](#escaping) |
| `autoescape_service_method` | `"__call__"` | the method of that service that decides |
| `cache` | `True` | where compiled templates are kept: `True` for `jinja` under `kernel.cache_dir`, a directory of your own, or `False` for none, see [Cache](#cache) |
| `debug` | `None` | debug mode, which adds the `{% debug %}` tag; `kernel.debug` when `None` |
| `strict_variables` | `None` | whether reading a variable nobody defined is an error (`UndefinedError`); follows `debug` when `None`. Otherwise it renders empty, attributes of it too |
| `auto_reload` | `None` | whether a template is compiled again once its file changes; follows `debug` when `None` |
| `optimized` | `True` | whether the compiler folds what it can work out ahead of rendering, see [Cache](#cache) |
| `file_name_pattern` | `("*.j2", "*.jinja")` | which file names `lint:jinja`, the cache warmer and the translation extractor take for templates |
| `trim_blocks` | `True` | remove the first newline after a block tag |
| `lstrip_blocks` | `True` | remove the spaces and tabs before a block tag on its line |
| `keep_trailing_newline` | `False` | keep a template's final newline |
| `cache_size` | `400` | compiled templates kept in memory; `0` keeps none, a negative size keeps them all |
| `extensions` | `()` | dotted names of engine extensions to load, such as `"jinja2.ext.do"` |

`%kernel.project_dir%` and the other kernel parameters work in `default_path`, `paths` and a
`cache` directory. A `cache` that is neither a switch nor a directory, an empty `default_path`,
and an `autoescape_service` without the method named are refused with a `LogicError` as the
configuration is built.

The `app` variable every template sees has `app.environment` (`"prod"`), `app.debug`, and, with
the security bundle active, `app.user` and `app.token`, see [Bridges](#bridges).

## Escaping

The engine knows one escaping mode, HTML, so a template is either escaped or not escaped at all.
Which one follows the template's name. The `.j2` or `.jinja` suffix only says the file is a
template, so the extension before it names what the template produces:

| Template | Output |
|---|---|
| `page.html.j2`, `feed.xml.j2`, `a.htm`, `a.xhtml` | escaped |
| `notes.txt.j2`, `tool.py.jinja`, `site.css.j2`, `app.js.j2`, `data.json.j2` | not escaped |
| `partial.j2`, `README`, an extension nobody listed | escaped |
| a template built from a string | escaped |

Escaping is the default because an unescaped value in HTML is the expensive mistake. Text, Python
and JSON are not HTML, so escaping them corrupts them. A stylesheet, a script and a JSON document
do not render safely either way, because HTML escaping is not their escaping: they render as
written, and what they embed is the template's to escape.

```python
from xtr_jinja import FileExtensionEscapingStrategy

assert FileExtensionEscapingStrategy.guess("page.html.j2")
assert not FileExtensionEscapingStrategy.guess("notes.txt.j2")
assert FileExtensionEscapingStrategy.guess(None)
```

To decide yourself, name a service class and the method that answers. It is built by the container,
so it can take what it needs:

```python
# app/config/packages/jinja.py
from xtr_dependency_injection import configure
from xtr_jinja.bundle import JinjaConfig


class EscapeEverything:
    def should_escape(self, name: str | None) -> bool:
        return True


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        autoescape_service=EscapeEverything,
        autoescape_service_method="should_escape",
    )
```

## Extensions

An extension adds filters, functions, tests, variables and tags to the environment. There are two
ways to write one, and both are services, so both can take what they need in the constructor.

### Decorate methods

Any class declaring a method with `@as_jinja_filter`, `@as_jinja_function` or `@as_jinja_test` is
found by the bundle, registered and wired. It needs no tag and no registration:

```python
# app/formatting.py
from jinja2.runtime import Context
from markupsafe import escape
from xtr_jinja import as_jinja_filter, as_jinja_function, as_jinja_test


class Formatting:
    @as_jinja_filter
    def shout(self, value: str) -> str:
        return value.upper()

    @as_jinja_filter(name="emphasis", is_safe=True)
    async def emphasize(self, value: str) -> str:
        return f"<em>{escape(value)}</em>"

    @as_jinja_function(name="initial", needs_context=True)
    def first_letter_of(self, context: Context, key: str) -> str:
        return str(context.get(key, "?"))[:1]

    @as_jinja_test(name="short")
    def is_short(self, value: str) -> bool:
        return len(value) < 5
```

```python
import asyncio

import jinja2
from xtr_dependency_injection import Kernel


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        source = "{{ 'ab'|shout }} {{ 'x<y'|emphasis }} {{ initial('who') }} {{ 'abc' is short }}"
        print(await environment.from_string(source).render_async({"who": "Ana"}))
        # AB <em>x&lt;y</em> A True


asyncio.run(main())
```

Each decorator takes the same keywords:

| Keyword | Default | Meaning |
|---|---|---|
| `name` | the method's name | the name templates use |
| `needs_context` | `False` | pass the render context as the first argument after `self` |
| `needs_environment` | `False` | pass the environment as the first argument after `self`; not with `needs_context` |
| `is_safe` | `False` | the result is markup, so autoescaping leaves it as is (not for a test) |

The method is called on the service the container builds, and may be `async`. For a filter, the
value before the pipe is the first argument after `self`, and the filter's own arguments follow.
A filter and a test may share a name; two filters, two functions or two tests may not.

**A filter or a test reading state that changes per request**, such as the locale, the user or
anything else of the unit of work, must be `async` or ask for the context (`needs_context=True`,
or `jinja2.pass_context` in an extension class), even if it leaves the context unread. The engine
calls a synchronous filter or test that asks for nothing while the template compiles, when its
arguments are constants (`{{ "Hello"|in_shop }}`), and keeps that result in the compiled template,
in memory and in the compiled-template cache. Every later render, for any request, would get it.
`optimized=False` does not prevent this. A function is always called as the template renders.

```python
# app/shop.py
from contextvars import ContextVar

from jinja2.runtime import Context
from xtr_jinja import as_jinja_filter

current_shop: ContextVar[str] = ContextVar("current_shop", default="Bookshop")


class Shop:
    @as_jinja_filter(needs_context=True)
    def in_shop(self, context: Context, text: str) -> str:
        # The context goes unread; asking for it keeps the call at render time.
        return f"{text} at {current_shop.get()}"
```

### Write an extension class

A subclass of `AbstractExtension` overrides only the getters it adds on. Register it as a service
and it is tagged `jinja.extension` without being told:

```python
# app/shop_extension.py
from collections.abc import Callable, Mapping
from typing import final, override

import jinja2.ext
from jinja2 import nodes
from jinja2.parser import Parser
from xtr_clock import ClockInterface
from xtr_dependency_injection import as_service
from xtr_jinja import AbstractExtension


class ShopNameTag(jinja2.ext.Extension):
    """``{% shop_name %}`` writes the name the extension below put on the environment."""

    tags = {"shop_name"}  # noqa: RUF012 -- the engine reads the tags from this class attribute

    @override
    def parse(self, parser: Parser) -> nodes.Node:
        lineno = next(parser.stream).lineno
        return nodes.Output([self.call_method("read", lineno=lineno)], lineno=lineno)

    def read(self) -> str:
        return str(vars(self.environment)["shop_name"])


@final
@as_service
class ShopExtension(AbstractExtension):
    def __init__(self, clock: ClockInterface) -> None:
        self._clock = clock

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"today": self.today}

    @override
    def get_tags(self) -> list[type[jinja2.ext.Extension]]:
        return [ShopNameTag]

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        return {"shop_name": "Bookshop"}

    def today(self) -> str:
        return self._clock.now().date().isoformat()
```

```python
import asyncio

import jinja2
from xtr_dependency_injection import Kernel


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        rendered = await environment.from_string("{% shop_name %}, {{ today() }}").render_async()
        print(rendered)
        # Bookshop, 2026-12-14


asyncio.run(main())
```

The six getters are the whole contract, `ExtensionInterface`:

| Getter | Adds |
|---|---|
| `get_filters()` | filters, `value|name` |
| `get_functions()` | functions, `name(...)` |
| `get_tests()` | tests, `value is name` |
| `get_globals()` | variables every template sees |
| `get_tags()` | engine extensions (`jinja2.ext.Extension` classes) that add tags to the syntax |
| `get_environment_attributes()` | attributes set on the environment |

A tag extension is built by the engine, so it cannot be handed a service. It reads one from the
environment instead: `get_environment_attributes()` is how the service reaches it, as
`self.environment.<name>`. A name that is already an attribute of the environment is refused.

Extensions are read once, when the environment is built. Two of them offering the same name of the
same kind, or an extension and a configured global, raise a `LogicError` naming both. An extension
may replace one of the engine's own filters. A tag two extensions both claim is refused too. The
`jinja.extension` tag takes an optional `priority`: the higher an extension's, the earlier it is
read.

### A loader of your own

A service tagged `jinja.loader` joins the chain the environment reads templates through. The
bundle's own loader has priority `0`; the higher a loader's priority, the earlier it is asked, and
a name nobody has raises `TemplateNotFound`:

```python
# app/snippet_loader.py
import jinja2
from xtr_dependency_injection import as_service, autoconfigure


@as_service
@autoconfigure(tags=[("jinja.loader", {"priority": 10})])
class SnippetLoader(jinja2.DictLoader):
    def __init__(self) -> None:
        super().__init__({"snippet.txt.j2": "A snippet from memory"})
```

One tagged loader is the environment's own; several are chained with a `jinja2.ChoiceLoader`.
With none, the container refuses to build, with a `LogicError`.

### By hand

`AttributeExtension` builds the same extension from an instance, for an environment made without
the container:

```python
import asyncio

from xtr_jinja import (
    AttributeExtension,
    EnvironmentOptions,
    FilesystemLoader,
    TemplateRenderer,
    as_jinja_filter,
    create_environment,
)


class Formatting:
    @as_jinja_filter
    def shout(self, value: str) -> str:
        return value.upper()


environment = create_environment(
    EnvironmentOptions(),
    FilesystemLoader(["templates"]),
    extensions=[AttributeExtension(Formatting())],
    globals_={},
)
print(asyncio.run(TemplateRenderer(environment).render("hello.html.j2", {"name": "ana"})))
```

## Bridges

The extensions of the other xtr libraries ship with this package and are wired only when what they
bridge is active. None is a dependency, none makes this package require another bundle, and an
application without one never imports its package.

| Bridge | Adds to templates | Wired when |
|---|---|---|
| translation | the `trans` filter, the `t()` function, the `{% trans %}` and `{% trans_default_domain %}` tags, and a message extractor for `translation:extract` | the `translation` bundle is active |
| serializer | the `serialize` and `normalize` filters | the `serializer` bundle is active |
| workflow | the seven `workflow_*` functions | the `workflow` bundle is active |
| security | the `is_granted()` function, and `app.user` and `app.token` | the `security` bundle is active |
| csrf | the `csrf_token()` function | xtr-security-csrf is installed and a token manager is registered; the security bundle does when a firewall asks for forgery protection |
| stopwatch | the `{% stopwatch %}` tag | xtr-stopwatch is installed |
| asset | the `asset()`, `asset_version()`, `asset_integrity()`, `entry_script_tags()` and `entry_link_tags()` functions | the `asset` bundle is active |
| csp | the `csp_nonce()` function, and the `{% csp_script %}` and `{% csp_style %}` tags | the `csp` bundle is active |

A template using a filter or a tag that is not wired does not compile: `lint:jinja` reports the
unknown filter or tag, and loading it raises `TemplateAssertionError` or `TemplateSyntaxError`. A
function that is not wired (`is_granted()`, `csrf_token()`, `t()`, `workflow_can()`, `asset()`,
`csp_nonce()`) is an undefined name, so the template compiles and its render raises
`jinja2.UndefinedError`.

### Translation

```jinja
{{ "Hello %name%"|trans({"%name%": name}, "greetings") }}
{{ "Hello"|trans(domain="greetings", locale="fr") }}
{{ "%count% apples"|trans(count=3) }}
{{ t("Hello")|trans }}

{% trans count n with {"%name%": name} from "shop" into "fr" %}
    %count% apples for %name%
{% endtrans %}
```

- **`trans(message, arguments=None, domain=None, locale=None, count=None)`** takes a string or a
  translatable. `count` is written in as `%count%` and picks the plural form. For a translatable,
  which carries its own parameters, the second argument is the locale.
- **`t(message, parameters=None, domain=None)`** makes a message to translate later. Pass it to
  `trans`, or hand it to code that does.
- **`{% trans %}`** takes its clauses in this order: `count`, `with`, `from` (the domain), `into`
  (the locale). All are optional. The message is the text up to `{% endtrans %}`, trimmed, with
  `%%` read as `%`, and it holds no variable or tag; a `%name%` placeholder takes the template
  variable of that name unless `with` gives it.
- **In an escaped template** the translation is markup, so it may hold HTML, and every parameter
  but a number is escaped before it is written in. A translatable parameter is translated first,
  then escaped, so only the message's own catalogue text is written in as markup.
- **`{% trans_default_domain "admin" %}`** names the domain of every `trans` filter and `{% trans %}`
  after it that names none, up to the end of the block it is written in, or of the template. Write
  it at the top level of a template or of a block, not inside another tag. It does not reach a
  template that is included or extended, which keeps its own default.
- **`translation:extract`** finds the messages of every template that matches `file_name_pattern`.
  It reads the literal messages of `trans`, `t()` and `{% trans %}`, with the domain named, the
  template's default domain, or `messages`. A message or a domain computed as the template runs is
  filed under `_undefined`, and a template that does not parse is skipped; `lint:jinja` is what
  reports it.

### Serializer

`{{ book|serialize }}` writes `book` as JSON; `{{ book|serialize("json", context) }}` passes options
for the call. `{{ book|normalize }}` is its plain data, dictionaries, lists and scalars, for the
template to read. Both are synchronous and escape their result like any other value.

### Workflow

Each function finds the workflow moving the subject through the registry, and takes a `name` when
several workflows move it:

| Function | Answers |
|---|---|
| `workflow_can(subject, transition, name=None)` | whether the transition is enabled |
| `workflow_transitions(subject, name=None)` | every enabled transition |
| `workflow_transition(subject, transition, name=None)` | the first enabled transition of that name, or `None` |
| `workflow_has_marked_place(subject, place, name=None)` | whether the subject is in the place |
| `workflow_marked_places(subject, place_name_only=True, name=None)` | the places the subject is in, with their token counts when `place_name_only` is false |
| `workflow_metadata(subject, key, metadata_subject=None, name=None)` | a metadata entry of the workflow, of a place or of a transition |
| `workflow_transition_blockers(subject, transition, name=None)` | why the transition is blocked |

```jinja
{% if workflow_can(post, "publish") %}<button>Publish</button>{% endif %}
```

A subject no workflow moves, or one several do with no `name`, raises the workflow package's
`InvalidArgumentError`.

### Security

```jinja
{% if is_granted("ROLE_ADMIN") %}<a href="/admin">Admin</a>{% endif %}
Signed in as {{ app.user.get_user_identifier() }}
```

The answer is the current user's. The checker and the token storage belong to the unit of work the
template is rendered in, the request, message or command being handled, and are read the moment
the template asks. One environment serves every request, and each sees its own user. Rendering
outside a unit of work raises a `JinjaRuntimeError`.

`app.user` and `app.token` are awaitables, because the read is asynchronous. A template rendered by
this environment awaits them for itself, so `{{ app.user.get_user_identifier() }}` just works and
`{{ app.user }}` is the user. Code awaits them: `await app.user`. Both are `None` before
authentication. Without the security bundle, reading either raises a `JinjaRuntimeError` that says
to install and activate xtr-security.

### CSRF

`{{ csrf_token("delete-post") }}` is the value of the forgery token for that id, minted when none is
stored yet, from the current request's session. Outside a unit of work it raises a
`JinjaRuntimeError`. Where no token manager was registered the function is not defined, and a
template calling it raises `jinja2.UndefinedError` as it renders.

### Stopwatch

```jinja
{% stopwatch "product list" %}{% for product in products %}...{% endfor %}{% endstopwatch %}
```

The event is named by any expression and timed in the category `template`, so it shows on the
profiler's timeline. The tag is registered whenever xtr-stopwatch is installed, so a template using
it renders everywhere. It times only in debug mode and only when a `Stopwatch` service exists, and
only inside a request the profiler opened a section for. Otherwise it compiles to what it
encloses, at no cost. A `{% stopwatch %}` with no name is a syntax error.

### Asset

```jinja
{{ entry_link_tags("src/main.ts") }}
{{ entry_script_tags("src/main.ts") }}
<img src="{{ asset("images/logo.png", "images") }}" alt="">
```

| Function | Answers |
|---|---|
| `asset(path, package=None)` | the URL of `path` in the package, versioned |
| `asset_version(path, package=None)` | the version of `path`: for a manifest, the file the build wrote |
| `asset_integrity(path, package=None)` | the integrity hash the package's manifest wrote for `path`, or `""` |
| `entry_link_tags(entry, package=None, attributes=None)` | the stylesheets of a build's entry point |
| `entry_script_tags(entry, package=None, attributes=None)` | the entry's module script, and a `modulepreload` for each chunk it imports |

- **`package`** names the asset package; none is the default one. An unknown package raises the
  asset package's `PackageNotFoundError`, and a path or an entry its manifest does not have raises
  `AssetNotFoundError` naming the closest ones. A package that reads no manifest has no entries and
  no integrity hashes, and asking for them raises `ManifestError`.
- **Every function is async**, so the engine never folds a call with constant arguments into the
  compiled template. A manifest the build rewrites, read again in debug mode, reaches the next
  render of a template compiled before it.
- **The entry tags skip the files the response loads already**, so two entries sharing a chunk, or
  one entry written by a layout and by a partial, load it once. What the response loaded belongs
  to the unit of work the template renders in, and rendering the tags outside one raises a
  `JinjaRuntimeError`.
- **`attributes`** go on every tag: `{"defer": True}` writes the name alone, and `False` or `None`
  leaves the attribute out.
- **With the csp bundle active**, every tag carries the request's nonce. The script and preload
  tags sign `script-src` with it, and the stylesheets `style-src`; the request has one nonce for
  both, so a dev server's stylesheet entry, written by `entry_script_tags`, carries it too. A
  `nonce` given in `attributes` wins, and `{"nonce": None}` writes none.

In debug mode, with the package's dev server running, the entry tags load the entry from the dev
server instead; see [xtr-asset](../xtr-asset).

### Content security policy

```jinja
<script nonce="{{ csp_nonce("script") }}">start()</script>
{% csp_script %}<script>start({{ settings|tojson }})</script>{% endcsp_script %}
{% csp_style %}<style>p { color: red }</style>{% endcsp_style %}
```

- **`csp_nonce(usage)`** is the request's nonce. `"script"` lets it sign `script-src`, and
  `"style"` `style-src`; any other usage raises a `LogicError`. It is the nonce the response's
  header carries, a streamed page's included: the header is written after a page renders, and
  before a streamed one, with the nonce minted first.
- **`{% csp_script %}` and `{% csp_style %}`** render what they enclose as written, and add the
  hash of the code inside its one `<script>` or `<style>` element to `script-src` or `style-src`.
  The hash is of the code as rendered, its variables written in. A block holding anything else
  raises the csp package's `InvalidInlineContentError`.
- **A streamed template** renders after the headers left, so a hash can no longer reach them: the
  tags raise the csp package's `PolicySealedError` there. Use the nonce in a streamed template.
- **Both read the policy of the unit of work** the template renders in, the request being handled.
  Outside one they raise a `JinjaRuntimeError`.

## Commands

With xtr-console active, two commands are registered.

### `debug:jinja`

```sh
<script> debug:jinja                      # functions, filters, tests, globals, then every namespace
<script> debug:jinja --filter=date        # only what has "date" in its name
<script> debug:jinja --format=json        # the same, for a tool
<script> debug:jinja @blog/post.html.j2   # which file wins, and which it hides
```

Without a name it lists the functions, filters, tests and globals of the environment, sorted, with
the parameters each takes (the context or environment a callable asks for first is left out), then a
table of every namespace and its directories, shown relative to the project when they are in it.
`--filter` keeps the entries with that text in their name and leaves the table out. It also warns of
a directory under `<default_path>/bundles/` that matches no active bundle, naming the closest.

With a name it shows the matched file, the files it overrides, and the directories configured for
its namespace. A name matching nothing exits 1 with the closest names; so does a malformed one.

`--format` is `txt` or `json`; any other value is refused by the console with exit code 2. The JSON
holds `functions`, `filters`, `tests`, `globals`, `loader_paths` and `warnings`, each only when it
has something to say. For a name it holds `matched_file`, `overridden_files` and `loader_paths`.

### `lint:jinja`

```sh
<script> lint:jinja                       # every template directory of every namespace
<script> lint:jinja templates             # a directory
<script> lint:jinja templates/page.html.j2
<script> lint:jinja @blog                 # every directory of a namespace
<script> lint:jinja @blog/emails          # a sub-path of it
cat page.html.j2 | <script> lint:jinja -  # standard input
<script> lint:jinja --format=json --excludes=vendor
```

Each template is compiled, not rendered, so a syntax error, an unknown filter, test or tag and a
call to an unregistered extension are all found, and nothing is written to the cache. The first
error of a template is shown with three lines of context. The exit code is `1` when any template
has an error, and `0` otherwise.

- `--format` is `txt`, `json` or `github`. It defaults to `github` when `GITHUB_ACTIONS` is set and
  `txt` otherwise. `github` adds a `::error file=...,line=...::message` line per error, which the CI
  turns into an annotation. `json` is a list of `{file, valid}` with `line` and `message` for a
  template that is not valid.
- `-v` prints `OK in <file>` for each valid template.
- `--excludes` leaves out directories under the one being linted, by name or by path.
- Only files matching `file_name_pattern` count when a directory is linted. A file named on the
  command line is linted whatever its name.
- A registered directory that does not exist is skipped, not an error, so a bundle that ships no
  templates is fine. A path that is not readable, or a namespace with no directories, exits 1. So
  does a path within a namespace that climbs out of its directories, `@blog/../..` or an absolute
  one, which the loader would never read either.
- A file that is not UTF-8 is one more invalid template, reported at the line of its first byte
  that is not, and the other files are still linted.
- With no argument it also lints the templates every active bundle ships. A bundle's template using
  what another package's extension adds does not compile where that package is not active; lint the
  application's own templates alone with `lint:jinja templates`.

## Cache

Compiled templates are kept under `<kernel.cache_dir>/jinja`, so the second process to render a
template skips compiling it. `cache=False` keeps none, and `cache="<directory>"` puts them in one
of your own.

- **Nothing is written until a template is compiled.** The directory is created on the first write,
  never when the container is built, and recreated if it was removed while the application ran.
  An application that renders nothing never touches the disk.
- **Keys are salted** with everything that shapes the code a template compiles to: the Jinja2
  version, whether the environment is async, the whitespace options, `optimized`, the escaping
  strategy, the environment, template and code generator classes, the tag extensions, whether the
  `{% stopwatch %}` tag times, and how every filter, test and function asks to be called. Two configurations sharing a directory never load
  each other's code, and changing an option takes effect without clearing anything.
- **By hand**, `EnvironmentOptions(cache_dir="var/jinja")` does the same. What it builds is a
  `SaltedFileSystemBytecodeCache` keyed by `environment_salt(...)`, both exported.
- **`cache:warmup`** compiles every template that matches `file_name_pattern` ahead of the first
  request. The warmer is optional: a template is compiled the first time it renders too, so skipping
  it costs a slower first render and never a wrong one. A template that does not compile is skipped,
  because it may call something only another environment has, and the first render or `lint:jinja`
  is where it is reported. So is a file that is not UTF-8. With `cache=False` no warmer is registered. Nothing is rendered.
- **`cache:clear`** empties `kernel.cache_dir`, the compiled templates with it, then warms the cache
  up again; `--no-warmup` leaves it empty.
- **Editing a template** is picked up as the file's modification time changes, while `auto_reload`
  is on. In production, with it off, a changed template needs `cache:clear` or a new release.
- **The escaping service is salted by name.** The key names the `autoescape_service` class and
  method, not what they answer. Changing which templates it escapes, under the same names, keeps
  loading templates compiled with the old answer until `cache:clear`.
- **Only the application may write to the directory.** A compiled template is Python bytecode,
  loaded and run as code when a template is rendered. Whoever can write a file there can run code
  in the application, so keep the directory owned by the application's user and writable by it
  alone, never shared with other users or services, and never inside a directory a web server
  publishes.
- **Constant calls are folded.** A synchronous filter or test asking for nothing, called with
  constant arguments as in `{{ "a"|shout }}`, is evaluated while compiling and the result is
  stored. The engine always does this where the result is written out; `optimized` extends it to
  every other expression, such as an `{% if %}` condition. Changing only the body of such a filter
  therefore keeps the stale result in the cache until `cache:clear`. Anything the template
  computes at render time, a filter asking for the context and an `async` filter are never
  folded, which is why a filter reading per-request state must be one of them, see
  [Extensions](#extensions).

## Profiler panel

With [xtr-http-kernel](../xtr-http-kernel)'s profiler on, which the web profiler does in
development, the bundle registers a `jinja` panel and builds its environment with hooks that
record every template, block and macro a profiled request renders. It shows:

- the **render time**, and the count of templates, blocks and macros, in the toolbar and the menu;
- the **rendered templates**, each with how many times it rendered, first rendered first;
- the **call graph**: every rendering under the one it ran in, with its inclusive time and its
  own, the time without what ran under it.

When a `Stopwatch` exists, each template also shows on the request's timeline as an event of the
category `template`.

The recording belongs to the request being profiled, so requests served at once never mix, and a
request that is not profiled records nothing. A page rendering part-way and failing still shows the
tree up to the failure, and a streamed body is collected after the response has gone out. The
render time is the time the templates took, added up. What the request spent elsewhere, in its
endpoint or its database, is not in it.

Some things to know when reading it:

- The profiler's own pages are rendered through the same environment, so the toolbar's template is
  counted in the request that served it.
- A template imported for its macros is loaded once and kept for the life of the environment. It is
  counted the first time it is imported, not on every request after that. The macros called from it
  are counted every time.
- A request rendering in several tasks at once records every rendering and how long it took, but
  one task's renderings may nest under another's in the call graph.

With the profiler off, nothing is registered. The environment is built without the hooks, compiled
templates carry no recording code, and the panel costs nothing. Whether profiling is on is part of
the cache key.

## Deviations

What this package leaves out, and what works differently from what the engine, or a typical
template integration, does.

- **Escaping** follows the file name, as listed under [Escaping](#escaping). HTML is the only mode
  the engine has, so stylesheets, scripts and JSON are not escaped.
- **`cache`** is one directory. There is no read-only build directory read before the writable
  one, because the build and cache directories are the same here.
- **`globals`** are plain values. A global that needs a service comes from an extension's
  `get_globals()`, which is built by the container.
- **`optimized`** replaces a list of optimizations: it is on or off. Jinja-only additions are
  `trim_blocks`, `lstrip_blocks`, `keep_trailing_newline`, `cache_size` and `extensions`.
- **`app`** carries `environment` and `debug`, and `user` and `token` with the security bundle. It
  has no request, session, locale or flash messages. `app.user` and `app.token` are awaitables,
  auto-awaited in a template and unavailable in a synchronous environment such as xtr-maker's.
- **No `charset` setting.** Template files are read as UTF-8.
- **No date or number formatting filters**, and no settings for them. The engine has none and this
  package adds none.
- **`dump`** is not here. The web profiler ships its own extension with `dump()` and `profiler_dump`.
- **No `path()`, `url()`, `logout_path()` or `logout_url()`**: there is no URL generator to
  call. The asset functions are there only while the asset bundle is active, see [Asset](#asset),
  and there is no import-map helper. No form rendering and themes, validator, YAML, emoji, HTML
  sanitizer or web-link helpers, and no fragment `render()`.
- **No templated e-mail.** The mime package's body renderer is synchronous, and a synchronous call
  cannot run on this async environment. Render the body with `TemplateRendererInterface` and give
  the message the finished text or HTML.
- **No template controller or route**, no runtime loader and `jinja.runtime` tag, no lazy
  extensions and no safe-class pass.
- **`lint:jinja`** has no `--show-deprecations`, because the engine reports none.
- **`app.user` and `is_granted()`** need a unit of work; there is no ambient default.
- **A template tag that holds a service** cannot take it in its constructor, because the engine
  builds the tag. The extension that registers it puts the service on the environment.

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes, and, read backwards, what removing
it undoes.

- **Install**: `uv add xtr-jinja`; the container it plugs into, xtr-dependency-injection, comes
  with it. Install [xtr-console](../xtr-console) beside it for the commands, and the packages named
  under [Bridges](#bridges) for their template extensions.
- **Recipe**: `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `JinjaBundle` and writes `<app>/config/packages/jinja.py` holding the bundle's own
  defaults. There is no environment variable and no ignore line to write; it prints the step it
  cannot make, which is creating the templates directory (see [xtr-recipes](../xtr-recipes)).
- **Activate**: `JinjaBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`, imported
  from `xtr_jinja.bundle`.
- **Brings along**: nothing; the bundle requires no other. The template extensions of other
  libraries are wired when their bundles are active, see [Bridges](#bridges).
- **Configure**: `<app>/config/packages/jinja.py`, where the settings are a `JinjaConfig`, see
  [Configuration](#configuration). The application's templates go in `<project>/templates`; a copy
  in `<project>/templates/bundles/<bundle name>/` overrides the template of that name the bundle
  ships.
- **Environment**: nothing.
- **Ignore**: nothing; compiled templates are cached under `kernel.cache_dir`.
- **Remove**: drop the `BUNDLES` entry and every call rendering a template;
  `uv run xtr-recipes recipes:remove xtr-jinja` deletes `<app>/config/packages/jinja.py`, unless
  you edited it, in which case it is moved aside to `jinja.py.removed`. Then `uv remove xtr-jinja`.
- **Check**: `debug:bundles` lists `jinja` as active.

## Kernel / bundle

List the bundle; the configuration above does the rest:

```python
# app/config/bundles.py
from acme_blog.bundle import BlogBundle
from xtr_console.bundle import ConsoleBundle
from xtr_jinja.bundle import JinjaBundle

BUNDLES = {
    ConsoleBundle: {"all": True},
    JinjaBundle: {"all": True},
    BlogBundle: {"all": True},
}
```

The bundle builds and boots with no configuration, and reads no disk until a template is asked for.
It registers:

| Service | What it is |
|---|---|
| `jinja2.Environment` | the async environment, built from the options, the loader, the extensions and the globals the first time something asks for it |
| `TemplateRendererInterface` | its renderer, aliased to `TemplateRenderer` |
| `FilesystemLoader` | the namespaced loader, tagged `jinja.loader` with priority `0` |
| `EnvironmentOptions` | what the configuration and `kernel.debug` settle on |
| `AppVariable` | the `app` global |
| `TemplateIterator`, `TemplateCacheWarmer` | the names of every template, and the optional warmer using them; with `cache=False` they are not registered |

and, where it applies, the commands, the bridges and the profiler panel.

| Tag | Collected into |
|---|---|
| `jinja.extension` | the environment, by priority, higher first. Carried without being told by any `AbstractExtension` service |
| `jinja.attribute_extension` | an `AttributeExtension` tagged `jinja.extension`. Carried without being told by any class declaring a decorated method |
| `jinja.loader` | the environment's loader, by priority, higher searched first |

The parameter `jinja.default_path` holds the application's templates directory. The environment, its
loader and its options are singletons; the bundle never holds a service that belongs to one unit of
work, so one environment serves every request.

## Errors

Everything this library raises derives from `JinjaError`:

| Error | Raised when |
|---|---|
| `JinjaError` | the root of all of them |
| `LogicError` | a configuration or a declaration that cannot work: an invalid `cache`, two extensions declaring one name, a decorator on a function that is not a method or asking for both the context and the environment, no loader, a renderer given a synchronous environment, a `trans` tag with no translation extension. Raised while building |
| `JinjaRuntimeError` | a template asks for something the current unit of work does not have: `app.user`, `app.token`, `is_granted()` or `csrf_token()` outside one, or `app.user` with the security bundle inactive. A `RuntimeError` as well |

The engine's own errors reach the caller unchanged: `jinja2.TemplateNotFound` for a name nobody has,
`jinja2.TemplateSyntaxError` and `jinja2.TemplateAssertionError` for a template that does not
compile, and `jinja2.UndefinedError` for an undefined variable when `strict_variables` is on.

## Upgrading

What changes for an application moving to 7.11, and what to do about it: [UPGRADING](../../UPGRADING.md).

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-jinja`; run the commands below from there. The `python-xtr-jinja` repository is a
read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest
```

## License

MIT, see [LICENSE](LICENSE).
