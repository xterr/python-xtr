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

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what
removing it undoes.

- **Install** — `uv add xtr-asset`. Add the `storage` extra (`uv add 'xtr-asset[storage]'`) for
  a package kept in a storage.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Configure* steps below:
  it lists `AssetBundle` and writes `<app>/config/packages/asset.py`, which names no package yet
  and holds a Vite build commented out. There is no environment or ignore line to write; it
  prints the step to name your packages in that file, which a recipe cannot make for you.
- **Activate** — `AssetBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`, imported
  from `xtr_asset.bundle`.
- **Brings along** — the console bundle when xtr-console is installed.
- **Configure** — with no configuration every path is left unversioned at the application's root.
  The recipe writes `<app>/config/packages/asset.py`, a `@configure` function returning
  `AssetConfig()` with a Vite package commented out — its manifest
  `%kernel.project_dir%/frontend/dist/.vite/manifest.json`, its files in
  `%kernel.project_dir%/frontend/dist` served under `/build`, `cache="immutable"` and the dev
  server `http://localhost:5173`. With the HTTP kernel's bundle active, a package with a `root`
  is handed out by the application itself; leave `root` unset where a web server or a CDN serves
  the files instead. See [Kernel / bundle](#kernel--bundle) and
  [Handing out the built files](#handing-out-the-built-files).
- **Environment** — nothing.
- **Ignore** — nothing: the bundle writes no file, and the build's output is the frontend's to
  ignore.
- **Remove** — drop the `BUNDLES` entry; `uv run xtr-recipes recipes:remove xtr-asset` deletes
  `<app>/config/packages/asset.py`, unless you edited it, in which case it is moved aside to
  `asset.py.removed`. Then `uv remove xtr-asset`.
- **Check** — `debug:bundles` shows `asset` as `listed` and `active`. With a package handing
  out its files, `curl -sI http://127.0.0.1:8000/build/<a built file>` answers `200` with the
  package's `cache-control` and `x-content-type-options: nosniff`. Once the assets are built — in
  CI and as a release step — `assets:check` exits `0`; `debug:assets` lists every package. See
  [Console commands](#console-commands).

## Kernel / bundle

List the bundle and name the packages:

```python
# app/config/bundles.py
from xtr_asset.bundle import AssetBundle

BUNDLES = {AssetBundle: {"all": True}}
```

```python
# app/config/packages/asset.py
from xtr_dependency_injection import configure

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
                url_prefix="/build",
            ),
            "cdn": PackageConfig(version="v42", base_urls=("https://cdn.example.com",)),
        },
        default_package="app",
    )
```

Code asks the `Packages` registry for a URL: `await packages.url("src/main.ts")` is
`/build/assets/main-A1.js` in the default package, `await packages.url("logo.png", "cdn")` is
`https://cdn.example.com/logo.png?v42`. The default package is the one `default_package` names,
else the only package configured, else one leaving every path unversioned at the root.

Each package is registered under its name — a `PackageInterface`, its
`VersionStrategyInterface` and, when it reads one, its `ManifestInterface`; the manifests are
reachable by package name through a `ServiceLocator[ManifestInterface]` too. A relative
`manifest` or `root` is read from the project directory. A manifest is read at its first lookup,
never at build or boot, and read again once a build rewrote it when the kernel runs in debug
mode.

URLs are placed where the request being served was sent — behind the path the application is
mounted at — once the HTTP kernel's bundle is active. Outside a request, and without that
bundle, they are placed where `cli_base_path` and `cli_secure` say.

`PackageConfig`:

| Field | Default | What it sets |
|---|---|---|
| `manifest` | `None` | the manifest the build wrote; its files are the versioned paths |
| `manifest_format` | `"vite"` | `"vite"` for a Vite manifest, `"flat"` for a plain map of path to file |
| `version` | `None` | one version every path gets, instead of a manifest |
| `version_format` | `None` | how `version` is added, a `str.format` template of `path` and `version`; `None` adds a query |
| `url_prefix` | `""` | the path the application serves the package under |
| `base_urls` | `()` | the hosts serving the package instead, one picked per path |
| `storage` | `None` | the storage whose public URLs are used instead; needs the storage bundle |
| `root` | `None` | the directory the application hands the files out of, under `url_prefix`; see [Handing out the built files](#handing-out-the-built-files) |
| `cache` | `"validators"` | how long a browser keeps a handed-out file: `immutable`, `validators`, `no_cache`, `no_store` |
| `allow` | `()` | patterns of the files under `root` a package without a manifest hands out |
| `dev_server` | `None` | the origin of the Vite dev server, such as `http://localhost:5173` |
| `dev_server_probe_enabled` | `True` | whether the dev server is used only once it answers |

The files of a Vite build's `public/` directory keep their names, so no manifest names them:
serve them through a second package with the same `root`, another `url_prefix`, and an `allow`
list.

Settings that contradict each other raise `InvalidConfigurationError`, naming the setting, when
the configuration is built — a `manifest` beside a `version`, more than one of `url_prefix`,
`base_urls` and `storage`, `cache="immutable"` without a manifest, a `root` without a
`url_prefix`, an `allow` list beside a manifest or without a `root`, a `dev_server` without a
Vite manifest or that is not an origin, a base URL naming no host, a `default_package` that is
not configured. A package kept in a storage while the storage bundle is not active fails the
container build, naming the package.

### Entry tags and the dev server

A page loads a Vite build through its entry points. `EntryTagRenderer` renders the tags of one,
read off the package's manifest; a `RenderedTags` holds the URLs the response already has a tag
for, so two entries sharing a chunk load it once. The container builds one per unit of work —
`await unit.get(RenderedTags)` in a request.

```python
renderer = await container.get(EntryTagRenderer)
rendered = await unit.get(RenderedTags)

links = await renderer.link_tags("src/main.ts", rendered, None, {})
scripts = await renderer.script_tags("src/main.ts", rendered, None, {"nonce": nonce})
```

```html
<link rel="stylesheet" href="/build/assets/main-A1.css">
<link rel="stylesheet" href="/build/assets/shared-B2.css">
<script type="module" src="/build/assets/main-A1.js" integrity="sha384-…" crossorigin="anonymous" nonce="…"></script>
<link rel="modulepreload" href="/build/assets/vendor-C3.js" nonce="…">
<link rel="modulepreload" href="/build/assets/shared-B2.js" nonce="…">
```

The links are the entry's stylesheets, then those of every chunk it imports. The scripts are the
entry, run as a module, then a preload of every chunk it imports statically, a chunk before the
chunks importing it; a chunk it imports lazily is left to load when the import runs. URLs are
placed by the package, never versioned: the build already named each file after its content. A
file the manifest writes an `integrity` for carries it, with `crossorigin="anonymous"`. The
attributes given go on every tag and win over those two; values are escaped, `True` writes the
name alone, and `False` or `None` leaves the attribute out. An entry that is a stylesheet is
linked by both calls, once. The package `None` is the default one.

A name that is no entry point of the manifest raises `EntryNotFoundError`, an
`AssetNotFoundError` offering the entry points, closest first. A package reading no manifest — or
a default package registered under no name — raises `ManifestError`, as a manifest not built yet
does.

While the kernel runs in debug mode, a package with a `dev_server` loads its entries from it, once
it accepts a connection within 0.2 seconds; the answer is kept for 2 seconds, and
`dev_server_probe_enabled=False` takes the server as running without asking. The scripts are then
the dev server's client, once per response, and the entry, both under the package's `url_prefix`
at the dev server's origin — Vite's `base` must be that same prefix:

```html
<script type="module" src="http://localhost:5173/build/@vite/client"></script>
<script type="module" src="http://localhost:5173/build/src/main.ts"></script>
```

The dev server injects a script entry's stylesheets itself, so its links are empty; a stylesheet
entry is linked from the dev server. No build is needed while the dev server runs. Only the entry
tags move to it: `url()` still reads the manifest, so an asset that is no entry still needs a
build. A content security policy must let scripts load from the dev server's origin and the page
connect to it, its websocket included — `script-src 'self' http://localhost:5173` and
`connect-src 'self' http://localhost:5173 ws://localhost:5173`.

### Handing out the built files

Where no web server or CDN sits in front, the application hands out the files a build wrote
itself. With the HTTP kernel's bundle active, a package with a `root` needs no route and no
mount: a `GET` or `HEAD` under its `url_prefix` is answered from `root`, before routing.

```python
AssetConfig(
    packages={
        "app": PackageConfig(
            manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
            root="%kernel.project_dir%/frontend/dist",
            url_prefix="/build",
            cache="immutable",
        ),
        "public": PackageConfig(
            root="%kernel.project_dir%/frontend/dist",
            url_prefix="/public",
            allow=("favicon.ico", "robots.txt", "icons/*.svg"),
        ),
    },
    default_package="app",
)
```

`GET /build/assets/main-A1.js` is `frontend/dist/assets/main-A1.js`. Only some files are handed
out, and which is decided before anything on disk is looked at:

- a package with a manifest hands out the files it names — the built files, their stylesheets
  and their assets — and nothing else: not the sources, not the manifest;
- a package without one hands out the files its `allow` patterns match — `fnmatch` patterns
  matched with their case against the whole path, `*` crossing directories — and nothing else;
- a path going up out of `root`, an absolute one, or one with a backslash, a NUL or a drive
  letter is refused, and a link leading out of `root` is not followed.

Anything else is `404 Not Found`; no directory is listed, and no file is changed on its way out.
Each file carries the `Cache-Control` of the package's `cache`:

| `cache` | `Cache-Control` | `ETag`, `Last-Modified`, `304` |
|---|---|---|
| `"immutable"` | `public, max-age=31536000, immutable` | yes |
| `"validators"` | `no-cache` | yes |
| `"no_cache"` | `no-cache` | no: the whole file every time |
| `"no_store"` | `no-store` | no |

Only a package with a manifest may be `"immutable"`: its files are named after their content, so
a new build writes new names. A range is answered `206 Partial Content`. Every answer — a file, a
`304`, a refusal — carries `X-Content-Type-Options: nosniff`.

The request is answered on the kernel's request event, at priority `4097`
(`xtr_asset.event_listener.PRIORITY`), so the request listeners after it do not run for a file:
no session is opened, no firewall asked, no request id settled. Only the profiler's request half
runs first, so a file is profiled like any request. The response listeners all run: a content
security policy, `nosniff` or any header they add to every response goes on the file too. The
listener is registered only while some package has a `root`.

A manifest not built yet fails the request for one of its files with `ManifestError`, and a
`root` that does not exist fails it too: build the assets first. `AssetResponder` is the ASGI
application answering for one package, built from a directory, a gate — the package's
`ManifestInterface` or an `AllowList` — and a `CachePolicy`; it can be mounted by hand where the
kernel does not serve.

### Console commands

With the console bundle active — it comes along when xtr-console is installed — the bundle adds
two commands:

| Command | What it does |
|---|---|
| `assets:check [--package NAME]` | Reads every package's manifest and, for a package with a `root`, looks for every file the manifest names under it; prints how many manifests it read and files it found |
| `debug:assets [PATH]` | Lists every package — its kind (`path`, `url` or `storage`), its prefix or base URLs, its manifest, its `cache` when it hands out files, and its dev server; with a `PATH`, the URL it resolves to in each package instead |

`assets:check` exits `1` when a manifest is missing or unreadable — each named with its package —
or when a file a manifest names is missing from the package's `root`, naming the package and the
file; `--package` checks one package, and an unknown name fails, listing the known ones. Run it in
CI and as a release step, once the assets are built: nothing checks the build at boot, so a
missing build never stops the application, or the console, from starting.

```text
$ python -m app assets:check
1 manifest read, 7 built files found.

  [ERROR] The "app" asset package names "assets/vendor-C3.js", missing from
  "/srv/app/frontend/dist": build the assets again.
```

`debug:assets PATH` prints the error of a package that cannot resolve the path, with the names
that come closest — `debug:assets src/mian.ts` offers `src/main.ts` — and exits `1` when no
package resolves it.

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
