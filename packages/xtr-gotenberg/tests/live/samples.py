"""The documents the live suite sends, made once per run, by the server under test where it can."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Final, final

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, pkcs12
from cryptography.x509.oid import NameOID

if TYPE_CHECKING:
    from xtr_gotenberg import GotenbergInterface
    from xtr_gotenberg.result import GotenbergFileResult

__all__ = ["MARKDOWN_PAGE", "NOTES", "PAGE", "PASSWORD", "Samples", "make_samples"]

PASSWORD: Final = "live-secret"  # noqa: S105 -- opens the samples, made for this run only
"""Opens the encrypted sample and the signing certificate."""

PAGE: Final = "<html><head><title>Live page</title></head><body><h1>Live page</h1></body></html>"
"""A page printed on one sheet, also served for the URL routes to load."""

MARKDOWN_PAGE: Final = '<html><body>{{ toHTML "notes.md" }}</body></html>'
"""The page laying out ``notes.md``."""

NOTES: Final = b"Notes attached to the live document.\n"
"""What ``attached.pdf`` has attached, as ``notes.txt``."""

_DOCUMENT: Final = (
    "<html><head><title>Live document</title></head><body>"
    '<h1>Hello</h1><p style="page-break-after: always">One</p><h1>Again</h1><p>Two</p>'
    "</body></html>"
)
_FORM: Final = (
    b'<html><body><form><p>Name: <input type="text" name="customer"></p>'
    b'<p><input type="checkbox" name="agree"> Agree</p></form></body></html>'
)
_LOGO: Final = '<html><body style="margin: 0; background: #c00"></body></html>'
_LOGO_SIDE: Final = 64


@final
@dataclass(frozen=True, slots=True)
class Samples:
    """Where each document sent by the live suite is, and the page Gotenberg loads by URL."""

    document: Path
    """``document.pdf``: two pages printed by Chromium, titled, a bookmark per heading."""

    form: Path
    """``form.pdf``: one page holding a text field, ``customer``, and a check box, ``agree``."""

    attached: Path
    """``attached.pdf``: the document with :data:`NOTES` attached as ``notes.txt``."""

    encrypted: Path
    """``encrypted.pdf``: the document, opened with :data:`PASSWORD`."""

    logo: Path
    """``logo.png``: a red square."""

    notes: Path
    """``notes.md``: a Markdown file."""

    letter: Path
    """``letter.txt``: a document LibreOffice converts."""

    certificate: Path
    """``signer.p12``: a self-signed certificate and its key, opened with :data:`PASSWORD`."""

    page_url: str
    """Where the Gotenberg container loads :data:`PAGE` from."""


async def make_samples(gotenberg: GotenbergInterface, directory: Path, page_url: str) -> Samples:
    """Make every sample in ``directory``, asking ``gotenberg`` for those only it can make.

    Each answer is read whole before the next request is sent.
    """
    pdf = gotenberg.pdf()
    document = await _save(
        await pdf.html().content_raw(_DOCUMENT).native_bookmarks().generate(),
        directory / "document.pdf",
    )
    attached = await _save(
        await pdf.attach().files(document).file(("notes.txt", NOTES)).generate(),
        directory / "attached.pdf",
    )
    encrypted = await _save(
        await pdf.encrypt().files(document).user_password(PASSWORD).generate(),
        directory / "encrypted.pdf",
    )
    form_page = _written(directory / "form.html", _FORM)
    form = await _save(await pdf.office().files(form_page).generate(), directory / "form.pdf")
    logo = gotenberg.screenshot().html().content_raw(_LOGO).width(_LOGO_SIDE).height(_LOGO_SIDE)

    return Samples(
        document=document,
        form=form,
        attached=attached,
        encrypted=encrypted,
        logo=await _save(await logo.clip().generate(), directory / "logo.png"),
        notes=_written(directory / "notes.md", b"# Live notes\n\nWritten in *Markdown*.\n"),
        letter=_written(directory / "letter.txt", b"Dear reader,\n\nLibreOffice converts me.\n"),
        certificate=_written(directory / "signer.p12", _pkcs12()),
        page_url=page_url,
    )


async def _save(result: GotenbergFileResult, path: Path) -> Path:
    """Write the file ``result`` holds at ``path``, and return ``path``."""
    return _written(path, b"".join([chunk async for chunk in result.chunks()]))


def _written(path: Path, content: bytes) -> Path:
    """Write ``content`` at ``path``, and return ``path``."""
    _ = path.write_bytes(content)
    return path


def _pkcs12() -> bytes:
    """Return a self-signed certificate and its key, opened with :data:`PASSWORD`."""
    key = ec.generate_private_key(ec.SECP256R1())
    signer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "xtr-gotenberg live suite")])
    certificate = (
        x509.CertificateBuilder()
        .subject_name(signer)
        .issuer_name(signer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        # A fixed window around any day the suite runs on: no clock is read to make it.
        .not_valid_before(datetime.datetime(2000, 1, 1, tzinfo=datetime.UTC))
        .not_valid_after(datetime.datetime(2100, 1, 1, tzinfo=datetime.UTC))
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(
        b"signer", key, certificate, None, BestAvailableEncryption(PASSWORD.encode())
    )
