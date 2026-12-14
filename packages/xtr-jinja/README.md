<div align="center">

# xtr-jinja

**Templates rendered through one shared async Jinja environment — a template folder per bundle the application can override, extensions, lint and debug commands, a compiled template cache and a profiler panel.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what removing
it undoes.

- **Install** — `uv add xtr-jinja`; the container it plugs into, xtr-dependency-injection, comes
  with it.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `JinjaBundle` and writes `<app>/config/packages/jinja.py` holding the bundle's own
  defaults. There is no environment variable and no ignore line to write; it prints the step it
  cannot make, which is creating the templates directory (see [xtr-recipes](../xtr-recipes)).
- **Activate** — `JinjaBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`, imported
  from `xtr_jinja.bundle`.
- **Brings along** — nothing: the bundle requires no other.
- **Configure** — `<app>/config/packages/jinja.py`, where the settings are a `JinjaConfig`. The
  application's templates go in `<project>/templates`; a copy in
  `<project>/templates/bundles/<bundle name>/` overrides the template of that name the bundle
  ships.
- **Environment** — nothing.
- **Ignore** — nothing: compiled templates are cached under `kernel.cache_dir`.
- **Remove** — drop the `BUNDLES` entry and every call rendering a template;
  `uv run xtr-recipes recipes:remove xtr-jinja` deletes `<app>/config/packages/jinja.py`, unless
  you edited it, in which case it is moved aside to `jinja.py.removed`. Then `uv remove xtr-jinja`.
- **Check** — `debug:bundles` lists `jinja` as active.

## License

MIT — see [LICENSE](LICENSE).
