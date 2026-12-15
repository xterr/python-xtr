# Stages: every class

Generated from the code. A stage is a frozen dataclass; an option left out takes
Gotenberg's default. `files()` gives the files it reads, which the request uploads.

- `AttachStage(file, name=..., mime_type=..., relationship=...)`: Embed an uploaded file in each PDF: the data of an invoice, the source of a report.
- `AutotagStage()`: Infer a structure tree for each untagged PDF, so assistive technology can read it.
- `ClearMetadataStage(drop_signatures=...)`: Remove the metadata of each PDF: every document information entry and its XMP packet.
- `ComposeStage(placements, paper_size=..., paper_width=..., paper_height=..., drop_signatures=...)`: Draw pages of the PDFs on new pages of a chosen size, and make one PDF of them.
- `ConvertColorsStage(target, drop_signatures=...)`: Convert every color of each PDF to one color space, as a printer or an archive wants.
- `DecryptStage(password=..., drop_signatures=...)`: Open each encrypted PDF with its password and remove the encryption.
- `DeleteStage(pages, drop_signatures=...)`: Remove the given pages from each PDF.
- `DetachStage(name)`: Remove a file embedded in each PDF.
- `EncryptStage(user_password=..., owner_password=..., algorithm=..., permissions=..., drop_signatures=...)`: Encrypt each PDF, protecting it with a user password, an owner password, or both.
- `ExtractAttachmentsStage(name=...)`: Write out the files embedded in each PDF, added to what the request answers with.
- `ExtractTextStage(pages=..., format=..., invisible=..., artifacts=..., annotations=...)`: Write out the text each PDF shows, added to what the request answers with.
- `FlattenFormStage(drop_signatures=...)`: Burn the form fields of each PDF into its pages, where they can no longer be edited.
- `FlattenTransparencyStage(drop_signatures=...)`: Replace the transparent content of each PDF with opaque content that looks the same.
- `InsertStage(source, at=..., source_pages=..., drop_signatures=...)`: Insert the pages of an uploaded PDF: a cover, an annex: into each PDF.
- `MergeStage(file_bookmarks=..., drop_signatures=...)`: Merge the PDFs into one, in the order Gotenberg sorts their file names in.
- `OptimizeStage(object_streams=..., dedup=..., recompress_images=..., compress_streams=..., subset_fonts=..., drop_signatures=...)`: Shrink each PDF. Every step runs unless turned off with `False`.
- `RedactStage(regions, drop_signatures=...)`: Remove the content under regions of the pages of each PDF, not merely cover it.
- `RemediateStage(profile, language=..., aggressive=..., figure_alt_text=..., xml=..., level=..., document_type=..., drop_signatures=...)`: Repair each PDF to a conformance profile: PDF/A, PDF/UA, or a Factur-X invoice.
- `RenderStage(pages=..., dpi=..., format=..., quality=...)`: Draw pages of each PDF as images, added to what the request answers with.
- `RotateStage(angle, pages=...)`: Turn pages of each PDF by quarter turns.
- `SelectStage(pages, drop_signatures=...)`: Keep the given pages of each PDF, in the order given, and drop the others.
- `SetBookmarksStage(bookmarks)`: Replace the outline of each PDF: the bookmarks a reader lists beside the pages.
- `SetFormStage(fields)`: Fill form fields of each PDF, keyed by their fully qualified names.
- `SetMetadataStage(title=..., author=..., subject=..., keywords=..., creator=..., producer=..., creation_date=..., mod_date=...)`: Write the document information of each PDF: its title, author and dates.
- `SignStage(certificate, key=..., certificate_password=..., reason=..., location=..., contact_info=..., name=..., pades=..., timestamp_url=...)`: Sign each PDF with an uploaded PKCS#12 file, or a PEM certificate and its key.
- `SplitStage(every=..., ranges=..., drop_signatures=...)`: Split each PDF into several, which come back in a ZIP archive.
- `StampImageStage(image, pages=..., x=..., y=..., position=..., width=..., height=..., opacity=..., rotation=...)`: Stamp an uploaded PNG or JPEG image: a logo, a seal: over pages of each PDF.
- `StampPdfStage(source, source_page=..., pages=..., x=..., y=..., position=..., scale=..., opacity=..., rotation=...)`: Stamp a page of an uploaded PDF: a letterhead, a vector logo: over pages of each PDF.
- `StampTextStage(text, pages=..., x=..., y=..., position=..., font_size=..., font=..., color=..., opacity=..., rotation=...)`: Stamp a line of text: `DRAFT`, a reference: over pages of each PDF.
- `TimestampStage(timestamp_url)`: Add a document timestamp from an RFC 3161 authority to each PDF.
