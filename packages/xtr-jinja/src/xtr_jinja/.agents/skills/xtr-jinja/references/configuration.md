# Configuration and the parts under it

## `JinjaConfig`

Returned from a `@configure` function in `<app>/config/packages/`. Frozen, built with no
arguments, validated when built. A kernel parameter such as `%kernel.project_dir%` works in the
paths and the cache directory.

| Field | Default | Meaning |
|---|---|---|
| `default_path` | `"%kernel.project_dir%/templates"` | the application's templates; parent of `bundles/<bundle name>/`. Published as the parameter `jinja.default_path` |
| `paths` | `{}` | `{directory: namespace}`; `None` as the namespace means names without one. A relative directory is the project's. Searched before `default_path` and before a bundle's directories |
| `globals` | `{}` | plain values every template sees; one named `app` replaces the application variable |
| `autoescape_service` | `None` | a service class whose method decides escaping from the template's name |
| `autoescape_service_method` | `"__call__"` | that method; it takes `str \| None` and returns `bool` |
| `cache` | `True` | `True`: `<kernel.cache_dir>/jinja`. A string: that directory. `False`: no cache and no warmer |
| `debug` | `None` | adds the `{% debug %}` tag; `kernel.debug` when `None` |
| `strict_variables` | `None` | an undefined variable raises `UndefinedError`; follows `debug` |
| `auto_reload` | `None` | recompile a template when its file changes; follows `debug` |
| `optimized` | `True` | let the compiler fold what it can work out ahead of rendering |
| `file_name_pattern` | `("*.j2", "*.jinja")` | what `lint:jinja`, the warmer and the message extractor take for a template |
| `trim_blocks` | `True` | drop the first newline after a block tag |
| `lstrip_blocks` | `True` | drop the spaces and tabs before a block tag on its line |
| `keep_trailing_newline` | `False` | keep the final newline of a template |
| `cache_size` | `400` | compiled templates held in memory; `0` none, negative all |
| `extensions` | `()` | dotted names of engine extensions, such as `"jinja2.ext.do"` |

Refused with a `LogicError` as the configuration is built: a `cache` that is not a bool or a
non-empty string, an empty `default_path`, an `autoescape_service` without the method named.

Every field set:

```python
# app/config/packages/jinja.py
from xtr_dependency_injection import configure
from xtr_jinja.bundle import JinjaConfig


class Escaping:
    def decide(self, name: str | None) -> bool:
        return name is None or not name.endswith((".txt", ".txt.j2"))


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/templates",
        paths={"%kernel.project_dir%/emails": "emails", "%kernel.project_dir%/shared": None},
        globals={"site_name": "Bookshop", "launch_year": 2026},
        autoescape_service=Escaping,
        autoescape_service_method="decide",
        cache="%kernel.project_dir%/var/templates",
        debug=False,
        strict_variables=True,
        auto_reload=False,
        optimized=False,
        file_name_pattern=("*.j2", "*.jinja", "*.html"),
        trim_blocks=False,
        lstrip_blocks=False,
        keep_trailing_newline=True,
        cache_size=100,
        extensions=("jinja2.ext.do", "jinja2.ext.loopcontrols"),
    )
```

## What the bundle works out

- The loader's directories, first searched first: configured `paths` of a namespace, then
  `<default_path>/bundles/<bundle name>/`, then `<bundle path>/templates` for `@<bundle name>`;
  `<bundle path>/templates` alone for `@!<bundle name>`; the un-namespaced `paths`, then
  `default_path`, for a plain name. Every active bundle gets both namespaces, template directory or
  not. The paths come from the kernel parameter `kernel.bundles_metadata`.
- `debug`, `strict_variables` and `auto_reload` left `None` follow `kernel.debug`. An undefined
  variable is `ChainableUndefined` (renders empty, attributes of it too) unless strict.
- The `app` variable gets `environment`, `debug`, and, when the `security` bundle is active, the
  token storage of the current unit of work behind `user` and `token`.
- The environment is built the first time something asks for it, from the extensions in
  priority order and the one loader (or a `ChoiceLoader` over several).

## By hand: `create_environment` and `EnvironmentOptions`

```python
from xtr_jinja import EnvironmentOptions, FilesystemLoader, TemplateRenderer, create_environment

environment = create_environment(
    EnvironmentOptions(strict_variables=True, trim_blocks=True),
    FilesystemLoader(["templates"]),
    extensions=[],
    globals_={"site_name": "Bookshop"},
)
renderer = TemplateRenderer(environment)
```

`EnvironmentOptions` is keyword-only and frozen. Its defaults are the engine's own, except that
templates compile to coroutines:

| Field | Default |
|---|---|
| `debug` | `False` |
| `strict_variables` | `False` |
| `auto_reload` | `True` |
| `autoescape` | `FileExtensionEscapingStrategy.guess` (a bool, or a function of the name) |
| `cache_dir` | `None` (no compiled cache) |
| `optimized` | `True` |
| `trim_blocks`, `lstrip_blocks`, `keep_trailing_newline` | `False` |
| `cache_size` | `400` |
| `extensions` | `()` |
| `enable_async` | `True`; a renderer refuses an environment where it is `False`. A synchronous one is for code that renders with `Template.render()` itself |
| `profiling` | `False`; read by whoever picks the template and code generator classes |

`create_environment(options, loader, extensions, globals_, *, environment_class=..., code_generator_class=None,
template_class=None)` reads every extension once. Two declaring one name raise a `LogicError`.
The classes given apply to that environment only.

## The loader

`FilesystemLoader(paths=(), root_path=None, encoding="utf-8")` is a `jinja2.BaseLoader` with
namespaces. `paths` are the main namespace's; a relative directory is resolved against `root_path`,
the working directory without one.

| Method | Does |
|---|---|
| `get_paths(namespace=MAIN_NAMESPACE)` | the directories, in search order |
| `get_namespaces()` | every namespace, in the order registered |
| `set_paths(paths, namespace)` | replace the directories of a namespace |
| `add_path(path, namespace)` | search `path` last |
| `prepend_path(path, namespace)` | search `path` first, so it overrides |
| `exists(name)` | whether a name resolves to a file |
| `find_template(name)` | the file a name resolves to, or `None`, without reading it |
| `find_all_templates(name)` | every file the name could resolve to, the first being the one loaded |
| `list_templates()` | every template name, sorted: `@<namespace>/<path>` or a plain path |

Registering a directory reads nothing; a missing one is skipped when a name is looked up.

```python
from xtr_jinja import FilesystemLoader

loader = FilesystemLoader(["templates"])
loader.add_path("acme_blog/templates", "blog")
loader.prepend_path("templates/bundles/blog", "blog")

print(loader.get_namespaces())
# ['__main__', 'blog']
print(loader.find_all_templates("@blog/post.html.j2"))
# ['templates/bundles/blog/post.html.j2', 'acme_blog/templates/post.html.j2']
print(loader.exists("@blog/../hello.html.j2"))
# False
```
