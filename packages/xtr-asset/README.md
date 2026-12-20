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

This package reads that manifest and nothing else. It never builds, hashes, rewrites or minifies a
file, and never runs the build tool: Vite, or any tool writing a manifest of the same shape, stays
yours. What it adds is everything between the manifest and the browser:

- the URL of any built file, versioned and placed under the path, host or storage the file is
  kept at;
- the tags a page needs to load a Vite entry point — its stylesheets, its module script and a
  preload for each chunk it imports — carrying the integrity hash the build wrote and the
  request's nonce;
- the entry points served from the Vite dev server while developing;
- the built files themselves, handed out by the application with the cache rules each group of
  files needs, where no web server or CDN sits in front;
- two console commands that tell a missing build from a working one before a page does.

A name the manifest does not know is an error, with the names that come closest, never a URL to a
file that is not there.

## Install

```sh
uv add xtr-asset
```

## Quick start

Tell the build to write a manifest, and to put its files where the application will serve them.
`base` is the `url_prefix` below, and `assetsInlineLimit: 0` keeps the files a stylesheet or a
module refers to as files, so each one is in the manifest:

```js
// frontend/vite.config.mjs
import { defineConfig } from "vite";

export default defineConfig({
  base: "/build/",
  build: {
    manifest: true,
    assetsInlineLimit: 0,
    rollupOptions: { input: "src/main.ts" },
  },
});
```

`vite build` writes `frontend/dist/.vite/manifest.json` and the hashed files beside it. List the
bundles, and name the package reading that build:

```python
# shop/config/bundles.py
from xtr_asset.bundle import AssetBundle
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_jinja.bundle import JinjaBundle

BUNDLES = {
    HttpKernelBundle: {"all": True},
    JinjaBundle: {"all": True},
    AssetBundle: {"all": True},
}
```

```python
# shop/config/packages/asset.py
from xtr_asset.bundle import AssetConfig, PackageConfig
from xtr_dependency_injection import configure


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
                root="%kernel.project_dir%/frontend/dist",
                url_prefix="/build",
                cache="immutable",
                dev_server="http://localhost:5173",
            ),
        },
    )
```

A template asks for an entry point by the name the manifest knows it by, and for any other built
file the same way. The functions come from the [xtr-jinja](../xtr-jinja) bridge, which is there
once the asset bundle is active:

```jinja
{# templates/page.html.j2 #}
<!doctype html>
<html lang="en">
<head>
  {{ entry_link_tags("src/main.ts") }}
</head>
<body>
  <img src="{{ asset("src/logo.svg") }}" alt="Bookshop">
  {{ entry_script_tags("src/main.ts") }}
</body>
</html>
```

```python
# shop/web.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_jinja import TemplateRendererInterface

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
async def home(renderer: Injected[TemplateRendererInterface]) -> str:
    return await renderer.render("page.html.j2")


kernel = Kernel("shop")
setup(app, kernel)
```

With the build in place, `GET /` answers the page below; `GET /build/assets/main-A1.js` answers the
file, and `GET /build/src/main.ts` — a name no build wrote — answers `404`:

```html
<link rel="stylesheet" href="/build/assets/main-A1.css">
<link rel="stylesheet" href="/build/assets/shared-B2.css">
<img src="/build/assets/logo-E5.svg" alt="Bookshop">
<script type="module" src="/build/assets/main-A1.js" integrity="sha384-…" crossorigin="anonymous"></script>
<link rel="modulepreload" href="/build/assets/vendor-C3.js">
<link rel="modulepreload" href="/build/assets/shared-B2.js">
```

The page is written when it is asked for, so nothing is checked when the application starts: a
build that is missing fails the page that asks for it. See the
[production checklist](#production-checklist).

Nothing above needs the container but the bundle. By hand, a package is built from a version
strategy and a context, and asked inside a coroutine:

```python
from pathlib import Path

from xtr_asset import ManifestVersionStrategy, NullContext, PathPackage, ViteManifest

manifest = ViteManifest(Path("frontend/dist/.vite/manifest.json"), reload=False)
package = PathPackage("/build", ManifestVersionStrategy(manifest), NullContext("", secure=True))

print(await package.url("src/main.ts"))  # /build/assets/main-A1.js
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

`AssetConfig`:

| Field | Default | What it sets |
|---|---|---|
| `packages` | `{}` | every package, by the name a template asks for it with |
| `default_package` | `None` | the package a path naming none belongs to; it must be one of `packages` |
| `cli_base_path` | `""` | the path the application is served under, for URLs built with no request: a command, a worker, a mail |
| `cli_secure` | `False` | whether the application is served over HTTPS, for those same URLs |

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

### Production checklist

1. **Ship the hashed files and the manifest together.** A page names the files the manifest
   names, so the release carries both, written under a fixed path, never one of them from an older
   build. A manifest read while a build is still writing it fails the lookup; build into a fresh
   directory and move it into place in one step.
2. **Run `assets:check` in CI and in the release step.** It is the only thing that reads the build
   before a page does: a missing manifest or file never stops the application from starting, so
   without it the first visitor finds out.
3. **Keep the previous builds until the switch is done.** A page rendered by the old release, or
   kept by a browser or a proxy, asks for the old file names. A package handing out its files
   itself hands out only what its current manifest names, so old names answer `404` the moment the
   new manifest is in place. Put the files on a CDN or a web server first, and keep the last few
   builds there, or keep the old release serving until its pages are gone.
4. **Serve the pages `no-cache`.** Only files named after their content may be kept for a year; the
   page naming them must be asked for again. A page carrying a nonce is made `private` by
   [xtr-csp](../xtr-csp) as it is.
5. **Behind a proxy that ends TLS, tell the server.** URLs are built from the scheme and root path
   the server was told of: start it with `--proxy-headers` and, where the application is mounted
   under a path, `--root-path`. `uvicorn` trusts `--proxy-headers` from `127.0.0.1` only, unless
   `--forwarded-allow-ips` names the proxy.
6. **Use the dev server in debug mode only.** A package with a `dev_server` loads its entries from
   it only while `kernel.debug` is on, and only once it answers; production never does, and no
   file left behind can turn it on. In development, the content security policy must let the page
   load from its origin: see [Entry tags and the dev server](#entry-tags-and-the-dev-server).
7. **Never give `asset()` a name a visitor wrote.** A path that is an absolute URL is handed back
   as it is, so one from outside would become a link of your page.

## Errors

Everything this library raises derives from `AssetError`, and carries what went wrong as typed
attributes rather than only a message.

| Error | Raised when |
|---|---|
| `AssetNotFoundError` | a path is asked for that the manifest does not name; `name`, `source` and `alternatives` say which, and what comes close |
| `EntryNotFoundError` | tags are asked for a name that is no entry point of the manifest; an `AssetNotFoundError` offering the entry points |
| `ManifestError` | a manifest is missing, unreadable or of the wrong shape, or what is asked needs a manifest the package reads none of; `path` is `None` in that last case |
| `PackageNotFoundError` | a package is asked for by a name nothing is registered under; `known_names` lists those that are |
| `InvalidArgumentError` | a package is given an argument it cannot use, such as a base URL naming no host, or an attribute name that is not one — also a `ValueError` |
| `InvalidConfigurationError` | a setting contradicts another, or the storage bundle a package needs is not active; `setting` names it — also a `ValueError` |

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
