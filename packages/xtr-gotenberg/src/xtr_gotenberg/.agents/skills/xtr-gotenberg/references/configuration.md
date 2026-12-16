# Configuration

`GotenbergConfig` is a frozen dataclass buildable with no arguments. The bundle builds and boots
with none, and does no I/O until a service is requested.

| Field | Default | What it is |
|---|---|---|
| `http_client` | `"gotenberg"` | the scoped HTTP client Gotenberg is reached through; its `base_uri` is the server |
| `version` | `None` | the release the server runs, such as `"9.14.0"`, so it is never asked; `None` asks once |
| `assets_directory` | `("%kernel.project_dir%/assets",)` | where an asset named by a relative path is looked for, first match wins |
| `webhooks` | none | `WebhookConfig`s by name |
| `default_options` | none | `DefaultOptionsConfig` |

```python
from xtr_dependency_injection import env
from xtr_gotenberg.bundle import (
    DefaultOptionsConfig,
    GotenbergConfig,
    HtmlPdfOptionsConfig,
    PdfDefaultOptionsConfig,
    ScreenshotDefaultOptionsConfig,
    UrlScreenshotOptionsConfig,
    WebhookConfig,
)
from xtr_gotenberg.enumeration import PaperSize

config = GotenbergConfig(
    assets_directory=("%kernel.project_dir%/theme", "%kernel.project_dir%/assets"),
    webhooks={
        "billing": WebhookConfig(
            env("BILLING_URL"),
            env("BILLING_EVENTS_URL"),
            extra_http_headers={"Authorization": env("BILLING_TOKEN")},
        ),
    },
    default_options=DefaultOptionsConfig(
        webhook=None,
        pdf=PdfDefaultOptionsConfig(
            html=HtmlPdfOptionsConfig(paper_size=PaperSize.A4, print_background=True),
        ),
        screenshot=ScreenshotDefaultOptionsConfig(url=UrlScreenshotOptionsConfig(width=1280)),
    ),
)
print(sorted(config.webhooks))
```

## Default options

- `DefaultOptionsConfig` has `pdf`, `screenshot` and `webhook`. `pdf` and `screenshot` hold one
  options class per facade method, named after it: `html` is an `HtmlPdfOptionsConfig`, `url` of
  the screenshots a `UrlScreenshotOptionsConfig`, `stamp_pdf` a `StampPdfPdfOptionsConfig`,
  `read_form` a `ReadFormPdfOptionsConfig`.
- A field is the setter of the same name, `None` by default, which leaves it to the builder. A
  setter taking any number of values takes a tuple. Only a setter that makes a sensible default
  is configurable: a page's paper, margins, waits, failure rules and cookies, not its content,
  its files or a stage's own input.
- A default is checked when the configuration is made, as the setter checks it. It is set first,
  so the code making the document replaces it.
- `DefaultOptionsConfig(webhook="billing")` names a configured webhook for every builder that
  takes one, unless its own defaults name another. Every such builder then answers at the webhook:
  `generate()` is refused and `generate_async()` is the call. An unknown name is a
  `WebhookConfigurationError` when the configuration is made.

## Webhooks

`WebhookConfig(success_url, events_url, method=None, extra_http_headers={})`. `method` is
`HttpMethod.POST`, `PUT` or `PATCH`. Both URLs must be absolute `http` or `https` URLs written in
ASCII, checked when written in the configuration, or when read from the environment. A setting
read with `env()` is read when it is used: the first time a builder sends to that webhook. A
webhook whose variables are unset keeps no other document from being made; a request naming it
fails before anything is sent, a `ServiceResolutionError` caused by the missing variable. The
headers are kept out of the `repr` and masked in the profiler.

The bundle registers each webhook as a `WebhookConfiguration` service qualified by its name, and
`WebhookConfigurationRegistryInterface`, whose `await registry.get(name)` builds the one named.

## The scoped client

```python
from dataclasses import replace

from xtr_dependency_injection import env
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig


def add_gotenberg_client(config: HttpClientConfig) -> HttpClientConfig:
    return replace(
        config,
        scoped_clients={
            **config.scoped_clients,
            "gotenberg": ScopedClientConfig(base_uri=env("GOTENBERG_DSN")),
        },
    )
```

The recipe writes this as a second `@configure` function. Timeouts, retries and credentials go on
this client. With no scoped client under the name `http_client` gives, the bundle builds and boots,
and asking for Gotenberg fails naming the client and `GOTENBERG_DSN`.

## Versions

A server older than 9.0.0 is refused with a `VersionCompatibilityError`. One older than 9.14.0
works, and one warning per release is logged on the `gotenberg` channel while the logging bundle
is active.
