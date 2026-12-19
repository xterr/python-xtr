---
name: xtr-asset
description: How to turn a frontend build's manifest into asset URLs, Vite entry tags and served files with xtr-asset. Use when a template or code needs the URL of a built or versioned file, when a page must load a Vite entry point with its stylesheets, preloads, integrity hashes and nonce, when the application should hand out the built files with cache rules or use the Vite dev server, when assets:check or debug:assets is needed, or when adding AssetBundle to an application on xtr-dependency-injection.
---

# xtr-asset

The frontend build writes hashed files and a manifest; this package only reads that manifest. It
never builds, hashes, rewrites or minifies anything, and never runs Vite. A name the manifest does
not know is an error with the closest names, never a guessed URL.

## Quick reference

- Vite: `base` equal to the package's `url_prefix`, `build.manifest: true`,
  `build.assetsInlineLimit: 0` so referenced assets stay files. The manifest is
  `<outDir>/.vite/manifest.json`.
- Templates (the xtr-jinja bridge, async functions): `entry_link_tags("src/main.ts")` in the head,
  `entry_script_tags("src/main.ts")` before the end of the body, `asset("src/logo.svg")` for any
  other built file. All three take `package=None` for the default package.
- Code: `Packages` — `await packages.url(path, package=None)`, `version(...)`, `base_url(...)`.
- Entry tags: `EntryTagRenderer.link_tags(entry, rendered, package, attributes)` and
  `script_tags(...)`, with a `RenderedTags` from the unit of work.
- The application hands out a package's files when `PackageConfig.root` is set and the HTTP kernel
  bundle is active: no route, no mount.
- Commands: `assets:check [--package NAME]` and `debug:assets [PATH]`.
- Settings that contradict each other raise `InvalidConfigurationError` when the configuration is
  built, naming the setting.

## Name the packages

```python
# <app>/config/packages/asset.py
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
            "cdn": PackageConfig(version="v42", base_urls=("https://cdn.example.com",)),
        },
        default_package="app",
    )
```

A package gets its URLs from one source: `url_prefix` (a path), `base_urls` (hosts, one picked per
path), or `storage` (the public URLs of an `xtr-storage` storage; install `xtr-asset[storage]`). It
versions paths by `manifest` (the file the build wrote, `manifest_format="vite"` or `"flat"`) or by
one `version`, added as a query or through `version_format`. With no package every path stays as it
is, at the root. The default package is `default_package`, else the only one.

## Ask for URLs

```python
from xtr_asset import Packages


async def logo_url(packages: Packages) -> str:
    return await packages.url("src/logo.svg")  # /build/assets/logo-E5.svg


# Another package, by name:
#   await packages.url("logo.png", "cdn")      # https://cdn.example.com/logo.png?v42
```

`url()` versions and places a path; `version()` is the version alone, for a manifest the built
file; `base_url()` places a path without versioning it. Never give `url()` a path a visitor wrote:
an absolute URL is handed back as it is. Without the container, build a `PathPackage(base_path,
ManifestVersionStrategy(ViteManifest(path, reload=False)), NullContext("", secure=True))`; only
`xtr_asset.bundle` needs it.

## Load an entry point

```jinja
{{ entry_link_tags("src/main.ts") }}
{{ entry_script_tags("src/main.ts", attributes={"data-app": "shop"}) }}
```

The links are the entry's stylesheets, then those of its chunks. The scripts are the entry as a
module, then a `modulepreload` for each chunk it imports statically, dependencies first. A file the
manifest writes an `integrity` for carries it with `crossorigin="anonymous"`. A tag already written
in the response is skipped. With the csp bundle active every tag carries the request's nonce.

A name that is no entry point raises `EntryNotFoundError`, offering the entry points. While
`kernel.debug` is on, a package with a `dev_server` loads entries from it once it accepts a
connection (`dev_server_probe_enabled=False` skips the check); the content security policy must
allow its origin and websocket.

## Hand out the built files

With `root` and `url_prefix` set, `GET` and `HEAD` under the prefix are answered from `root` on the
kernel's request event, before routing. Which files is decided before the disk is read: those the
manifest names, or, for a package with no manifest, those its `allow` patterns match. Nothing else
is served, no directory is listed, and a path leaving `root` is refused.

| `cache` | `Cache-Control` | validators |
|---|---|---|
| `"immutable"` (manifest only) | `public, max-age=31536000, immutable` | yes |
| `"validators"` (default) | `no-cache` | yes |
| `"no_cache"` | `no-cache` | no |
| `"no_store"` | `no-store` | no |

Every answer carries `X-Content-Type-Options: nosniff`. Files from a build's `public/` directory
have no manifest entry: serve them from a second package with the same `root`, another
`url_prefix` and an `allow` list. To serve by hand, mount `AssetResponder(directory, gate,
cache_policy)`, its gate a `ManifestInterface` or an `AllowList`.

## Check the build

`assets:check` exits `1` when a manifest is missing or unreadable, or a file it names is missing
from `root`; run it in CI and in the release step once the assets are built. Nothing checks the
build at boot. `debug:assets src/main.ts` prints the URL in each package, or the closest names.

## Testing

Check in a small fixture build, a manifest and its files, and read it through the real classes:

```python
from pathlib import Path

from xtr_asset import ManifestVersionStrategy, NullContext, PathPackage, ViteManifest
from xtr_asset.bundle import AssetBundle
from xtr_dependency_injection.testing import assert_zero_config

FIXTURE = Path(__file__).parent / "fixtures" / "vite.json"


async def test_entry_url() -> None:
    manifest = ViteManifest(FIXTURE, reload=False)
    package = PathPackage("/build", ManifestVersionStrategy(manifest), NullContext("", secure=True))

    assert await package.url("src/main.ts") == "/build/assets/main-A1.js"


async def test_zero_config() -> None:
    await assert_zero_config(AssetBundle)
```

- In an application test, point a package's `manifest` and `root` at the fixture and serve through
  `setup(app, kernel)`; the files, `ETag` and `304` are real.
- `StaticVersionStrategy("v1")` and `EmptyVersionStrategy()` need no manifest.
- Set `reload=True`, or run the kernel in debug mode, to see a rewritten manifest at the next lookup.

## Use in an application

`uv run xtr-recipes recipes:sync` applies the recipe shipped with this package: it lists
`AssetBundle` and writes `<app>/config/packages/asset.py`. That is the steps below a recipe can do;
the others it prints for you to make.

1. **Install** — `uv add xtr-asset`; add the `storage` extra for a package kept in a storage.
2. **Activate** — `AssetBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`
   (`from xtr_asset.bundle import AssetBundle`). The console bundle comes along when xtr-console is
   installed. List the HTTP kernel and jinja bundles for the delivery and the template functions.
3. **Configure** — name the packages in `<app>/config/packages/asset.py`; with none, paths stay
   unversioned at the root. Environment and ignore lines: nothing.
4. **Check** — `debug:bundles` shows `asset` as `active`; `assets:check` exits `0` once the assets
   are built.
5. **Remove** — drop the `BUNDLES` entry and `<app>/config/packages/asset.py`, then
   `uv remove xtr-asset`.

## Errors

All derive from `AssetError`:

- `AssetNotFoundError` — a path the manifest does not name (`.name`, `.source`, `.alternatives`).
- `EntryNotFoundError` — a name that is no entry point; an `AssetNotFoundError`.
- `ManifestError` — a manifest missing, unreadable or of the wrong shape, or none to read
  (`.path` is `None`, `.reason`). Build the assets first.
- `PackageNotFoundError` — an unknown package name (`.name`, `.known_names`).
- `InvalidArgumentError` — an argument a package cannot use; also a `ValueError`.
- `InvalidConfigurationError` — contradicting settings (`.setting`, `.reason`); also a `ValueError`.

## Do not

- Do not hash, rewrite or build files here, or call Vite from the application: the build is
  external, and only its manifest is read.
- Do not give `asset()` or `url()` untrusted input: absolute URLs pass through.
- Do not set `cache="immutable"` on a package without a manifest: its file names do not change with
  their content.
- Do not expect the application to hand out a file the current manifest no longer names: keep the
  previous builds on a CDN or web server until the switch is done.
- Do not leave `root` set where a web server or CDN serves the files instead.
- Do not rely on `dev_server` outside debug mode: it is ignored there.
- Do not read the manifest by hand to build a URL; ask `Packages`.
