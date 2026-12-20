---
name: xtr-jinja
description: How to render templates in an xtr application with xtr-jinja, the one shared async Jinja environment behind a renderer interface, with a template namespace per bundle that the application can override, extensions written as decorated methods or as classes, bridges to translation, serializer, workflow, security, csrf, stopwatch, asset and csp, the lint:jinja and debug:jinja commands, a compiled template cache and a jinja profiler panel. Use when code must render a template or one block of it, when a bundle should ship templates an application can override, when a filter, function, test or tag must be added to templates, when a template must translate, check a role or a workflow transition or mint a CSRF token, when a template loads built assets or needs a CSP nonce or hash, when a template does not compile or the wrong copy of it loads, when escaping, strict variables or the template cache need configuring, when writing a test that renders templates, or when adding JinjaBundle to an application.
---

# xtr-jinja

One `jinja2.Environment` serves the whole application. It is async, it reads every template
through one loader with a namespace per bundle, and everything else (extensions, bridges,
commands, cache, profiler panel) hangs off it. Application code never builds an environment; it
asks for the renderer.

## Quick reference

- `renderer: TemplateRendererInterface` is the service to ask for. `await renderer.render(name,
  context=None)` gives a string, `renderer.stream(name, context=None)` an async generator of
  pieces (close it with `contextlib.aclosing` when you stop reading early),
  `await renderer.render_block(name, block, context=None)` one block, inherited ones
  and `super()` included (`""` when no template of the chain has it).
- The environment is async. Never call `Template.render()` on it; it starts its own event loop and
  fails inside a running one. Use the renderer, or `await template.render_async()`.
- Names: `page.html.j2` is the application's (`<project>/templates`), `@<bundle name>/page.html.j2`
  is a bundle's, and `@!<bundle name>/page.html.j2` is the bundle's copy only, past an override.
  `<project>/templates/bundles/<bundle name>/` holds the application's copies of a bundle's
  templates and wins over the bundle's own.
- A bundle ships templates in `templates/` beside its package's code (`Bundle.get_path()`); it
  declares nothing.
- Extensions: decorate service methods with `@as_jinja_filter`, `@as_jinja_function` or
  `@as_jinja_test` (keywords `name`, `needs_context`, `needs_environment`, `is_safe`), or subclass
  `AbstractExtension` and register it as a service. Tags are `jinja.extension` (collected into the
  environment), `jinja.loader` (a template source), `jinja.attribute_extension`.
- Configuration is `JinjaConfig` returned from `@configure`; every field has a default and the
  bundle builds with none. `cache`, `autoescape_service`, `paths`, `globals`, `extensions` and the
  whitespace switches are the usual ones, see [configuration](references/configuration.md).
- Escaping follows the file name: HTML, XML and unknown extensions are escaped; `txt`, `py`, `css`,
  `js` and `json` are not. The `.j2` or `.jinja` suffix does not count.
- Bridges, wired when their bundle is active: translation, serializer, workflow, security, csrf,
  stopwatch, asset, csp. See [bridges](references/bridges.md). Without one, a template using its filter or tag
  does not compile, and one calling its function raises `UndefinedError` as it renders.
- Commands (with xtr-console): `debug:jinja [name] [--filter] [--format=txt|json]` and
  `lint:jinja [filename...] [--format=txt|json|github] [--excludes]`.
- `cache:warmup` compiles every template; compiled ones live in `<kernel.cache_dir>/jinja` and
  are created on first write. See [cache and profiler](references/cache-and-profiler.md).
- With the http kernel's profiler on, a `jinja` panel shows the templates, blocks and macros each
  request rendered, with the time of each.
- Every error derives from `JinjaError`.

## Render a template

```python
import asyncio

from xtr_dependency_injection import Kernel
from xtr_jinja import TemplateRendererInterface


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        print(await renderer.render("hello.html.j2", {"name": "<Ana>"}))
        # <p>Hello &lt;Ana&gt;, welcome to Bookshop.</p>
        print(await renderer.render_block("hello.html.j2", "greeting", {"name": "Ana"}))
        # Hello Ana
        chunks = [piece async for piece in renderer.stream("hello.html.j2", {"name": "Ana"})]
        print("".join(chunks))


asyncio.run(main())
```

In a service or a route the renderer is a parameter. A service never builds one:

```python
# app/invoice_page.py
from xtr_dependency_injection import as_service
from xtr_jinja import TemplateRendererInterface


@as_service
class InvoicePage:
    def __init__(self, renderer: TemplateRendererInterface) -> None:
        self._renderer = renderer

    async def draw(self, number: str) -> str:
        return await self._renderer.render("hello.html.j2", {"name": number})
```

- A template that does not exist raises `jinja2.TemplateNotFound`, so does a name with `..`, an
  absolute name or an unknown namespace.
- `render_block` renders one block alone, with the context given: the way to answer a partial
  request from a full page template. It follows a constant `{% extends %}` up the chain, so an
  inherited block renders as its layout has it and `super()` works; a layout picked from a
  variable or under a condition is not followed. Code outside the blocks (`{% import %}`,
  a top-level `{% set %}`) does not run: pass what a block needs in its context.
- An undefined variable renders empty, unless `strict_variables` is on (it follows `debug`),
  which raises `jinja2.UndefinedError`.
- A global named in `JinjaConfig.globals` is visible to every template. `app` is always there:
  `app.environment`, `app.debug`, and with security `app.user` and `app.token`.

## Ship templates in a bundle, and override them

A bundle's templates are the `templates` directory beside its package. Name them
`@<bundle name>/...`, with the name given to `@as_bundle`:

```python
# acme_blog/bundle.py
from xtr_dependency_injection import Bundle, as_bundle


@as_bundle("blog")
class BlogBundle(Bundle): ...
```

```
acme_blog/templates/post.html.j2                  the bundle's copy
templates/bundles/blog/post.html.j2               the application's copy, searched first
```

- Rendering `@blog/post.html.j2` gives the application's copy when it exists, else the bundle's.
- Inside the application's copy, `{% include "@!blog/post.html.j2" %}` is the bundle's, so an
  override can wrap the original.
- Directories configured with `paths={"dir": "blog"}` are searched before both.
- Check which file wins with `debug:jinja @blog/post.html.j2`; it also lists the files it hides.
- Nothing is read from disk when the container is built. A missing directory is skipped, so a
  bundle with no templates, or an override directory made later, is fine.

```python
import asyncio

from xtr_dependency_injection import Kernel
from xtr_jinja import TemplateRendererInterface


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        print(await renderer.render("@blog/post.html.j2", {"title": "News"}))
        print(await renderer.render("@!blog/post.html.j2", {"title": "News"}))


asyncio.run(main())
```

## Add a filter, a function or a test

Decorate the methods of any class. The bundle finds the class, registers it and wires it, so it
takes services in its constructor like any other:

```python
# app/pricing.py
from jinja2.runtime import Context
from markupsafe import escape
from xtr_jinja import as_jinja_filter, as_jinja_function, as_jinja_test


class Pricing:
    @as_jinja_filter
    def money(self, value: float, currency: str = "EUR") -> str:
        return f"{value:.2f} {currency}"

    @as_jinja_filter(name="badge", is_safe=True)
    async def label(self, value: str) -> str:
        return f"<b>{escape(value)}</b>"

    @as_jinja_function(needs_context=True)
    def vat(self, context: Context, amount: float) -> float:
        return round(amount * float(context.get("vat_rate", 0.2)), 2)

    @as_jinja_test(name="free")
    def is_free(self, value: float) -> bool:
        return value == 0
```

```python
import asyncio

import jinja2
from xtr_dependency_injection import Kernel


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        source = "{{ 4|money }} {{ 'new'|badge }} {{ vat(10) }} {{ 0 is free }}"
        print(await environment.from_string(source).render_async({"vat_rate": 0.5}))
        # 4.00 EUR <b>new</b> 5.0 True


asyncio.run(main())
```

- The first argument after `self` is the value before the pipe, then the filter's own arguments.
  With `needs_context=True` or `needs_environment=True` the context or the environment comes first.
- `is_safe=True` marks the result as markup. Escape what you build yourself, as above.
- A method may be `async`; the template awaits it. A filter and a test may share a name. Two
  filters, two functions or two tests of one name are a `LogicError` naming both methods.
- Set `name` to rename; the method's name is used otherwise.
- A synchronous filter or test whose answer changes per request (the locale, the user, a context
  variable) takes `needs_context=True`, or is `async`, even if it never reads the context. One
  asking for nothing is called while the template compiles when its arguments are constants, and
  that answer is kept in the compiled template and the cache for every request, whatever
  `optimized` says. In an extension class, wrap such a filter with `jinja2.pass_context`.

## Write an extension class

When one object offers several things, or a tag is needed, subclass `AbstractExtension` and
override the getters it adds on: `get_filters`, `get_functions`, `get_tests`, `get_globals`,
`get_tags` (engine extension classes) and `get_environment_attributes` (what a tag reads from
`self.environment`, since the engine builds a tag and cannot hand it a service):

```python
# app/audit_extension.py
from collections.abc import Callable, Mapping
from typing import final, override

from xtr_clock import ClockInterface
from xtr_dependency_injection import as_service
from xtr_jinja import AbstractExtension


@final
@as_service
class AuditExtension(AbstractExtension):
    def __init__(self, clock: ClockInterface) -> None:
        self._clock = clock

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"audit_stamp": self.stamp}

    @override
    def get_globals(self) -> Mapping[str, object]:
        return {"audit_version": 3}

    def stamp(self) -> str:
        return self._clock.now().isoformat(timespec="seconds")
```

```python
import asyncio

import jinja2
from xtr_dependency_injection import Kernel


async def main() -> None:
    async with await Kernel("app").boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        source = "v{{ audit_version }} {{ audit_stamp() }}"
        print(await environment.from_string(source).render_async())


asyncio.run(main())
```

- An `AbstractExtension` subclass registered as a service carries the tag `jinja.extension` without
  being told. A service not subclassing it adds the tag itself, with an optional `priority`.
- Two extensions offering the same name of one kind, or an extension and a configured global,
  raise a `LogicError`. An extension may replace one of the engine's own filters.
- A service tagged `jinja.loader` (optional `priority`, the higher asked first) adds a template
  source. The bundle's own loader has priority 0.

## Configure

`JinjaConfig` is the whole configuration:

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

- `default_path` is where `page.html.j2` is read and where `bundles/<bundle name>/` overrides
  live. `paths` maps more directories to a namespace, or `None` for names without one.
- `debug`, `strict_variables` and `auto_reload` follow `kernel.debug` while left `None`.
- `cache=False` turns off the compiled-template cache and the warmer; `cache="/some/dir"` moves it.
- `trim_blocks` and `lstrip_blocks` are on, unlike the engine's defaults. `keep_trailing_newline`
  is off.
- `globals` takes plain values. A global that needs a service comes from an extension's
  `get_globals()`.

Every field with its default: [configuration](references/configuration.md).

## Control what is escaped

By default the file name decides, see the quick reference. To decide yourself, give a service
class and the method answering for a name:

```python
# app/config/packages/jinja.py
from xtr_dependency_injection import configure
from xtr_jinja.bundle import JinjaConfig


class EscapeOnlyHtml:
    def should_escape(self, name: str | None) -> bool:
        return name is None or name.endswith((".html", ".html.j2"))


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        autoescape_service=EscapeOnlyHtml,
        autoescape_service_method="should_escape",
    )
```

HTML is the only escaping the engine has. A stylesheet, a script or a JSON template renders as
written and must escape what it embeds itself.

## Use the bridges

A template using a bridge needs no setup beyond its bundle being active:

```jinja
{{ "Hello %name%"|trans({"%name%": name}, "greetings") }}
{% if is_granted("ROLE_ADMIN") %}{{ app.user.get_user_identifier() }}{% endif %}
<input type="hidden" name="_token" value="{{ csrf_token("delete-post") }}">
{% if workflow_can(post, "publish") %}...{% endif %}
{{ post|serialize }}
{{ entry_link_tags("src/main.ts") }}{{ entry_script_tags("src/main.ts") }}
<img src="{{ asset("images/logo.png", "images") }}" alt="">
<script nonce="{{ csp_nonce("script") }}">start()</script>
{% csp_script %}<script>start({{ settings|tojson }})</script>{% endcsp_script %}
```

- `app.user`, `app.token`, `is_granted()`, `csrf_token()`, `entry_link_tags()`,
  `entry_script_tags()`, `csp_nonce()` and the `{% csp_script %}` / `{% csp_style %}` tags belong
  to the unit of work the template renders in: a request, a message or a command. Elsewhere they
  raise a `JinjaRuntimeError`. `app.user` and `app.token` are awaitables that templates await for
  themselves; code writes `await app.user`.
- With the csp bundle active, every entry tag carries the request's nonce, the one the policy
  header sends. In a streamed template the `{% csp_script %}` and `{% csp_style %}` tags raise
  `PolicySealedError`, because the header left before they rendered; use `csp_nonce()` there.
- `{% trans_default_domain "admin" %}` goes at the top level of a template or of a block, not
  inside another tag.
- `{% trans %}` holds plain text and `%name%` placeholders, not variables or tags.
- Every function, filter and tag of each bridge: [bridges](references/bridges.md).

## Lint, debug and warm up

```sh
<script> lint:jinja                      # every template directory of every namespace
<script> lint:jinja @blog                # one namespace
<script> lint:jinja --format=json        # for a tool; "github" annotates a pull request
<script> debug:jinja --filter=money      # what the environment offers, and where templates load from
<script> debug:jinja @blog/post.html.j2  # which copy wins
<script> cache:warmup                    # compile every template ahead of the first request
```

- `lint:jinja` compiles, it does not render. Exit code 1 when any template has an error.
- A `--format` that is not one of the listed is refused by the console with exit code 2.
- `cache:clear` empties `kernel.cache_dir`. Changing only the body of a synchronous filter
  called with constants needs it, because the compiler folds such calls into the compiled
  template. So does changing what an `autoescape_service` answers for a name.

## Read the profiler panel

With xtr-http-kernel's profiler on (the web profiler turns it on in development), the `jinja`
panel lists every template the request rendered with a count, and a call graph of templates,
blocks and macros with inclusive and own time. It costs nothing with the profiler off. Details and
caveats: [cache and profiler](references/cache-and-profiler.md).

## Testing

Build the environment by hand from the parts, no container needed. Put the template or the
extension under test in a temporary directory or a string:

```python
# tests/test_pricing_templates.py
from pathlib import Path

import jinja2
import pytest
from xtr_jinja import (
    AttributeExtension,
    EnvironmentOptions,
    FilesystemLoader,
    TemplateRenderer,
    as_jinja_filter,
    create_environment,
)

pytestmark = pytest.mark.anyio


class Pricing:
    @as_jinja_filter
    def money(self, value: float) -> str:
        return f"{value:.2f} EUR"


def make_renderer(templates: Path) -> TemplateRenderer:
    environment = create_environment(
        EnvironmentOptions(strict_variables=True),
        FilesystemLoader([str(templates)]),
        extensions=[AttributeExtension(Pricing())],
        globals_={},
    )
    return TemplateRenderer(environment)


async def test_a_price_is_written_with_its_currency(tmp_path: Path) -> None:
    (tmp_path / "price.txt.j2").write_text("{{ amount|money }}")

    rendered = await make_renderer(tmp_path).render("price.txt.j2", {"amount": 4})

    assert rendered == "4.00 EUR"


async def test_an_undefined_variable_is_refused_when_strict(tmp_path: Path) -> None:
    (tmp_path / "price.txt.j2").write_text("{{ amount }}")

    with pytest.raises(jinja2.UndefinedError):
        _ = await make_renderer(tmp_path).render("price.txt.j2")
```

To test through the real wiring (the namespaces, the overrides, the bridges), boot the
application's kernel in the `test` environment and ask it for the renderer, or run a command with
`xtr_console.CommandTester`:

```python
# tests/test_blog_templates.py
import pytest
from xtr_console import Application, CommandTester
from xtr_dependency_injection import Kernel
from xtr_jinja import TemplateRendererInterface

pytestmark = pytest.mark.anyio


async def test_the_application_copy_of_a_bundle_template_wins() -> None:
    async with await Kernel("app", env="test").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)

        rendered = await renderer.render("@blog/post.html.j2", {"title": "News"})

    assert rendered.startswith("<h1>News</h1> from the application")


async def test_every_template_of_a_namespace_compiles() -> None:
    async with await Kernel("app", env="test").boot() as booted:
        tester = CommandTester(await booted.container.get(Application), "lint:jinja")

        assert await tester.execute(["@blog"]) == 0
```

- A bundle's own test suite runs `assert_zero_config(JinjaBundle)` from
  `xtr_dependency_injection.testing`; an application needs no such test.
- Set `cache=False` in a test application's configuration so nothing is written beside the code.
- Never assert the text of a message the linter or the profiler wrote; assert the exit code and the
  structured `--format=json` output.

## Use in an application

1. `uv add xtr-jinja`. Add [xtr-console](https://github.com/xterr/python-xtr/tree/main/packages/xtr-console)
   for the commands, and the packages of the bridges you want.
2. `uv run xtr-recipes recipes:sync` lists `JinjaBundle` in `<app>/config/bundles.py` and writes
   `<app>/config/packages/jinja.py` with the bundle's defaults. It prints what it cannot do.
   Without the recipe, add `JinjaBundle: {"all": True}` to `BUNDLES`, imported from
   `xtr_jinja.bundle`.
3. Create `<project>/templates/` and put the application's templates in it. A copy in
   `<project>/templates/bundles/<bundle name>/` overrides that bundle's template.
4. There is no environment variable, and nothing to ignore: compiled templates go under
   `kernel.cache_dir`.
5. Check with `debug:bundles` that `jinja` is `active`, then `lint:jinja` and `debug:jinja`.

Removing it is the same read backwards: `uv run xtr-recipes recipes:remove xtr-jinja`, drop the
`BUNDLES` entry and the code that renders templates, then `uv remove xtr-jinja`.

## Errors

| Error | When |
|---|---|
| `JinjaError` | the root of what this package raises |
| `LogicError` | a configuration or declaration that cannot work, found while building: an invalid `cache`, a name declared twice, a decorator on a plain function or asking for both context and environment, no loader, a renderer given a sync environment; also `csp_nonce()` asked for anything but `"script"` or `"style"` |
| `JinjaRuntimeError` | a template needs the current unit of work and none is open (`app.user`, `app.token`, `is_granted()`, `csrf_token()`, the entry tags, `csp_nonce()`, the csp tags), or asks for `app.user` without the security bundle. Also a `RuntimeError` |

The engine's own errors pass through unchanged: `jinja2.TemplateNotFound`,
`jinja2.TemplateSyntaxError`, `jinja2.TemplateAssertionError` (an unknown filter or tag) and
`jinja2.UndefinedError` (strict variables).

## Do not

- Do not build a `jinja2.Environment` for the application, and never render with `Template.render()`
  on the shared one; ask for `TemplateRendererInterface`.
- Do not name a bundle's template without its namespace, and never reach into another package's
  `templates/` directory by path; use `@<bundle name>/...` and override it from
  `templates/bundles/<bundle name>/`.
- Do not copy a whole bundle template to change a line; override it and `{% include "@!..." %}` the
  original when you only wrap it.
- Do not put a service in a global. A global is a plain value; a service goes in an extension.
- Do not build a service that belongs to one request, such as the user, into an extension at
  construction; read it from the unit of work at call time, as `is_granted()` does.
- Do not rely on HTML escaping in a stylesheet, a script or a JSON template. It does not apply, and
  they render unescaped.
- Do not edit a template's compiled output or the cache directory by hand; `cache:clear`.
- Do not point `cache` at a directory anyone but the application can write: compiled templates
  are bytecode, loaded and run as code.
- Do not import xtr-http-kernel or another bridged package from code that must work without it;
  only the bundle's own wiring does.
