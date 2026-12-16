<div align="center">

# xtr-gotenberg

**PDFs and screenshots made by a Gotenberg 9 server from HTML, URLs, Markdown and office documents, and every PDF operation it runs, through fluent builders with configured defaults, streamed results and processors.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="asyncio" src="https://img.shields.io/badge/asyncio-native-1f6feb">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

Turning a page into a PDF is a request to a server. The work is in everything around it: the form
fields Gotenberg expects, the files that go beside the page, the order a merge works in, the
webhook that answers later, the document that is too large to hold, the password that must not
land in a log. Every application ends up writing that layer, and each writes it slightly
differently.

This package is that layer, for Gotenberg 9. A **builder** per route collects what one request
sends and does nothing until you ask for the document. The result is handed to a **processor**
that reads the file as it arrives, so a large PDF goes to disk, a storage or a browser without
ever being held. Defaults live in typed configuration, not in every call site. The same stage
classes that run an operation inside a conversion run it alone on a route of its own.

Everything goes through [xtr-http-client](../xtr-http-client): its scoped clients carry the
timeouts, retries and credentials, and files are uploaded and downloaded in a stream.

## Install

```sh
uv add xtr-gotenberg
uv add xtr-jinja        # beside it: a page, a header or a footer given as a template
uv add xtr-logging      # beside it: the `gotenberg` channel a dated server is reported to
uv add xtr-storage      # beside it: StorageProcessor, a document written to a storage
uv add xtr-http-kernel  # beside it: a result passed on as a response, and the profiler panel
```

Requires Python 3.14.4+ and a Gotenberg 9 server. The routes and form fields are those of
Gotenberg 9.14.0; `docker run --rm -p 3000:3000 gotenberg/gotenberg:9.14.0` starts one. The
package depends on [xtr-http-client](../xtr-http-client),
[xtr-http-client-contracts](../xtr-http-client-contracts),
[xtr-dependency-injection](../xtr-dependency-injection) and
[xtr-logging-contracts](../xtr-logging-contracts). The packages above are optional: what needs
one is wired when it is installed and its bundle is active, and nothing here imports it before.

## Quick start

With the bundle listed (see [Use in an application](#use-in-an-application)), ask the container
for `GotenbergInterface`. It hands out the builders: `pdf()` for the routes making or reading a
PDF, `screenshot()` for the routes taking one. Each call gives a new builder, made for one
document.

```python
from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.processor import InMemoryProcessor


class InvoiceMaker:
    def __init__(self, gotenberg: GotenbergInterface) -> None:
        self._gotenberg = gotenberg

    async def make(self, number: int) -> bytes:
        result = await (
            self._gotenberg.pdf()
            .html()
            .content_raw(f"<h1>Invoice {number}</h1>")
            .paper_size(PaperSize.A4)
            .file_name(f"invoice-{number}")
            .processor(InMemoryProcessor())
            .generate()
        )
        document = await result.process()
        assert isinstance(document, bytes)  # InMemoryProcessor makes bytes
        return document


maker = InvoiceMaker(gotenberg)
pdf = await maker.make(7)
print(len(pdf))
```

The snippets in this page run inside a coroutine, with `gotenberg` the `GotenbergInterface` the
container hands out. Three things in that one are worth saying out loud.

Nothing is sent before `generate()`. Setters only write to the builder, so making and setting one
up costs nothing, and a request that is incomplete is refused first with a
`MissingRequiredFieldError` that names what is missing.

`generate()` hands back a result with the file **not read yet**. The answer is still arriving;
`process()` reads it through the processor the builder was given. See
[Results and processors](#results-and-processors).

`file_name("invoice-7")` names the file Gotenberg makes. Gotenberg ends it with the extension of
what it made, so `invoice-7` and `invoice-7.pdf` both give `invoice-7.pdf`.

### Without the container

The bundle is an integration on top. Every class is built from its constructor, so the facade can
be made by hand over any HTTP client whose `base_uri` is the server:

```python
from pathlib import Path

from xtr_gotenberg import Gotenberg, GotenbergPdf, GotenbergScreenshot
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.version import CheckedVersionFetcher, HttpVersionFetcher
from xtr_gotenberg.webhook import WebhookConfigurationRegistry
from xtr_http_client import HttpClient

http_client = HttpClient.create(base_uri="http://localhost:3000/")
client = GotenbergClient(http_client)
services = (
    client,
    CheckedVersionFetcher(HttpVersionFetcher(client)),
    WebhookConfigurationRegistry({}),
    AssetBaseDirFormatter(Path.cwd(), ("assets",)),
    None,  # no template renderer: only HTML and files are taken
    BuilderConfigurator({}),  # no defaults
)
standalone = Gotenberg(GotenbergPdf(*services), GotenbergScreenshot(*services), client)
print(type(standalone.pdf().html()).__name__)
```

## Builders

`gotenberg.pdf()` has a method per route; each returns a builder of its own. A setter returns the
builder, so calls chain, and the last one is `generate()`:

| Facade method | Route | What it does |
|---|---|---|
| `html()` | `forms/chromium/convert/html` | prints an HTML page to PDF through Chromium |
| `url()` | `forms/chromium/convert/url` | prints the page at a URL |
| `markdown()` | `forms/chromium/convert/markdown` | prints Markdown files laid out in an HTML page |
| `office()` | `forms/libreoffice/convert` | converts office documents through LibreOffice |
| 30 PDF operations | `forms/pdf/<operation>` | one route per operation, see [PDF operations](#pdf-operations) |
| 6 read routes | `forms/pdf/<what it reads>` | answer with JSON, see [Reading PDFs](#reading-pdfs) |

`gotenberg.screenshot()` has `html()`, `url()` and `markdown()` for the routes taking an image.
`gotenberg.health()` and `gotenberg.version()` ask the server for its state and its release.

### Options every builder takes

Every builder of a route making a file has these; a read builder has `trace()` and `generate()`
only.

| Method | What it does |
|---|---|
| `file_name(name, disposition=Disposition.INLINE)` | names the file; `disposition` says whether a browser the result is passed on to shows it or saves it. ASCII only, no control characters, no space at either end; anything else is refused with an `InvalidBuilderConfigurationError`, never rewritten |
| `processor(processor)` | what reads the file, see [Results and processors](#results-and-processors) |
| `trace(correlation_id)` | names the request in Gotenberg's logs and its answer. It travels in a header, so a control character (a line break, a tab, NUL, DEL) is refused as it is given, and text outside ASCII when the document is asked for, both with an `InvalidBuilderConfigurationError` |
| `generate()` | sends the request, and returns the result |
| `generate_async()` | sends it for Gotenberg to answer at a webhook, see [Webhooks](#webhooks) |
| `stages(*stages)` | operations run on what the route made, see [Stages](#stages) |

The routes working on files share these too:

| Method | What it does |
|---|---|
| `files(*sources)` | the files to work on. A source is a path (a `str` or an `os.PathLike` such as `Path`), a `MultipartFile`, or a `(name, bytes)` pair; anything else, such as a `bytearray` given with a name, is refused naming what it is. Each is sent under its last name segment; two with one name, one with an extension the route does not take, or a path naming no file, are refused. A path is found as it is given, on the calling thread, and read as the request goes out |
| `archives(*sources)` | ZIP archives Gotenberg unpacks, each entry counting as an uploaded file; a source is what `files()` takes |
| `download_from(*downloads)` | files Gotenberg fetches itself, each a `DownloadFrom(url, extra_http_headers=..., filename=...)` |
| `file_order(order)`, `sort_files_by_name()`, `sort_files_by_call()` | the order the files are worked on in. By name is Gotenberg's own, numbers in a name compared as numbers. By call keeps the order you gave them by sending each upload as `000001-name.pdf`, `000002-name.pdf`, and only the upload is renamed |
| `webhook_url(...)`, `webhook_extra_headers(...)`, `webhook_configuration(name)` | the webhook, see [Webhooks](#webhooks) |

Each setter is described, with its signature, in the
[generated reference](src/xtr_gotenberg/.agents/skills/xtr-gotenberg/references/builders.md).
What follows is the shape of each family.

### Pages to PDF

`html()`, `url()` and `markdown()` print through Chromium. `html()` and `markdown()` take the
page in one of three ways, and each replaces the page given before:

| Method | The page is |
|---|---|
| `content(template, context=None)` | a template rendered when the document is asked for, see [Templates](#templates-xtr-jinja) |
| `content_raw(html)` | the HTML as given |
| `content_file(path)` | an HTML file, found now and read as the request goes out |

`url()` takes `url(url)` instead, and `markdown()` also `files(*paths)`: the `.md` files, named
in the page by `{{ toHTML "notes.md" }}`.

A URL Chromium cannot reach is still printed: what comes back is Chromium's own error page, as a
PDF. A failure rule makes the request fail instead: with `fail_on_resource_loading_failed()`, a
load that fails on the network (a refused connection, a host that does not resolve) has Gotenberg
answer `409`, which is a `ClientError`; `fail_on_http_status_codes(...)` does the same for a page
answering with one of the statuses given.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import EmulatedMediaType, PaperSize
from xtr_gotenberg.value_object import Cookie

result = await (
    gotenberg.pdf()
    .html()
    .content_raw("<h1>Quarterly report</h1><img src='logo.png'>")  # loaded by its name
    .assets(Path("img/logo.png"))
    .paper_size(PaperSize.A4)
    .margins("1cm", "1cm", "2cm", "1cm")
    .landscape()
    .print_background()
    .emulated_media_type(EmulatedMediaType.PRINT)
    .cookies(Cookie("session", "abc", "example.com", secure=True))
    .wait_for_selector("#chart.ready")
    .fail_on_http_status_codes(499, 500, 502)
    .file_name("report")
    .generate()
)
await result.process()
```

The setters come in groups, shared by the Chromium builders:

| Group | Setters |
|---|---|
| Header and footer | `header` / `footer` (a template), `header_raw` / `footer_raw` (HTML), `header_file` / `footer_file` |
| Assets | `assets(*paths)`, `add_asset(path)`: uploaded beside the page and loaded by their name |
| Page (PDF) | `paper_size`, `paper_width`, `paper_height`, `margin_top`, `margin_bottom`, `margin_left`, `margin_right`, `margins`, `landscape`, `prefer_css_page_size`, `scale`, `print_background`, `omit_background`, `single_page`, `native_pages`, `native_bookmarks`, `native_tagged_pdf` |
| Request to the page | `cookies`, `extra_http_headers`, `user_agent` |
| Emulation | `emulated_media_type`, `emulated_media_features` |
| Wait | `wait_delay`, `wait_for_expression`, `wait_for_selector`, `wait_for_window_status` |
| Failing the request | `fail_on_http_status_codes`, `fail_on_resource_http_status_codes`, `ignore_resource_http_status_domains`, `fail_on_resource_loading_failed`, `ignore_resource_loading_failed_domains`, `fail_on_console_exceptions`, `fail_on_console_message_types` |
| Performance | `skip_network_idle_event`, `skip_network_almost_idle_event` |

A length takes a string with a unit (`"2cm"`) or a number of inches. An asset is a path found in
the application's [asset directories](#configure-defaults-webhooks-and-assets), an absolute path,
or a URL the page loads itself.

### Screenshots

`screenshot().html()`, `.url()` and `.markdown()` take a page the way their PDF twins do, with
the same request, emulation, wait, failure and performance setters, and these for the image:

| Setter | What it does |
|---|---|
| `width(width)`, `height(height)` | the window the page is laid out in |
| `clip(clip=True)`, `selector(selector)` | capture the window alone, or one element |
| `format(image_format)` | `ScreenshotFormat.PNG`, `JPEG` or `WEBP` |
| `quality(quality)` | JPEG compression |
| `omit_background`, `optimize_for_speed`, `device_scale_factor` | transparent background, fast encoding, sharper pixels |

```python
from xtr_gotenberg.enumeration import ScreenshotFormat

result = await (
    gotenberg.screenshot()
    .url()
    .url("https://example.com/dashboard")
    .width(1280)
    .height(720)
    .format(ScreenshotFormat.WEBP)
    .quality(80)
    .generate()
)
print(result.get_content_type())
await result.process()
```

### Office documents

`office()` converts what LibreOffice reads, among them Word, Excel, PowerPoint and OpenDocument
files. Each document becomes a PDF named after it (`report.docx.pdf`); Gotenberg answers with a ZIP
archive when more than one is left, unless a [merge stage](#stages) joins them.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import NativePdfa
from xtr_gotenberg.stage import MergeStage

result = await (
    gotenberg.pdf()
    .office()
    .files(Path("slide.docx"), Path("budget.xlsx"))
    .sort_files_by_call()
    .landscape()
    .native_pdfa(NativePdfa.PDF_A_2B)
    .stages(MergeStage())
    .file_name("pack")
    .generate()
)
await result.process()
```

The page setters are `password`, `locale`, `landscape`, `paper_size`, `paper_width`,
`paper_height`, `native_pages`, `single_page`, `skip_empty_pages`, `update_indexes`,
`show_tracked_changes` and `fail_on_missing_fonts`. Besides them:

| Group | Setters |
|---|---|
| Export | `export_form_fields`, `allow_duplicate_field_names`, `native_bookmarks`, `export_bookmarks_to_pdf_destination`, `export_placeholders`, `export_notes`, `export_notes_in_margin`, `export_notes_pages`, `export_only_notes_pages`, `export_hidden_slides`, `use_transition_effects`, `convert_ooo_target_to_pdf_target`, `export_links_relative_fsys`, `add_original_document_as_stream` |
| Images | `native_quality`, `native_lossless_image_compression`, `native_reduce_image_resolution`, `native_max_image_resolution`, `downscale_images_to` |
| PDF formats | `native_pdfa`, `native_pdfua`, `native_tagged_pdf` |
| Watermark | `native_watermark_text`, `native_watermark_color`, `native_watermark_font_size`, `native_watermark_rotation`, `native_watermark_font`, `native_tiled_watermark_text` |
| Viewer | `initial_view`, `initial_page`, `magnification`, `zoom`, `page_layout`, `open_bookmark_levels`, `resize_window_to_initial_page`, `center_window`, `open_in_full_screen_mode`, `display_pdf_document_title`, `hide_viewer_menubar`, `hide_viewer_toolbar`, `hide_viewer_window_controls` |

### PDF operations

Each operation has a builder of its own, working on the PDFs given with `files()`, `archives()` or
`download_from()`, and a [stage](#stages) of the same name. A builder takes the options of its
stage, as setters named after them.

| Method | What it does | Setters |
|---|---|---|
| `merge()` | joins the PDFs into one | `file_bookmarks`, `drop_signatures` |
| `split()` | splits each PDF | `every`, `ranges`, `drop_signatures` |
| `select()` | keeps pages | `pages`, `drop_signatures` |
| `delete()` | removes pages | `pages`, `drop_signatures` |
| `insert()` | inserts the pages of another PDF | `source`, `at`, `source_pages`, `drop_signatures` |
| `compose()` | lays pages out on new pages | `placements`, `paper_size`, `paper_width`, `paper_height`, `drop_signatures` |
| `rotate()` | turns pages | `angle`, `pages` |
| `stamp_text()` | stamps a line of text | `text`, `pages`, `x`, `y`, `position`, `font_size`, `font`, `color`, `opacity`, `rotation` |
| `stamp_image()` | stamps an image | `image`, `pages`, `x`, `y`, `position`, `width`, `height`, `opacity`, `rotation` |
| `stamp_pdf()` | stamps a page of another PDF | `source`, `source_page`, `pages`, `x`, `y`, `position`, `scale`, `opacity`, `rotation` |
| `set_metadata()` | writes the document information | `title`, `author`, `subject`, `keywords`, `creator`, `producer`, `creation_date`, `mod_date` |
| `clear_metadata()` | clears the metadata | `drop_signatures` |
| `set_bookmarks()` | replaces the outline | `bookmarks` |
| `set_form()` | fills form fields | `fields` |
| `flatten_form()` | burns form fields into the pages | `drop_signatures` |
| `flatten_transparency()` | makes transparent content opaque | `drop_signatures` |
| `convert_colors()` | converts to one color space | `target`, `drop_signatures` |
| `redact()` | blacks out regions | `regions`, `drop_signatures` |
| `autotag()` | tags untagged PDFs | none |
| `attach()` | embeds a file | `file`, `name`, `mime_type`, `relationship` |
| `detach()` | removes an embedded file | `name` |
| `optimize()` | shrinks each PDF | `object_streams`, `dedup`, `recompress_images`, `compress_streams`, `subset_fonts`, `drop_signatures` |
| `encrypt()` | protects with passwords | `user_password`, `owner_password`, `algorithm`, `permissions`, `drop_signatures` |
| `decrypt()` | removes the encryption | `password`, `drop_signatures` |
| `remediate()` | repairs to a conformance profile | `profile`, `language`, `aggressive`, `figure_alt_text`, `xml`, `level`, `document_type`, `drop_signatures` |
| `sign()` | signs each PDF | `certificate`, `key`, `certificate_password`, `reason`, `location`, `contact_info`, `name`, `pades`, `timestamp_url` |
| `timestamp()` | timestamps each PDF | `timestamp_url` |
| `render()` | draws pages as images | `pages`, `dpi`, `format`, `quality` |
| `extract_attachments()` | writes out the embedded files | `name` |
| `extract_text()` | writes out the text | `pages`, `format`, `invisible`, `artifacts`, `annotations` |
| `pipe()` | runs [stages](#stages) one after the other | `stages` only |

A file an option names (the PDF an insertion takes pages from, the image a stamp draws, the
certificate a signature uses) is given as `files()` takes a file: a path, as text or an
`os.PathLike`, a `MultipartFile` or a `(name, bytes)` pair. It is uploaded under its own name
beside the PDFs. It is never renamed by the order the PDFs are
sorted in, and Gotenberg leaves it out of the PDFs it works on.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import StampPosition

result = await (
    gotenberg.pdf()
    .stamp_text()
    .files(Path("contract.pdf"))
    .text("DRAFT")
    .position(StampPosition.CENTER)
    .opacity(0.3)
    .file_name("contract-draft")
    .generate()
)
await result.process()

merged = await (
    gotenberg.pdf()
    .merge()
    .files(Path("q2.pdf"), Path("q1.pdf"))
    .sort_files_by_call()  # q2 first, as given
    .generate()
)
await merged.process()
```

### Reading PDFs

A read builder makes no file. `generate()` hands back a `GotenbergJsonResult`, and `json()` reads
the one JSON object Gotenberg answers with, keyed by the name of each PDF you sent. The shape is
Gotenberg's, handed over as it was written.

| Method | Route | Finds | Setters |
|---|---|---|---|
| `info()` | `forms/pdf/info` | pages, version and make-up | `password` |
| `read_metadata()` | `forms/pdf/metadata` | the metadata | `password` |
| `read_bookmarks()` | `forms/pdf/bookmarks` | the bookmarks | `password` |
| `list_attachments()` | `forms/pdf/attachments` | the embedded files | `password` |
| `read_form()` | `forms/pdf/form` | the form fields | `password`, `pages` |
| `validate()` | `forms/pdf/validate` | conformance to profiles | `profile` (required), `password` |

They take `files()`, `archives()` and `download_from()` as the operations do. They take no webhook:
a read route answers at once, so `generate_async()` on one is refused before anything is sent.
`validate()` needs the profile to check against: without `profile(...)` it is a
`MissingRequiredFieldError`, before anything is sent.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import RemediationProfile

found = await gotenberg.pdf().info().files(Path("a.pdf")).generate()
print((await found.json())["a.pdf"])

checked = await (
    gotenberg.pdf().validate().files(Path("a.pdf")).profile(RemediationProfile.PDF_A_2B).generate()
)
print(await checked.json())
```

## Stages

A stage is one operation a PDF goes through, as an item of the `stages` a request sends: stamp,
then encrypt, then render a preview. The Chromium builders, `office()` and `pipe()` take them with
`stages(*stages)`, and run them in order on what the route made. Each stage is a frozen dataclass
holding the options Gotenberg reads for its operation; an option left out takes Gotenberg's
default.

| Stage | Required | Options |
|---|---|---|
| `AttachStage` | `file` | `name`, `mime_type`, `relationship` |
| `AutotagStage` | | |
| `ClearMetadataStage` | | `drop_signatures` |
| `ComposeStage` | `placements` | `paper_size`, `paper_width`, `paper_height`, `drop_signatures` |
| `ConvertColorsStage` | `target` | `drop_signatures` |
| `DecryptStage` | | `password`, `drop_signatures` |
| `DeleteStage` | `pages` | `drop_signatures` |
| `DetachStage` | `name` | |
| `EncryptStage` | `user_password` or `owner_password`, or both | `algorithm`, `permissions`, `drop_signatures` |
| `ExtractAttachmentsStage` | | `name` |
| `ExtractTextStage` | | `pages`, `format`, `invisible`, `artifacts`, `annotations` |
| `FlattenFormStage`, `FlattenTransparencyStage` | | `drop_signatures` |
| `InsertStage` | `source` | `at`, `source_pages`, `drop_signatures` |
| `MergeStage` | | `file_bookmarks`, `drop_signatures` |
| `OptimizeStage` | | `object_streams`, `dedup`, `recompress_images`, `compress_streams`, `subset_fonts`, `drop_signatures` |
| `RedactStage` | `regions` | `drop_signatures` |
| `RemediateStage` | `profile` | `language`, `aggressive`, `figure_alt_text`, `xml`, `level`, `document_type`, `drop_signatures` |
| `RenderStage` | | `pages`, `dpi`, `format`, `quality` |
| `RotateStage` | `angle` | `pages` |
| `SelectStage` | `pages` | `drop_signatures` |
| `SetBookmarksStage` | `bookmarks` | |
| `SetFormStage` | `fields` | |
| `SetMetadataStage` | | `title`, `author`, `subject`, `keywords`, `creator`, `producer`, `creation_date`, `mod_date` |
| `SignStage` | `certificate` | `key`, `certificate_password`, `reason`, `location`, `contact_info`, `name`, `pades`, `timestamp_url` |
| `SplitStage` | | `every`, `ranges`, `drop_signatures` |
| `StampImageStage` | `image` | `pages`, `x`, `y`, `position`, `width`, `height`, `opacity`, `rotation` |
| `StampPdfStage` | `source` | `source_page`, `pages`, `x`, `y`, `position`, `scale`, `opacity`, `rotation` |
| `StampTextStage` | `text` | `pages`, `x`, `y`, `position`, `font_size`, `font`, `color`, `opacity`, `rotation` |
| `TimestampStage` | `timestamp_url` | |

A stage is checked as it is made: an option Gotenberg refuses, such as an opacity outside 0 to 1,
is an `InvalidBuilderConfigurationError` before anything is sent, and one missing what it needs
(an encryption with no password) a `MissingRequiredFieldError`. A required option comes first,
positional; the others are keywords. Which stage may follow which is
Gotenberg's to decide; a list it cannot run is answered with a 400 naming the stage, and that is a
`ClientError`.

A stage that reads a file takes it as a `MultipartFile`, and the builder uploads it with the
request. A file several stages read, such as one logo stamped on two page ranges, is uploaded once.
A file read from a path is looked for when `stages()` is given the stage, on the calling thread: a
path naming no file is an `InvalidBuilderConfigurationError` naming the stage and the path, and
the stages given before are kept.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.stage import (
    EncryptStage,
    RenderStage,
    RotateStage,
    StampImageStage,
    StampTextStage,
)
from xtr_http_client_contracts import MultipartFile

result = await (
    gotenberg.pdf()
    .html()
    .content_raw("<h1>Offer</h1>")
    .stages(
        StampTextStage("CONFIDENTIAL", position=StampPosition.TOP, opacity=0.4),
        EncryptStage(user_password="reader", owner_password="owner"),
    )
    .file_name("offer")
    .generate()
)
await result.process()

piped = await (
    gotenberg.pdf()
    .pipe()
    .files(Path("report.pdf"))
    .stages(
        RotateStage(90, pages="1"),
        StampImageStage(
            MultipartFile(Path("stamp.png"), "stamp.png"), position=StampPosition.BOTTOM_RIGHT
        ),
        RenderStage(dpi=96),
    )
    .generate()
)
await piped.process()
```

## Results and processors

`generate()` returns as soon as Gotenberg starts to answer. What it returns says what came back:

| Result | From | Read with |
|---|---|---|
| `GotenbergFileResult` | `generate()` of a route making a file | `process()`, `chunks()` or `to_response(factory)` |
| `GotenbergAsyncResult` | `generate_async()` | nothing: it says the request was accepted |
| `GotenbergJsonResult` | `generate()` of a read route | `await json()` |

All three have `get_status_code()`, `get_gotenberg_version()` and `close()`, and each is an async
context manager closing it on the way out. A file result also has
`get_file_name()` (the name in Gotenberg's `Content-Disposition`), `get_content_type()` and
`get_content_length()`, readable before the file is.

The file is **pulled**: a processor reads it a chunk at a time, in the order it arrives, and
makes something of it. Nothing is pushed to a callback, and no processor holds the file unless it
is the one that is meant to:

| Processor | Makes | Where the file goes |
|---|---|---|
| `NullProcessor` | `None` | nowhere: it is read and dropped. What a builder with no processor runs |
| `InMemoryProcessor` | `bytes` | memory, for a file small enough to hold |
| `TempfileProcessor` | an open `IO[bytes]` | a temporary file with no name, gone once you close it |
| `FileProcessor(directory)` | the `Path` | `directory/<name Gotenberg gave it>`, written in a worker thread |
| `StorageProcessor(writer, location)` | the location | a storage of [xtr-storage](../xtr-storage); `location` is a path, or a function of the file name |
| `ChainProcessor(*processors)` | a tuple, one item per processor | all of them at once, each reading every chunk |

No processor leaves half a file behind. `FileProcessor` writes beside the target and moves it into
place when the last chunk is in, so an earlier file of that name is replaced whole, and a broken
transfer, or a task cancelled while the file is written, leaves the directory as it was. A task
cancelled as the file is moved into place finds it there, whole: a rename cannot be stopped half
way. The name comes from an HTTP header, so one that would lead out of the directory is a
`ProcessorError`, not a path.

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
print(path, len(content))
```

The file is read **once**. After `process()`, `chunks()` or `to_response()`, asking again is a
`ProcessorError`; none of it is kept. Read, process or close every result: an unread unbuffered
answer keeps its pooled connection until then. `await result.close()` lets go of an answer
nobody reads, abandoning what is left of it, and a result is an async context manager that
closes it on the way out, however the block ends. An answer a reader took (processed, read as
chunks, passed on as a response) is that reader's to let go of, so closing its result does
nothing more, even before the response is sent. Reading a result that was closed is a
`ProcessorError`:

```python
async with await gotenberg.pdf().html().content_raw("<p>x</p>").generate() as result:
    if result.get_content_type() == "application/pdf":
        await result.process()
```

A reader that stops early closes what it was handed:

```python
from contextlib import aclosing

result = await gotenberg.pdf().html().content_raw("<p>x</p>").generate()
async with aclosing(result.chunks()) as chunks:
    first = await anext(chunks)
print(len(first))
```

### Passing a result on as a response

With [xtr-http-kernel](../xtr-http-kernel), a controller returns the file while it arrives.
`to_response(factory)` streams it as the response. Of Gotenberg's headers it passes on the file's
`Content-Type`, its `Content-Length` when Gotenberg announced one and did not encode the body,
which the HTTP client decodes, and `Gotenberg-Trace` and `Gotenberg-Version`; nothing else, so
neither what held for the connection to Gotenberg nor what offers what this response cannot do,
such as `Accept-Ranges` or `Last-Modified`. It adds a `Content-Disposition` saying whether a
browser shows or saves the file (as `file_name()` asked), and `X-Accel-Buffering: no`. The answer
is let go of once the response is sent and as soon as the client stops reading it.

A route of `app`, the application's FastAPI instance, reaches both services through the container
as any route reaches one (see [FastAPI](../xtr-dependency-injection#fastapi)):

```python
from starlette.responses import Response
from xtr_dependency_injection import Injected
from xtr_http_kernel.bridge import StarletteHttpFactoryInterface

from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.enumeration import Disposition


@app.get("/invoice.pdf")
async def download_invoice(
    gotenberg: Injected[GotenbergInterface],
    factory: Injected[StarletteHttpFactoryInterface],
) -> Response:
    result = await (
        gotenberg.pdf()
        .html()
        .content_raw("<h1>Invoice</h1>")
        .file_name("invoice", Disposition.ATTACHMENT)
        .generate()
    )
    return await result.to_response(factory)
```

A response that is made and never sent holds the answer: send it.

### Writing to a storage

```python
from xtr_storage import StorageWriterInterface

from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.processor import StorageProcessor


async def archive(gotenberg: GotenbergInterface, storage: StorageWriterInterface) -> object:
    result = await (
        gotenberg.pdf()
        .html()
        .content_raw("<h1>Statement</h1>")
        .processor(StorageProcessor(storage, lambda name: f"statements/{name}"))
        .generate()
    )
    return await result.process()
```

A storage that refuses the file is a `ProcessorError`. Nothing is deleted then: the adapters
xtr-storage ships write a file whole or not at all.

## Streaming large files

Neither direction holds a file.

**Up.** A file goes as a `MultipartFile`, whose content is bytes, a path or an async iterable of
bytes. A path is read in a thread as the request goes out, and the multipart form is written as it
is sent; the Content-Length is known unless an async iterable is in it, which goes chunked. The
HTTP client never sends an iterable twice, so a redirect that needs the body again fails with a
`TransportError` rather than send half of it.

```python
from collections.abc import AsyncIterator
from pathlib import Path

from xtr_http_client_contracts import MultipartFile


async def pieces() -> AsyncIterator[bytes]:
    for _ in range(3):
        yield b"%PDF-1.7\n"


result = await (
    gotenberg.pdf()
    .merge()
    .files(
        MultipartFile(Path("a.pdf"), "a.pdf"),
        MultipartFile(pieces(), "b.pdf", "application/pdf"),
    )
    .generate()
)
await result.process()
```

When the file is somewhere Gotenberg can reach, skip the trip through the application:
`download_from(DownloadFrom("https://files.example.com/big.pdf"))` has Gotenberg fetch it.

**Down.** The Gotenberg client asks the HTTP client for `buffer=False`: the answer is read forward,
straight off the network, and kept nowhere. Not in memory, not in a temporary file, and not by a
traced client or the profiler either. `FileProcessor`, `StorageProcessor` and `to_response()` pass
the chunks on as they come, so what is held at once is one chunk, however large the file is.

An unread unbuffered answer keeps its pooled connection until it is read, processed or closed, so
always do one of the three. `await result.close()`, or `async with` around the result, is the
cheapest way to say "not wanted": it abandons the transfer rather than read the file to its end.
A failed answer needs none of it: a status outside 2xx is a `ClientError` that has already read
Gotenberg's message and let the connection go. A URL Gotenberg quotes in that message is quoted
with its credential masked.

## Webhooks

A request that names a webhook is answered twice: at once with a `204`, and later by Gotenberg,
which uploads the file to the webhook's success URL and posts how it went to its events URL. Send
such a request with `generate_async()`; what comes back is a `GotenbergAsyncResult` saying the
request was accepted, not that the file was made.

```python
from pathlib import Path

from xtr_gotenberg.enumeration import HttpMethod

accepted = await (
    gotenberg.pdf()
    .merge()
    .files(Path("a.pdf"), Path("b.pdf"))
    .webhook_url(
        "https://app.example.com/hooks/file", "https://app.example.com/hooks/events", HttpMethod.PUT
    )
    .webhook_extra_headers({"Authorization": "Bearer token"})
    .trace("invoice-7")
    .generate_async()
)
print(accepted.get_status_code())
```

`trace("invoice-7")` is the `correlationId` Gotenberg's events carry; it travels in a header, so
it is ASCII: a control character is refused as it is given, any other text outside ASCII when the
document is asked for. Gotenberg sends each of `webhook_extra_headers()` as a header of its own, so
a name or a value holding a control character is refused as it is given; the error names the
header, never its value. A webhook is also named
by what the application configured, `webhook_configuration("billing")`, whose URLs, method and
headers replace those given before, so a credential meant for another webhook never reaches this
one; see [Configure defaults, webhooks and assets](#configure-defaults-webhooks-and-assets). The
configured webhook is read only as the request goes out, so a URL or extra headers given after
`webhook_configuration()` take the place of its own.

The rules are checked before anything is sent:

- `generate()` on a builder that names a webhook is an `InvalidBuilderConfigurationError`:
  Gotenberg would upload the file there and answer here with nothing.
- `generate_async()` on a builder that does not name both URLs is one too: Gotenberg takes a
  webhook only with both.
- `generate_async()` on a read builder is refused, as these routes take no webhook.
- A URL that is not an absolute `http` or `https` URL written in ASCII is a
  `WebhookConfigurationError`, which names it with its credential masked; so is a name no
  webhook is configured under, found out by `generate_async()`.

Gotenberg checks the webhook headers only. A form it cannot read, a page that fails to load or a
stage that fails is reported to the events URL as a `webhook.error` event, never to the caller of
`generate_async()`. This package ships no receiver for the callbacks: that is an endpoint of your
application.

## Templates (xtr-jinja)

With [xtr-jinja](../xtr-jinja) installed and its bundle active, `content()`, `header()` and
`footer()` take the name of a template, with the context it is rendered with, and render it when
the document is asked for, not before. A template that fails is a `PartRenderingError` naming
which of the three it was, the engine's error as its cause.

```jinja
{# templates/invoice.html.j2 #}
<style>{{ gotenberg_font_face("fonts/inter.woff2", "Inter") }}</style>
<h1 style="font-family: Inter">Invoice {{ number }}</h1>
<img src="{{ gotenberg_asset('img/logo.png') }}">
```

```python
result = await (
    gotenberg.pdf()
    .html()
    .content("invoice.html.j2", {"number": 7})
    .header("header.html.j2", {"company": "Acme"})
    .footer("footer.html.j2", {"company": "Acme"})
    .file_name("invoice-7")
    .generate()
)
await result.process()
```

The extension the bundle registers adds three functions. Each uploads the file beside the page, found
in the application's asset directories, and writes what links the page to it:

| Function | Writes |
|---|---|
| `gotenberg_asset(path)` | the name the file is uploaded under, which the page loads it by |
| `gotenberg_font_face(path, name)` | a `@font-face` rule giving the font the family `name` |
| `gotenberg_font_style_tag(path, name)` | the same rule, in a `<style>` element |

The names a rule holds are CSS-escaped, so neither ends its string or the style element around it.
The functions reach the builder through the template's context, where a builder rendering a page,
a header or a footer puts it: a template rendered any other way cannot call them. A context that
uses the name the builder is given under is refused.

A Markdown page keeps Gotenberg's `toHTML` action out of the engine's syntax:
`{% raw %}{{ toHTML "notes.md" }}{% endraw %}`. Without xtr-jinja, `content()` raises a
`GotenbergRuntimeError`; `content_raw()` and `content_file()` need nothing.

## Versions

The routes and form fields are those of Gotenberg 9.14.0. The server's release is asked once, the
first time a document is made, from `/version`, and kept; `GotenbergConfig(version="9.14.0")`
says it up front, so the server is never asked.

| Server | What happens |
|---|---|
| older than 9.0.0 | refused before anything is sent: `VersionCompatibilityError` |
| 9.0.0 up to 9.14.0 | the request goes ahead, and one warning per release is logged on the `gotenberg` channel: an option introduced after that release is answered with a 400 naming it |
| 9.14.0 or newer | nothing |

There is no gating per option: the floor refuses what cannot work at all and warns about the rest.
`await gotenberg.version()` returns the release as a `Version`, and `await gotenberg.health()` a
`HealthStatus`: `up` is `False` while an engine is down, which is an answer, not a failure.

## Profiler panel

With [xtr-http-kernel](../xtr-http-kernel)'s profiler on, which the web profiler turns on in
development, the bundle registers a `gotenberg` panel and traces every request through the one
client every builder sends with. For each document a profiled request made it shows the builder
class, the route, the form fields and the headers as sent, the status, the file's name, type and
size, the Gotenberg version, the error when there was one, and how long it took. A `Stopwatch`
event of the category `gotenberg.generate` is added to the timeline when one is open. With the
profiler off, nothing is registered.

Credentials are kept out of it. Any field, header or JSON key named like a password, a secret, a
token or an API key shows as `******`, whole values of `cookies`, `extraHttpHeaders` and the sign
`key`, the webhook's extra headers, and the credential written in a URL: its password, or the
whole user part when it has no password, as that may be a token. A file is shown by its name,
never by its content. That holds inside the JSON of `stages` and `downloadFrom` too, and in the
error a failed call shows.

Three limits are worth knowing:

- The `http_client` panel traces the same requests. The Gotenberg client leaves the bodies out of
  it (`trace_content=False`) and names the webhook's URL, its events URL and its extra headers in
  `trace_masked_headers`, so that panel masks all three whole.
- The panel records what the builder sent, as form fields and headers. It does not replay the
  setter calls that made them.
- The `exception` panel is not this package's. It belongs to
  [xtr-http-kernel](../xtr-http-kernel), and is on only where the web profiler is, in development.
  For a route that fails, it shows the frames the error went through with their local variables,
  and among them is the request a builder held: every form field and header it was sending, a
  password, a cookie or a token included, as written. This package does not mask that panel, and
  cannot: keep real credentials out of a development profiler.

## Testing

`xtr_gotenberg.testing` needs no test framework: each check raises `AssertionError`, and the
package never imports it. A `GotenbergClientAsserter` takes the place of the Gotenberg client,
sends nothing, records every request (the route, the headers, the parts of the form as the wire
carries them) and answers each as Gotenberg would.

```python
from pathlib import Path

from xtr_gotenberg import GotenbergPdf
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.testing import GotenbergClientAsserter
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

result = await pdf.html().content_raw("<h1>Hi</h1>").landscape().file_name("invoice").generate()
await result.process()

asserter.assert_endpoint_called("forms/chromium/convert/html")
asserter.assert_form_field_equals("landscape", "true")
asserter.assert_file_part_present("files", "index.html")
asserter.assert_header_equals("Gotenberg-Output-Filename", "invoice")
```

The checks read the last request; `get_calls()` gives every `RecordedCall`, each with its
`endpoint`, `headers` and `RecordedPart` values, for anything else. A mismatch shows a diff of what
was recorded.

To stand in for a builder itself, `mock_file_result(content, file_name, content_type)` makes the
result `generate()` hands back, which reads as one of Gotenberg's does:

```python
from xtr_gotenberg.testing import mock_file_result

result = mock_file_result(b"%PDF-1.7", "invoice.pdf")
print(result.get_file_name(), await result.process())
```

The package's own tests run offline. A live suite runs every builder against a real server and is
left out of a plain `pytest`; see [Development](#development).

## Deviations

What this package leaves out, and what works differently from what a typical Gotenberg client does.

- **Pull processors.** A result is read by the processor, one chunk at a time, instead of a
  processor being handed the whole file or pushed to. The file can be read once.
- **Gotenberg 9 only.** Each PDF operation is a route, a builder and a stage of its own; the
  Gotenberg 8 conversions and PDF-engine routes are not here, nor any deprecated option.
- **No custom builders.** The builder classes are the ones the package ships, and defaults can be
  set only for the options it declares configurable.
- **Typed defaults.** The defaults of a builder are a typed configuration class of its own, not a
  free-form mapping, so a wrong option name or value fails when the configuration is made.
- **No URL generation.** `url()` takes a URL; nothing builds one from a route name. No cookies
  are forwarded from the request being served. There is no listener that turns a returned result
  into a response: the controller calls `to_response()`.
- **No webhook receiver, and no tracing headers.** Only `Gotenberg-Trace` is sent. There are no
  commands and no `/debug` route.
- **No client-side checks of stage order.** Gotenberg answers a list it cannot run with a 400.
- **Read routes return JSON as Gotenberg wrote it**, with no typed models, and there are no OCR or
  ZIP helpers.
- **No streaming of template rendering.** A template is rendered whole, then uploaded.
- **Headers are ASCII.** `file_name()` refuses anything else, because the name travels in an
  HTTP header the client writes in ASCII, and so is any other header holding text outside ASCII,
  a `trace()` id say, when the document is asked for. The JSON of a header, the webhook's extra
  headers, is written escaped. A control character, which would end a header, is refused by
  `file_name()`, `trace()` and `webhook_extra_headers()` as it is given.
- **The version floor warns.** Below the pinned release the request goes ahead with a warning;
  options are not gated by the release that introduced them.
- **Transport is the HTTP client's.** There is no timeout, retry or authentication
  setting of Gotenberg's own: configure the scoped client.
- **Masking.** The `gotenberg` panel masks credentials, including the one a URL carries, and
  shows the webhook URLs with only that part masked. The `http_client` panel masks the webhook's
  URL, events URL and extra headers whole, and keeps no request or response body of a Gotenberg
  call, as the client sets `trace_content=False` on each. The `exception` panel, the HTTP
  kernel's, shows a failing route's local variables unmasked, the request a builder held among
  them.

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes, and, read backwards, what removing
it undoes.

- **Install**: `uv add xtr-gotenberg`; xtr-http-client and xtr-dependency-injection come with
  it. Install [xtr-jinja](../xtr-jinja) beside it to give a page as a template, and
  [xtr-logging](../xtr-logging) for the `gotenberg` channel a dated server is reported to. The
  documents are made by a Gotenberg 9 server:
  `docker run --rm -p 3000:3000 gotenberg/gotenberg:9.14.0` starts one on a development machine.
- **Recipe**: `uv run xtr-recipes recipes:sync` does the *Activate*, *Configure* and
  *Environment* steps below: it lists `GotenbergBundle`, writes
  `<app>/config/packages/gotenberg.py` and adds `GOTENBERG_DSN` to `.env`. There is no ignore
  line to write; it prints the step it cannot make, which is running the server (see
  [xtr-recipes](../xtr-recipes)).
- **Activate**: `GotenbergBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`,
  imported from `xtr_gotenberg.bundle`.
- **Brings along**: the HTTP client bundle, which it sends through. A page is rendered from a
  template while the jinja bundle is active, and the builders report to the `gotenberg` logging
  channel while the logging bundle is.
- **Configure**: `<app>/config/packages/gotenberg.py` holds two `@configure` functions. One
  returns a `GotenbergConfig`: with nothing set, Gotenberg is reached through the scoped HTTP
  client `gotenberg`, the server is asked its version once, assets are read from
  `<project>/assets` and no builder has a default. The other adds that scoped client, with
  `base_uri=env("GOTENBERG_DSN")`, to the `HttpClientConfig` the application already has: a
  transform, so `<app>/config/packages/http_client.py` keeps its own clients. See
  [Configure defaults, webhooks and assets](#configure-defaults-webhooks-and-assets).
- **Environment**: `GOTENBERG_DSN`, the URL of the Gotenberg server, read the first time the
  application asks for Gotenberg; `.env` starts it at `http://localhost:3000`. Without the
  scoped client, the bundle still builds and boots, and asking for Gotenberg fails, naming the
  client and the variable, before anything is sent.
- **Ignore**: nothing; a document goes where its processor writes it.
- **Remove**: drop the `BUNDLES` entry and every call making a document;
  `uv run xtr-recipes recipes:remove xtr-gotenberg` deletes
  `<app>/config/packages/gotenberg.py`, unless you edited it, in which case it is moved aside to
  `gotenberg.py.removed`, and the `GOTENBERG_DSN` block of `.env`. Then `uv remove xtr-gotenberg`.
- **Check**: `debug:bundles` lists `gotenberg` and `http_client` as active.

## Kernel / bundle

List the bundle; the configuration below does the rest. The HTTP client bundle is required, so
listing this one activates it:

```python
# app/config/bundles.py
from xtr_gotenberg.bundle import GotenbergBundle

BUNDLES = {GotenbergBundle: {"all": True}}
```

The bundle builds and boots with no configuration, and does no I/O until a service is requested.
It registers, all as singletons built the first time they are asked for:

| Service | What it is |
|---|---|
| `GotenbergInterface` | what an application asks for, aliased to `Gotenberg` |
| `GotenbergPdfInterface`, `GotenbergScreenshotInterface` | the two facades, aliased to `GotenbergPdf` and `GotenbergScreenshot` |
| `GotenbergClientInterface` | the client every builder sends with, aliased to `GotenbergClient` over the scoped HTTP client |
| `CheckedVersionFetcher` | the server's release, asked once and checked against the floor |
| `WebhookConfigurationRegistryInterface` | the configured webhooks, by name, each read the first time a builder sends to it; each is a `WebhookConfiguration` service of its own, qualified by its name |
| `AssetBaseDirFormatter` | finds an asset in the configured directories |
| `BuilderConfigurator` | sets the configured defaults on each new builder |
| `GotenbergJinjaExtension` | the template functions, while the jinja bundle is active |
| `GotenbergDataCollector`, `TraceableGotenbergClient` | the panel and what feeds it, while profiling is on; the traceable client takes the place of the client under its interface |

The `gotenberg` logging channel is added to the logging configuration while the logging bundle is
active. A service of a peer that is not active, the logger or the template renderer, is handed as
`None` rather than asked for.

### Configure defaults, webhooks and assets

```python
# app/config/packages/gotenberg.py
from xtr_dependency_injection import configure, env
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


@configure
def gotenberg() -> GotenbergConfig:
    return GotenbergConfig(
        version="9.14.0",
        assets_directory=("%kernel.project_dir%/theme", "%kernel.project_dir%/assets"),
        webhooks={
            "billing": WebhookConfig(
                env("BILLING_WEBHOOK_URL"),
                env("BILLING_EVENTS_URL"),
                extra_http_headers={"Authorization": env("BILLING_WEBHOOK_TOKEN")},
            ),
        },
        default_options=DefaultOptionsConfig(
            pdf=PdfDefaultOptionsConfig(
                html=HtmlPdfOptionsConfig(
                    paper_size=PaperSize.A4,
                    print_background=True,
                    fail_on_http_status_codes=(499, 500, 502),
                ),
            ),
            screenshot=ScreenshotDefaultOptionsConfig(url=UrlScreenshotOptionsConfig(width=1280)),
        ),
    )
```

| `GotenbergConfig` field | Default | What it is |
|---|---|---|
| `http_client` | `"gotenberg"` | the scoped HTTP client Gotenberg is reached through, by name; its `base_uri` is the server |
| `version` | `None` | the release the server runs, so it is never asked; `None` asks once |
| `assets_directory` | `("%kernel.project_dir%/assets",)` | where an asset named by a relative path is looked for, first match wins; a relative directory is read from the project directory |
| `webhooks` | none | the `WebhookConfig`s a builder names, each under its name |
| `default_options` | none | what every builder starts from |

`DefaultOptionsConfig` has `pdf`, `screenshot` and `webhook`. The first two hold one options class
per facade method, named after it: `PdfDefaultOptionsConfig.html` is an `HtmlPdfOptionsConfig`,
`ScreenshotDefaultOptionsConfig.url` a `UrlScreenshotOptionsConfig`, and `stamp_pdf` is a
`StampPdfPdfOptionsConfig`. Each field of such a class is the setter of the same name, `None` by
default, which leaves the option to the builder. A setter taking any number of values takes a tuple.

Only a setter that makes a sensible default is configurable: the paper size, the margins, the
wait, the failure rules, the cookies, the header and footer. The content, the files and a stage's
own input are per document and are not. A value is checked when the configuration is made, as the
setter checks it, so a default no builder would take fails there, naming the option. A default
is set before anything else, so the code making the document replaces it.

`DefaultOptionsConfig(webhook="billing")` names a webhook for every builder that takes one, unless
its own defaults name another. That makes every such builder asynchronous: `generate()` on it is
refused, and `generate_async()` is the way.

A `WebhookConfig` takes `success_url`, `events_url`, an optional `method` and `extra_http_headers`.
The URLs are checked as the configuration is made, when both are written in it. A setting read
from the environment is read when it is used: the first time a builder sends to that webhook,
which is when its URLs are checked. A webhook whose variables are unset keeps no other document
from being made, and a request naming it fails before anything is sent, as the container reports
a missing variable. The headers are kept out of the `repr`: they carry the credential the webhook
asks for.

The second function, which the recipe writes, adds the scoped client the server is reached
through:

```python
# app/config/packages/gotenberg.py
from dataclasses import replace

from xtr_dependency_injection import configure, env
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig


@configure
def gotenberg_http_client(config: HttpClientConfig) -> HttpClientConfig:
    return replace(
        config,
        scoped_clients={
            **config.scoped_clients,
            "gotenberg": ScopedClientConfig(base_uri=env("GOTENBERG_DSN")),
        },
    )
```

Timeouts, retries and credentials for Gotenberg go on that client, like any other scoped client of
[xtr-http-client](../xtr-http-client#kernel--bundle).

## Errors

What this library raises derives from `GotenbergError`. Four kinds of error reach you unchanged,
from what raised them:

- The HTTP client's: errors of the transfer itself, such as a `TransportError`; a `DecodingError`
  from `json()` when a read route's answer is not JSON; and an `InvalidArgumentError` when a file
  given by its path is gone by the time the request is sent.
- A `MultipartFile`'s: it refuses, as you make it, content no part can hold, with the HTTP client
  contracts' `InvalidArgumentError`.
- The container's: a service of this package it cannot build is reported as its
  `ServiceResolutionError`, the error as its cause. That is the `GotenbergRuntimeError` of a
  missing scoped client when you ask for Gotenberg, and, when a request names a configured
  webhook, the `MissingEnvironmentVariableError` of a variable it reads left unset, or the
  `WebhookConfigurationError` of a URL read that Gotenberg refuses.
- `xtr_gotenberg.testing`'s checks, which raise `AssertionError`.

A value of a type a signature does not take is the type checker's to catch, and may fail with
Python's own error. A file source is checked as it is given too: anything but a path, a
`MultipartFile` or a `(name, bytes)` pair is an `InvalidBuilderConfigurationError` naming what it
is.

| Error | Raised when |
|---|---|
| `GotenbergError` | the root of all of them |
| `LogicError` | the code driving a builder cannot work: a configuration that cannot be given one value, an empty `http_client` |
| `InvalidNormalizerError` | a builder class declares a form field writer that cannot write it. A `LogicError` |
| `GotenbergRuntimeError` | something only known at run time went wrong: no scoped client, no template renderer, no `base_uri` |
| `ClientError` | Gotenberg answered with a status outside 2xx, or with a file where an acknowledgement was due and the other way round. The message carries Gotenberg's own words |
| `InvalidBuilderConfigurationError` | a value Gotenberg cannot take, or a delivery that cannot work: a bad length, a duplicate file name, a file given as none of the kinds a source is, a path naming no file (a stage's included), a header holding text outside ASCII or a control character, `generate()` with a webhook named |
| `MissingRequiredFieldError` | the route needs what was not given: no file, no page, no URL, no stage for a pipe |
| `JsonEncodingError` | a value sent as JSON cannot be written as JSON |
| `PartRenderingError` | the page, the header or the footer failed to render from its template |
| `ProcessorError` | a processor could not take the file, or the file was read, or its result closed, already |
| `VersionCompatibilityError` | the server is older than 9.0.0, or reports no version |
| `WebhookConfigurationError` | a webhook is not configured, or is missing a URL, or has one that is not valid |

All but the first two derive from `GotenbergRuntimeError`, which is a `RuntimeError` too.
`ClientError` here is this package's own: it is not the HTTP client's 4xx error, and covers every
refusal Gotenberg gives.

## Upgrading

What changes for an application moving to 7.11, and what to do about it:
[UPGRADING](../../UPGRADING.md).

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-gotenberg`; run the commands below from there. The `python-xtr-gotenberg`
repository is a read-only copy, so send issues and pull requests to the monorepo.

```sh
uv sync --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest
```

A plain `pytest` runs offline: the live suite is deselected with `-m "not live"`, even where
`GOTENBERG_URL` is set. To run every builder against a real Gotenberg 9.14.0, start one and ask
for the suite by name:

```sh
docker run -d --rm --name xtr-gotenberg-live -p 3000:3000 gotenberg/gotenberg:9.14.0
GOTENBERG_URL=http://127.0.0.1:3000 uv run pytest -m live tests/live
docker rm -f xtr-gotenberg-live
```

The suite checks the server's release first, then each route with a request that works and one
with a field the route does not know, which Gotenberg refuses with its own message. It also
uploads 32 MiB streamed from an iterable, downloads one unbuffered through `FileProcessor`, and runs
the webhook flow against a receiver started by the test. The only test skipped, with its reason, is
the timestamp route, which needs an RFC 3161 authority the container can reach. The `url()` and
webhook tests reach the test process at `host.docker.internal`; on Linux, start the container with
`--add-host host.docker.internal:host-gateway`.

## License

MIT, see [LICENSE](LICENSE).
