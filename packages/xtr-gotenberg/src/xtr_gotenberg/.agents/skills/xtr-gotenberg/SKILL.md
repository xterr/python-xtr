---
name: xtr-gotenberg
description: How to make PDFs and screenshots with xtr-gotenberg, fluent builders for a Gotenberg 9 server covering HTML, URL, Markdown and office conversion, every PDF operation (merge, split, stamp, encrypt, sign, convert, extract, read) and typed stages, with results read by processors so large files stream to disk, a storage or an HTTP response, webhooks, templates through xtr-jinja, configured defaults, a profiler panel and test helpers. Use when code must turn a page, a URL, Markdown or an office document into a PDF or an image, when PDFs must be merged, split, stamped, encrypted, signed or read, when a generated file must be saved, streamed or returned from a controller, when Gotenberg should answer at a webhook, when a builder default or webhook must be configured, when a test must check what was sent to Gotenberg, or when adding GotenbergBundle to an application.
---

# xtr-gotenberg

A builder per Gotenberg route collects what one request sends and does nothing until
`generate()`. The answer comes back as a result whose file is not read yet; a processor reads it
chunk by chunk, so no file is ever held. Application code asks the container for
`GotenbergInterface`, never builds a client.

## Quick reference

- `gotenberg: GotenbergInterface`. `gotenberg.pdf()` has `html`, `url`, `markdown`, `office`, 30
  operations (`merge`, `split`, `select`, `delete`, `insert`, `compose`, `rotate`, `stamp_text`,
  `stamp_image`, `stamp_pdf`, `set_metadata`, `clear_metadata`, `set_bookmarks`, `set_form`,
  `flatten_form`, `flatten_transparency`, `convert_colors`, `redact`, `autotag`, `attach`,
  `detach`, `optimize`, `encrypt`, `decrypt`, `remediate`, `sign`, `timestamp`, `render`,
  `extract_attachments`, `extract_text`), `pipe` and six reads (`info`, `read_metadata`,
  `read_bookmarks`, `list_attachments`, `read_form`, `validate`). `gotenberg.screenshot()` has
  `html`, `url`, `markdown`. `await gotenberg.health()` and `await gotenberg.version()` ask the
  server. Each call hands back a new builder; never keep one.
- Every setter returns the builder. Nothing is read, rendered or sent before `generate()`.
  Every setter of every builder is in [builders](references/builders.md), every stage in
  [stages](references/stages.md).
- `await builder.generate()` gives `GotenbergFileResult` (a file), `GotenbergJsonResult` (a read
  route, `await result.json()`). `await builder.generate_async()` gives `GotenbergAsyncResult`
  and needs a webhook. Setting a webhook and calling `generate()`, or the other way round, is
  refused.
- A file result is read once, by `await result.process()`, `result.chunks()` or `await
  result.to_response(factory)`. Read, process or close every result: an unread unbuffered answer
  keeps its pooled connection until then. `await result.close()` lets go of one nobody reads, and
  `async with await builder.generate() as result:` closes it however the block ends.
- Files in: `files(*sources)` takes a path (`str` or `Path`), a `MultipartFile` or a
  `(name, bytes)` pair; anything else, two with one name, or a path naming no file, are refused as
  they are given. Order: `sort_files_by_name()` (Gotenberg's) or `sort_files_by_call()`.
- `file_name("report")` names the output, ASCII only. Gotenberg adds the extension, so `report`
  and `report.pdf` both give `report.pdf`.
- Defaults are typed configuration: `GotenbergConfig(default_options=DefaultOptionsConfig(...))`,
  see [configuration](references/configuration.md).
- Errors of this package derive from `GotenbergError`; the HTTP client's, the container's and a
  `MultipartFile`'s own come through unchanged, see [Errors](#errors).

## Print a page to PDF

```python
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.processor import InMemoryProcessor

result = await (
    gotenberg.pdf()
    .html()
    .content_raw("<h1>Invoice 7</h1>")
    .paper_size(PaperSize.A4)
    .landscape()
    .print_background()
    .file_name("invoice-7")
    .processor(InMemoryProcessor())
    .generate()
)
document = await result.process()
print(result.get_file_name(), len(document))
```

The page is `content(template, context)` (xtr-jinja), `content_raw(html)` or `content_file(path)`.
`url().url(address)` prints a URL, `markdown()` needs the page and `files(*md_paths)` with
`{{ toHTML "notes.md" }}` in the page. Header, footer, assets, cookies, waits and failure rules
are in [builders](references/builders.md). A missing page raises `MissingRequiredFieldError`.

A URL Chromium cannot reach still prints, as Chromium's error page. To fail instead, add
`fail_on_resource_loading_failed()` (a refused connection, a host that does not resolve) or
`fail_on_http_status_codes(...)`: Gotenberg then answers `409`, a `ClientError`.

## Convert office documents and take screenshots

```python
from pathlib import Path

from xtr_gotenberg.enumeration import ScreenshotFormat
from xtr_gotenberg.stage import MergeStage

pack = await (
    gotenberg.pdf()
    .office()
    .files(Path("slide.docx"), Path("budget.xlsx"))
    .sort_files_by_call()
    .stages(MergeStage())
    .generate()
)
await pack.process()

image = await (
    gotenberg.screenshot()
    .url()
    .url("https://example.com/dashboard")
    .width(1280)
    .format(ScreenshotFormat.PNG)
    .generate()
)
await image.process()
```

Several documents come back as a ZIP unless a `MergeStage` joins them.

## Edit PDFs, alone or as stages

An operation is a builder with its own route, and a stage with the same options.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.stage import RenderStage, RotateStage, StampTextStage

stamped = await (
    gotenberg.pdf()
    .stamp_text()
    .files(Path("contract.pdf"))
    .text("DRAFT")
    .position(StampPosition.CENTER)
    .generate()
)
await stamped.process()

piped = await (
    gotenberg.pdf()
    .pipe()
    .files(Path("report.pdf"))
    .stages(RotateStage(90, pages="1"), StampTextStage("COPY"), RenderStage(dpi=96))
    .generate()
)
await piped.process()
```

`stages(...)` also exists on `html`, `url`, `markdown` and `office`. A file a stage reads is a
`MultipartFile` and is uploaded with the request; one read from a path naming no file is refused by
`stages()`, naming the stage. Which stage may follow which is Gotenberg's to say: a list it cannot
run is a `ClientError` naming the stage.

## Read PDFs

```python
from pathlib import Path

from xtr_gotenberg.enumeration import RemediationProfile

found = await gotenberg.pdf().info().files(Path("a.pdf")).generate()
print(await found.json())

checked = await (
    gotenberg.pdf().validate().files(Path("a.pdf")).profile(RemediationProfile.PDF_A_2B).generate()
)
print(await checked.json())
```

`json()` is one object keyed by the name of each PDF, as Gotenberg wrote it. Read builders take
`password(...)` and have no webhook. `validate()` needs `profile(...)`: without it, it is a
`MissingRequiredFieldError`.

## Save, stream or return the result

```python
from pathlib import Path

from xtr_gotenberg.processor import ChainProcessor, FileProcessor, InMemoryProcessor

result = await (
    gotenberg.pdf()
    .html()
    .content_raw("<h1>Receipt</h1>")
    .file_name("receipt")
    .processor(ChainProcessor(FileProcessor(Path("out")), InMemoryProcessor()))
    .generate()
)
path, content = await result.process()
```

Processors: `NullProcessor` (reads, keeps nothing; the default), `InMemoryProcessor` (`bytes`),
`TempfileProcessor` (an open file you close), `FileProcessor(directory)` (a `Path`),
`StorageProcessor(writer, location)` (xtr-storage; `location` is a path or a function of the
name), `ChainProcessor(*processors)` (a tuple). None leaves half a file behind.

Not wanted after all: `await result.close()`, or make it in a block that closes it.

```python
async with await gotenberg.pdf().html().content_raw("<p>x</p>").generate() as unread:
    print(unread.get_content_type())
```

In a route of the FastAPI application `app`, reach both services with `Injected[...]` and return
the result as the response; the file streams while it arrives:

```python
from starlette.responses import Response
from xtr_dependency_injection import Injected
from xtr_http_kernel.bridge import StarletteHttpFactoryInterface

from xtr_gotenberg import GotenbergInterface


@app.get("/receipt.pdf")
async def receipt(
    gotenberg: Injected[GotenbergInterface],
    factory: Injected[StarletteHttpFactoryInterface],
) -> Response:
    made = await gotenberg.pdf().html().content_raw("<h1>Receipt</h1>").generate()
    return await made.to_response(factory)
```

Stop reading early with `async with contextlib.aclosing(result.chunks())`.

A large file goes up as `MultipartFile(Path(...), "name.pdf")` or `MultipartFile(async_iterable,
"name.pdf")`, or Gotenberg fetches it with `download_from(DownloadFrom(url))`. The details of
results, processors and streaming are in [results](references/results.md).

## Answer at a webhook

```python
from pathlib import Path

accepted = await (
    gotenberg.pdf()
    .merge()
    .files(Path("a.pdf"), Path("b.pdf"))
    .webhook_url("https://app.example.com/hooks/file", "https://app.example.com/hooks/events")
    .trace("invoice-7")
    .generate_async()
)
print(accepted.get_status_code())
```

A webhook has both URLs, or is the name of a configured one: `webhook_configuration("billing")`,
read only as the request goes out, so an unknown name is refused by `generate_async()`. The
answer is `204`; the file and the events come to your endpoint, with `trace` (ASCII, no control
character) as `correlationId`. A control character in `trace()` or `webhook_extra_headers()` is
refused as it is given. Failures of the form or the page reach the events URL, never the caller.

## Render a template

With xtr-jinja active, `content`, `header` and `footer` take a template name. Inside the template,
`gotenberg_asset(path)`, `gotenberg_font_face(path, name)` and `gotenberg_font_style_tag(path,
name)` upload a file from the asset directories and link to it.

```python
result = await (
    gotenberg.pdf()
    .html()
    .content("invoice.html.j2", {"number": 7})
    .header("header.html.j2", {"company": "Acme"})
    .generate()
)
await result.process()
```

A template that fails is a `PartRenderingError` naming the part. Without xtr-jinja, `content()`
raises `GotenbergRuntimeError`; use `content_raw()` or `content_file()`.

## Configure

`config/packages/gotenberg.py` returns a `GotenbergConfig`. Defaults are one typed options class
per builder, named after the facade method (`HtmlPdfOptionsConfig`, `UrlScreenshotOptionsConfig`),
checked when the configuration is made.

```python
from xtr_dependency_injection import configure, env
from xtr_gotenberg.bundle import (
    DefaultOptionsConfig,
    GotenbergConfig,
    HtmlPdfOptionsConfig,
    PdfDefaultOptionsConfig,
    WebhookConfig,
)
from xtr_gotenberg.enumeration import PaperSize


@configure
def gotenberg() -> GotenbergConfig:
    return GotenbergConfig(
        version="9.14.0",
        webhooks={"billing": WebhookConfig(env("BILLING_URL"), env("BILLING_EVENTS_URL"))},
        default_options=DefaultOptionsConfig(
            pdf=PdfDefaultOptionsConfig(
                html=HtmlPdfOptionsConfig(paper_size=PaperSize.A4, print_background=True)
            ),
        ),
    )
```

The server's URL is the `base_uri` of the scoped HTTP client `gotenberg`, which `GOTENBERG_DSN`
sets. Timeouts, retries and credentials go on that client. A webhook's settings read with `env()`
are read when a builder first sends to that webhook: one left unset fails that request alone.

## Testing

`xtr_gotenberg.testing` has no framework dependency. A `GotenbergClientAsserter` takes the place of
the client, sends nothing and records each request.

```python
from pathlib import Path

from xtr_gotenberg import GotenbergPdf
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.testing import GotenbergClientAsserter, mock_file_result
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

asserter = GotenbergClientAsserter(b"%PDF-1.7", "invoice.pdf")
pdf = GotenbergPdf(
    asserter,
    CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    WebhookConfigurationRegistry({}),
    AssetBaseDirFormatter(Path.cwd(), ()),
    None,
    BuilderConfigurator({}),
)
result = await pdf.html().content_raw("<h1>Hi</h1>").landscape().generate()
await result.process()

asserter.assert_endpoint_called("forms/chromium/convert/html")
asserter.assert_form_field_equals("landscape", "true")
asserter.assert_file_part_present("files", "index.html")

stand_in = mock_file_result(b"%PDF-1.7", "invoice.pdf")
print(stand_in.get_file_name())
```

The checks read the last request; `get_calls()` gives every one. Live tests run only on request:
`GOTENBERG_URL=http://127.0.0.1:3000 uv run pytest -m live tests/live`; a plain `pytest` deselects
them.

## Use in an application

1. `uv add xtr-gotenberg`, then `uv run xtr-recipes recipes:sync`: it lists `GotenbergBundle`
   (`{"all": True}`, imported from `xtr_gotenberg.bundle`), writes `config/packages/gotenberg.py`
   and adds `GOTENBERG_DSN` to `.env`.
2. Run a Gotenberg 9 server where `GOTENBERG_DSN` points, such as
   `docker run --rm -p 3000:3000 gotenberg/gotenberg:9.14.0`. Set the variable to the real server
   in production.
3. Configure defaults, webhooks and asset directories in `config/packages/gotenberg.py`. With
   xtr-jinja, templates are rendered; with xtr-logging, the `gotenberg` channel is added.
4. Check with `debug:bundles`: `gotenberg` and `http_client` are active.

Without the scoped client the application still boots; asking for Gotenberg fails naming the
client and `GOTENBERG_DSN`, before anything is sent.

## Errors

Errors of this package derive from `GotenbergError`. These come through unchanged: the HTTP
client's (`TransportError`, `DecodingError`, and `InvalidArgumentError` for a file gone by the
time the request is sent); a `MultipartFile`'s `InvalidArgumentError` as you make one; the
container's `ServiceResolutionError` for a service it cannot build, the error as its cause (no
scoped client, a configured webhook's variable unset); and the testing checks' `AssertionError`.

| Error | Raised when |
|---|---|
| `ClientError` | Gotenberg answered outside 2xx; the message is Gotenberg's own |
| `InvalidBuilderConfigurationError` | a value Gotenberg cannot take, a webhook mismatch, a file name or a header that is not ASCII or holds a control character, a file source of no accepted kind, a path naming no file (a stage's too) |
| `MissingRequiredFieldError` | no file, page, URL or stage |
| `PartRenderingError` | the page, header or footer template failed |
| `ProcessorError` | a processor could not take the file, or it was read, or its result closed, already |
| `VersionCompatibilityError` | the server is older than 9.0.0 |
| `WebhookConfigurationError` | an unconfigured webhook name, or a bad URL |
| `JsonEncodingError` | a JSON field cannot be written |
| `GotenbergRuntimeError`, `LogicError` | no scoped client or renderer; misuse of the library |

## Do not

- Do not keep a builder to make a second document: ask the facade again.
- Do not leave a result unread. Process it, read its chunks, pass it on as a response or close
  it (`await result.close()`, `async with`), or its connection stays held.
- Do not read a file result twice, or call `generate()` after naming a webhook, or
  `generate_async()` without one.
- Do not hold a large file in memory: use `FileProcessor`, `StorageProcessor` or `to_response()`,
  and `MultipartFile` with a path or an async iterable on the way up.
- Do not give `file_name()` a name with a character outside ASCII.
- Do not put a credential in a webhook URL: use `webhook_extra_headers`, which the traces mask.
  The web profiler's `exception` panel (the HTTP kernel's, development only) shows a failing
  route's local variables unmasked, a builder's request among them: keep real credentials out of
  a development profiler.
- Do not build a client, a pool or a session for Gotenberg: the bundle owns them, and the server
  is reached through the scoped HTTP client `gotenberg`.
- Do not inject the container to reach Gotenberg: ask for `GotenbergInterface`.
