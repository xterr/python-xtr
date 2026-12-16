# Builders: every method

Generated from the code. Behaviours come first: each is a group of setters several
builders share. A builder then lists its route, the setters its own class adds, and
the behaviours it mixes in. Every setter returns the builder.

Every builder of a route making a file also has `file_name(name, disposition=Disposition.INLINE)`,
`processor(processor)`, `trace(correlation_id)`, `generate()` and `generate_async()`;
every builder of a read route has `trace(correlation_id)` and `generate()`.

## Behaviours

### ArchivesBehavior

- `archives(*sources: FileSource)`: Give the archives to unpack, in place of any given before.

### AssetBehavior

- `assets(*paths: str | os.PathLike[str])`: Give the assets the page loads, in place of any given before.
- `add_asset(path: str | os.PathLike[str])`: Add an asset the page loads to those given before; one given already is kept once.

### ContentBehavior

- `content(template: str, context: Mapping[str, object] | None = None)`: Give the page as a template, rendered when the document is asked for.
- `content_raw(html: str)`: Give the page as HTML.
- `content_file(path: str | os.PathLike[str])`: Give the page as an HTML file, uploaded as `index.html` whatever its name.

### CookieBehavior

- `cookies(*cookies: Cookie)`: Give the cookies to set, in place of any given before.

### CustomHttpHeadersBehavior

- `extra_http_headers(headers: Mapping[str, str])`: Give the headers Chromium adds to the page's requests, in place of any given before.
- `user_agent(user_agent: str)`: Give the `User-Agent` Chromium sends in place of its own.

### DownloadFromBehavior

- `download_from(*downloads: DownloadFrom)`: Give the files Gotenberg downloads, in place of any given before.

### EmulatedMediaFeaturesBehavior

- `emulated_media_features(features: Mapping[str, str])`: Give the media features the page sees, in place of any given before.

### EmulatedMediaTypeBehavior

- `emulated_media_type(media_type: EmulatedMediaType)`: Give the media type the page sees.

### ExportBehavior

- `export_form_fields(export: bool = True)`: Export form fields as fields a reader fills in, rather than their values only.
- `allow_duplicate_field_names(allow: bool = True)`: Let several form fields share a name.
- `native_bookmarks(export: bool = True)`: Export the bookmarks LibreOffice builds from the document's headings.
- `export_bookmarks_to_pdf_destination(export: bool = True)`: Export the document's own bookmarks as named destinations links can point to.
- `export_placeholders(export: bool = True)`: Show the markings of placeholder fields; the placeholders exported do nothing.
- `export_notes(export: bool = True)`: Export the comments as PDF annotations.
- `export_notes_in_margin(export: bool = True)`: Print the comments in the margin of the page.
- `export_notes_pages(export: bool = True)`: Add the notes pages of a presentation.
- `export_only_notes_pages(export: bool = True)`: Export the notes pages of a presentation only, with `export_notes_pages`.
- `export_hidden_slides(export: bool = True)`: Export the slides a presentation hides from its slide show.
- `use_transition_effects(use: bool = True)`: Export the transitions between the slides of a presentation.
- `convert_ooo_target_to_pdf_target(convert: bool = True)`: Point links to OpenDocument files at the PDFs of the same name.
- `export_links_relative_fsys(export: bool = True)`: Export `file://` links relative to the document.
- `add_original_document_as_stream(add: bool = True)`: Embed the document in its PDF, for archiving.

### FailOnBehavior

- `fail_on_http_status_codes(*status_codes: int)`: Give the statuses of the page itself that fail the request, in place of any before.
- `fail_on_resource_http_status_codes(*status_codes: int)`: Give the statuses of the resources the page loads that fail the request.
- `ignore_resource_http_status_domains(*domains: str)`: Give the domains whose resources' statuses never fail the request.
- `fail_on_resource_loading_failed(fail: bool = True)`: Say whether a resource the network fails to load fails the request.
- `ignore_resource_loading_failed_domains(*domains: str)`: Give the domains whose resources failing to load never fail the request.
- `fail_on_console_exceptions(fail: bool = True)`: Say whether a JavaScript exception the page throws fails the request.
- `fail_on_console_message_types(*message_types: ConsoleMessageType)`: Give the kinds of console message that fail the request when the page writes one.

### FilesBehavior

- `files(*sources: FileSource)`: Give the files to work on, in place of any given before.
- `file_order(order: FileOrder)`: Say whether the files are worked on by name, or in the order they were given.
- `sort_files_by_name()`: Have the files worked on in the order of their names, as Gotenberg sorts them.
- `sort_files_by_call()`: Have the files worked on in the order they were given to `files`.

### HeaderFooterBehavior

- `header(template: str, context: Mapping[str, object] | None = None)`: Give the header as a template, rendered when the document is asked for.
- `header_raw(html: str)`: Give the header as HTML; empty, no header is sent.
- `header_file(path: str | os.PathLike[str])`: Give the header as an HTML file, found now, read only as the request goes out.
- `footer(template: str, context: Mapping[str, object] | None = None)`: Give the footer as a template, rendered when the document is asked for.
- `footer_raw(html: str)`: Give the footer as HTML; empty, no footer is sent.
- `footer_file(path: str | os.PathLike[str])`: Give the footer as an HTML file, found now, read only as the request goes out.

### ImagesBehavior

- `native_quality(quality: int)`: Give the JPEG quality pictures are exported at; higher is sharper and heavier.
- `native_lossless_image_compression(lossless: bool = True)`: Compress the pictures LibreOffice writes again without loss, rather than as JPEG.
- `native_reduce_image_resolution(reduce: bool = True)`: Lower the resolution of the pictures to `native_max_image_resolution`.
- `native_max_image_resolution(resolution: ImageResolutionDpi)`: Give the resolution `native_reduce_image_resolution` lowers pictures to.
- `downscale_images_to(pixels: int)`: Shrink the JPEG and PNG pictures of a document before LibreOffice reads them.

### MarkdownFilesBehavior

- `files(*paths: str | os.PathLike[str])`: Give the Markdown files the page holds, in place of any given before.

### NativePdfFormatsBehavior

- `native_pdfa(pdfa: NativePdfa)`: Export each document as PDF/A, for archiving.
- `native_pdfua(pdfua: NativePdfua = <NativePdfua.PDF_UA_1: PDF/UA-1>)`: Export each document as PDF/UA, an accessible PDF.
- `native_tagged_pdf(tagged: bool = True)`: Export a tagged PDF, whose structure screen readers follow, without claiming PDF/UA.

### NativeWatermarkBehavior

- `native_watermark_text(text: str)`: Draw a text across every page.
- `native_watermark_color(color: str)`: Give the color of the text drawn across every page.
- `native_watermark_font_size(size: int)`: Give the size of the text drawn across every page, rather than spanning the page.
- `native_watermark_rotation(degrees: float)`: Turn the text drawn across every page.
- `native_watermark_font(font: str)`: Give the font of the text drawn across every page.
- `native_tiled_watermark_text(text: str)`: Repeat a text across every page, in a grid.

### PagePropertiesBehavior

- `password(password: str)`: Give the password a protected document opens with.
- `locale(locale: str)`: Write the dates, numbers and currencies that follow the reader's locale in this one.
- `landscape(landscape: bool = True)`: Turn the pages sideways.
- `paper_size(size: PaperSize)`: Export every page on a standard paper size, in place of the document's own.
- `paper_width(width: str | float)`: Give the width of the paper, overriding that of `paper_size`.
- `paper_height(height: str | float)`: Give the height of the paper, overriding that of `paper_size`.
- `native_pages(pages: str)`: Export only some pages of each document.
- `single_page(single_page: bool = True)`: Put each sheet of a spreadsheet on one page, whatever its paper and print ranges.
- `skip_empty_pages(skip: bool = True)`: Drop the blank pages a text document inserts on its own.
- `update_indexes(update: bool = True)`: Update the tables of contents and the other indexes before the export.
- `show_tracked_changes(show: bool = True)`: Show the tracked changes marked up, rather than as if every change were accepted.
- `fail_on_missing_fonts(fail: bool = True)`: Have Gotenberg refuse a document using fonts the server lacks.

### PdfPagePropertiesBehavior

- `paper_size(size: PaperSize)`: Print on a standard paper size, sent by its name.
- `paper_width(width: str | float)`: Give the width of the paper, overriding that of `paper_size`.
- `paper_height(height: str | float)`: Give the height of the paper, overriding that of `paper_size`.
- `margin_top(margin: str | float)`: Give the top margin, which the header is printed in.
- `margin_bottom(margin: str | float)`: Give the bottom margin, which the footer is printed in.
- `margin_left(margin: str | float)`: Give the left margin.
- `margin_right(margin: str | float)`: Give the right margin.
- `margins(top: str | float, right: str | float, bottom: str | float, left: str | float)`: Give the four margins at once, in the order a CSS `margin` gives them.
- `landscape(landscape: bool = True)`: Turn the paper sideways; Gotenberg's own is `False`.
- `prefer_css_page_size(prefer: bool = True)`: Print on the size the page's CSS `@page` rule sets, over the paper size given.
- `scale(scale: float)`: Scale the rendering of the page; Gotenberg's own is `1`.
- `print_background(print_background: bool = True)`: Print the background the page sets on `html` and `body`; off by default.
- `omit_background(omit: bool = True)`: Drop the white background a page has by default, for a transparent PDF.
- `single_page(single_page: bool = True)`: Print the whole page on one page, as tall as its content.
- `native_pages(pages: str)`: Print only some pages.
- `native_bookmarks(native_bookmarks: bool = True)`: Build the PDF's bookmarks from the page's headings, tagging the PDF too.
- `native_tagged_pdf(native_tagged_pdf: bool = True)`: Write a tagged PDF, whose structure a screen reader follows.

### PerformanceModeBehavior

- `skip_network_idle_event(skip: bool = True)`: Say whether to render without waiting for the network to go idle.
- `skip_network_almost_idle_event(skip: bool = True)`: Say whether to render without waiting for the network to go almost idle.

### ScreenshotPagePropertiesBehavior

- `width(width: int)`: Give the width of the window the page is laid out in.
- `height(height: int)`: Give the height of the window the page is laid out in.
- `clip(clip: bool = True)`: Say whether to capture the window alone, rather than the whole page.
- `selector(selector: str)`: Give the element to capture alone, cutting the image to its box.
- `format(image_format: ScreenshotFormat)`: Give the format of the image.
- `quality(quality: int)`: Give the compression quality of a JPEG image; higher is sharper and heavier.
- `omit_background(omit: bool = True)`: Say whether to leave out the white background a page has by default.
- `optimize_for_speed(optimize: bool = True)`: Say whether to encode the image fast, rather than small.
- `device_scale_factor(factor: float)`: Give how many image pixels each CSS pixel takes: 2 for a sharp, retina image.

### StagesBehavior

- `stages(*stages: StageInterface)`: Give the stages to run, in order, in place of any given before.

### ViewerPreferencesBehavior

- `initial_view(view: InitialView)`: Say which side panel a reader opens beside the document.
- `initial_page(page: int)`: Say which page a reader opens the document at.
- `magnification(magnification: Magnification)`: Say how a reader fits the page to its window.
- `zoom(zoom: int)`: Give the zoom a reader opens the document at, with `magnification(ZOOM)` only.
- `page_layout(layout: PageLayout)`: Say how a reader lays the pages out.
- `open_bookmark_levels(levels: int)`: Say how many levels of bookmarks a reader opens unfolded.
- `resize_window_to_initial_page(resize: bool = True)`: Have a reader size its window to the first page it shows.
- `center_window(center: bool = True)`: Have a reader center its window on the screen.
- `open_in_full_screen_mode(full_screen: bool = True)`: Have a reader open the document full screen.
- `display_pdf_document_title(display: bool = True)`: Have a reader title its window with the document's title, rather than file name.
- `hide_viewer_menubar(hide: bool = True)`: Have a reader hide its menu bar.
- `hide_viewer_toolbar(hide: bool = True)`: Have a reader hide its toolbar.
- `hide_viewer_window_controls(hide: bool = True)`: Have a reader hide the controls of its window.

### WaitBeforeRenderingBehavior

- `wait_delay(delay: str)`: Give how long to wait once the page loaded.
- `wait_for_expression(expression: str)`: Give a JavaScript expression to wait for, until it returns true.
- `wait_for_selector(selector: str)`: Give a CSS selector to wait for, until an element it matches is visible.
- `wait_for_window_status(status: str)`: Give the value to wait for `window.status` to equal.

### WebhookBehavior

- `webhook_url(success_url: str, events_url: str, method: HttpMethod | None = None)`: Name the webhook by its URLs.
- `webhook_extra_headers(headers: Mapping[str, str])`: Give the headers Gotenberg adds to both its webhook requests, in place of any before.
- `webhook_configuration(name: str)`: Name a webhook the application configured, in place of the whole webhook before.

## Builders

### `pdf().html()`

HtmlPdfBuilder sends to `forms/chromium/convert/html`.

- Mixes in: ContentBehavior, HeaderFooterBehavior, AssetBehavior, CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, PdfPagePropertiesBehavior, StagesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().url()`

UrlPdfBuilder sends to `forms/chromium/convert/url`.

- `url(url: str)`: Give the URL of the page to print, in place of any given before.
- Mixes in: HeaderFooterBehavior, AssetBehavior, CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, PdfPagePropertiesBehavior, StagesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().markdown()`

MarkdownPdfBuilder sends to `forms/chromium/convert/markdown`.

- Mixes in: ContentBehavior, MarkdownFilesBehavior, HeaderFooterBehavior, AssetBehavior, CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, PdfPagePropertiesBehavior, StagesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().office()`

OfficePdfBuilder sends to `forms/libreoffice/convert`.

- Mixes in: FilesBehavior, StagesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior, PagePropertiesBehavior, ExportBehavior, ImagesBehavior, NativeWatermarkBehavior, NativePdfFormatsBehavior, ViewerPreferencesBehavior

### `pdf().merge()`

MergePdfBuilder sends to `forms/pdf/merge`.

- `file_bookmarks(bookmarks: FileBookmarks)`: Add a bookmark leading to each PDF's first page, its own outline nested under it.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be merged: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().split()`

SplitPdfBuilder sends to `forms/pdf/split`.

- `every(pages: int)`: Split in chunks of `pages` pages; the last one holds what is left.
- `ranges(*ranges: str)`: Make one PDF of each range of pages, in place of any ranges given before.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be split: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().select()`

SelectPdfBuilder sends to `forms/pdf/select`.

- `pages(pages: str)`: Say which pages to keep, in which order.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be cut: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().delete()`

DeletePdfBuilder sends to `forms/pdf/delete`.

- `pages(pages: str)`: Say which pages to remove.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be cut: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().insert()`

InsertPdfBuilder sends to `forms/pdf/insert`.

- `source(source: FileSource)`: Give the PDF whose pages are inserted.
- `at(page: int)`: Say which page the insertion follows.
- `source_pages(pages: str)`: Say which pages of the source to insert; every one by default.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be extended: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().compose()`

ComposePdfBuilder sends to `forms/pdf/compose`.

- `placements(*placements: Placement)`: Say where each page drawn goes, in place of any placements given before.
- `paper_size(size: PaperSize)`: Size the new pages by a standard name.
- `paper_width(width: str)`: Set the width of the new pages, over that of `paper_size`.
- `paper_height(height: str)`: Set the height of the new pages, over that of `paper_size`.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be composed: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().rotate()`

RotatePdfBuilder sends to `forms/pdf/rotate`.

- `angle(angle: int)`: Say how far to turn the pages.
- `pages(pages: str)`: Say which pages to turn; every page by default.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().stamp_text()`

StampTextPdfBuilder sends to `forms/pdf/stamp-text`.

- `text(text: str)`: Give the text to stamp.
- `pages(pages: str)`: Say which pages to stamp; every page by default.
- `x(x: float)`: Place the text across the page.
- `y(y: float)`: Place the text up the page.
- `position(position: StampPosition)`: Place the text against the page, with `x` and `y` as offsets.
- `font_size(size: float)`: Size the text; 12 points by default.
- `font(font: StandardFont)`: Write the text in one of the standard fonts; Helvetica by default.
- `color(color: str)`: Color the text; black by default.
- `opacity(opacity: float)`: Let the page show through the text; opaque by default.
- `rotation(degrees: float)`: Turn the text.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().stamp_image()`

StampImagePdfBuilder sends to `forms/pdf/stamp-image`.

- `image(image: FileSource)`: Give the image to stamp.
- `pages(pages: str)`: Say which pages to stamp; every page by default.
- `x(x: float)`: Place the image across the page.
- `y(y: float)`: Place the image up the page.
- `position(position: StampPosition)`: Place the image against the page, with `x` and `y` as offsets.
- `width(width: float)`: Set the width the image is drawn at.
- `height(height: float)`: Set the height the image is drawn at.
- `opacity(opacity: float)`: Let the page show through the image; opaque by default.
- `rotation(degrees: float)`: Turn the image.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().stamp_pdf()`

StampPdfPdfBuilder sends to `forms/pdf/stamp-pdf`.

- `source(source: FileSource)`: Give the PDF holding the stamp.
- `source_page(page: int)`: Say which page of the source to stamp; the first by default.
- `pages(pages: str)`: Say which pages to stamp; every page by default.
- `x(x: float)`: Place the stamp across the page.
- `y(y: float)`: Place the stamp up the page.
- `position(position: StampPosition)`: Place the stamp against the page, with `x` and `y` as offsets.
- `scale(scale: float)`: Size the stamp against its own page; 1 by default.
- `opacity(opacity: float)`: Let the page show through the stamp; opaque by default.
- `rotation(degrees: float)`: Turn the stamp.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().set_metadata()`

SetMetadataPdfBuilder sends to `forms/pdf/set-metadata`.

- `title(title: str)`: Give the title a reader shows in place of the file name.
- `author(author: str)`: Give the person or the organisation the document is by.
- `subject(subject: str)`: Say what the document is about.
- `keywords(keywords: str)`: Give the words the document is searched by.
- `creator(creator: str)`: Name the application the document was written in.
- `producer(producer: str)`: Name the application that made the PDF.
- `creation_date(date: str)`: Say when the document was made.
- `mod_date(date: str)`: Say when the document was last changed.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().clear_metadata()`

ClearMetadataPdfBuilder sends to `forms/pdf/clear-metadata`.

- `drop_signatures(drop: bool = True)`: Let a signed PDF be cleared: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().set_bookmarks()`

SetBookmarksPdfBuilder sends to `forms/pdf/set-bookmarks`.

- `bookmarks(*bookmarks: Bookmark)`: Give the new outline, in place of any bookmarks given before.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().set_form()`

SetFormPdfBuilder sends to `forms/pdf/set-form`.

- `fields(fields: Mapping[str, str | tuple[str, ...]])`: Give the value of each field to fill, in place of any fields given before.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().flatten_form()`

FlattenFormPdfBuilder sends to `forms/pdf/flatten-form`.

- `drop_signatures(drop: bool = True)`: Let a signed PDF be flattened: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().flatten_transparency()`

FlattenTransparencyPdfBuilder sends to `forms/pdf/flatten-transparency`.

- `drop_signatures(drop: bool = True)`: Let a signed PDF be flattened: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().convert_colors()`

ConvertColorsPdfBuilder sends to `forms/pdf/convert-colors`.

- `target(target: ColorTarget)`: Say which color space to convert to.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be converted: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().redact()`

RedactPdfBuilder sends to `forms/pdf/redact`.

- `regions(*regions: RedactionRegion)`: Say which rectangles to redact, in place of any regions given before.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be redacted: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().autotag()`

AutotagPdfBuilder sends to `forms/pdf/autotag`.

- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().attach()`

AttachPdfBuilder sends to `forms/pdf/attach`.

- `file(source: FileSource)`: Give the file to embed.
- `name(name: str)`: Give the name the PDF lists the file under; the upload's name by default.
- `mime_type(mime_type: str)`: Say what kind of file it is.
- `relationship(relationship: AttachmentRelationship)`: Make the file a PDF/A-3 associated file, related to the document this way.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().detach()`

DetachPdfBuilder sends to `forms/pdf/detach`.

- `name(name: str)`: Name the embedded file to remove.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().optimize()`

OptimizePdfBuilder sends to `forms/pdf/optimize`.

- `object_streams(pack: bool = True)`: Say whether the PDF's objects are packed into compressed streams.
- `dedup(dedup: bool = True)`: Say whether objects found more than once are kept once.
- `recompress_images(recompress: bool = True)`: Say whether images are compressed again.
- `compress_streams(compress: bool = True)`: Say whether the content streams left uncompressed are compressed.
- `subset_fonts(subset: bool = True)`: Say whether only the glyphs the PDF uses are kept of each embedded font.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be optimized: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().encrypt()`

EncryptPdfBuilder sends to `forms/pdf/encrypt`.

- `user_password(password: str)`: Give the password needed to open the PDF.
- `owner_password(password: str)`: Give the password needed to do what the permissions deny.
- `algorithm(algorithm: EncryptionAlgorithm)`: Say which cipher encrypts the PDF; AES-256 by default.
- `permissions(permissions: EncryptionPermissions)`: Say what a reader without the owner password may do; everything by default.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be encrypted: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().decrypt()`

DecryptPdfBuilder sends to `forms/pdf/decrypt`.

- `password(password: str)`: Give the password the PDFs open with.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be decrypted: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().remediate()`

RemediatePdfBuilder sends to `forms/pdf/remediate`.

- `profile(*profiles: RemediationProfile)`: Say which profile each PDF is repaired to conform to.
- `language(language: str)`: Say which language the text is in; English by default.
- `aggressive(aggressive: bool = True)`: Allow the fixes that may change how pages look.
- `figure_alt_text(text: str)`: Give the alternate text each figure lacking one is given.
- `xml(xml: FileSource)`: Give the Factur-X invoice XML to embed; without it, the PDF's own is repaired.
- `level(level: FacturXLevel)`: Say which Factur-X level the XML is written at; needed with `xml`.
- `document_type(document_type: str)`: Say which kind of Factur-X document the XML is; `"INVOICE"` by default.
- `drop_signatures(drop: bool = True)`: Let a signed PDF be repaired: no signature survives a new file, so each is dropped.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().sign()`

SignPdfBuilder sends to `forms/pdf/sign`.

- `certificate(certificate: FileSource)`: Give the PKCS#12 file, or the PEM certificate given with its `key`.
- `key(key: FileSource)`: Give the PEM private key of a PEM `certificate`.
- `certificate_password(password: str)`: Give the password the PKCS#12 file opens with.
- `reason(reason: str)`: Say why the PDF is signed.
- `location(location: str)`: Say where the PDF is signed.
- `contact_info(contact_info: str)`: Say how to reach the signer.
- `name(name: str)`: Name the signer.
- `pades(pades: bool = True)`: Sign as PAdES, the profile European electronic signatures follow.
- `timestamp_url(url: str)`: Give the RFC 3161 timestamp authority whose timestamp the signature embeds.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().timestamp()`

TimestampPdfBuilder sends to `forms/pdf/timestamp`.

- `timestamp_url(url: str)`: Give the authority Gotenberg asks for the timestamp.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().render()`

RenderPdfBuilder sends to `forms/pdf/render`.

- `pages(pages: str)`: Say which pages to draw; every page by default.
- `dpi(dpi: int)`: Set the resolution of the images; 150 by default.
- `format(image_format: RenderFormat)`: Choose the image format; PNG by default.
- `quality(quality: int)`: Set the quality of JPEG images; 100 by default.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().extract_attachments()`

ExtractAttachmentsPdfBuilder sends to `forms/pdf/extract-attachments`.

- `name(name: str)`: Name the one embedded file to write out; every one by default.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().extract_text()`

ExtractTextPdfBuilder sends to `forms/pdf/extract-text`.

- `pages(pages: str)`: Say which pages to read; every page by default.
- `format(text_format: ExtractTextFormat)`: Choose the format of the text; plain text by default.
- `invisible(include: bool = True)`: Add the text a searchable scan carries under its image.
- `artifacts(include: bool = True)`: Add the headers, footers and page numbers.
- `annotations(include: bool = True)`: Add the text annotations show.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().pipe()`

PipePdfBuilder sends to `forms/pdf/pipe`.

- Mixes in: FilesBehavior, StagesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior

### `pdf().info()`

InfoPdfBuilder sends to `forms/pdf/info`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `pdf().read_metadata()`

ReadMetadataPdfBuilder sends to `forms/pdf/metadata`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `pdf().read_bookmarks()`

ReadBookmarksPdfBuilder sends to `forms/pdf/bookmarks`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `pdf().list_attachments()`

ListAttachmentsPdfBuilder sends to `forms/pdf/attachments`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `pdf().read_form()`

ReadFormPdfBuilder sends to `forms/pdf/form`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- `pages(pages: str)`: Read the fields of these pages only; every page by default.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `pdf().validate()`

ValidatePdfBuilder sends to `forms/pdf/validate`.

- `password(password: str)`: Give the password the encrypted PDFs open with.
- `profile(*profiles: RemediationProfile)`: Say which profile each PDF is checked against; the route needs one.
- Mixes in: FilesBehavior, ArchivesBehavior, DownloadFromBehavior

### `screenshot().html()`

HtmlScreenshotBuilder sends to `forms/chromium/screenshot/html`.

- Mixes in: ContentBehavior, AssetBehavior, CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, ScreenshotPagePropertiesBehavior, DownloadFromBehavior, WebhookBehavior

### `screenshot().url()`

UrlScreenshotBuilder sends to `forms/chromium/screenshot/url`.

- `url(url: str)`: Give the page to capture, in place of any given before.
- Mixes in: CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, ScreenshotPagePropertiesBehavior, DownloadFromBehavior, WebhookBehavior

### `screenshot().markdown()`

MarkdownScreenshotBuilder sends to `forms/chromium/screenshot/markdown`.

- Mixes in: ContentBehavior, MarkdownFilesBehavior, AssetBehavior, CookieBehavior, CustomHttpHeadersBehavior, EmulatedMediaTypeBehavior, EmulatedMediaFeaturesBehavior, FailOnBehavior, PerformanceModeBehavior, WaitBeforeRenderingBehavior, ScreenshotPagePropertiesBehavior, DownloadFromBehavior, WebhookBehavior

