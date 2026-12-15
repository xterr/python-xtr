"""The builder of a route reading PDFs: what it found in each comes back as JSON.

Gotenberg reads a PDF's info, metadata, bookmarks, attachments, form fields or conformance on
routes of their own, ``/forms/pdf/<what>``. Each takes the PDFs as every PDF route does, and
the password opening them; none makes a file, so none takes a stage or a webhook.
"""

from __future__ import annotations

from abc import ABCMeta
from typing import Final, Self, override

from xtr_gotenberg.builder.abstract_json_builder import AbstractJsonBuilder
from xtr_gotenberg.builder.behavior import ArchivesBehavior, DownloadFromBehavior, FilesBehavior

__all__ = ["ReadRouteBuilder"]

_PASSWORD: Final = "password"  # noqa: S105 -- the form field's name, not a secret
_PDF: Final = frozenset({".pdf"})


# Abstract through its metaclass, as the builder it derives from is: each subclass names its
# route.
class ReadRouteBuilder(
    FilesBehavior, ArchivesBehavior, DownloadFromBehavior, AbstractJsonBuilder, metaclass=ABCMeta
):
    """A builder of a route reading the PDFs it is given and answering with what it found.

    The PDFs are given with ``files()``, ``archives()`` or ``download_from()``; an encrypted
    one is opened with :meth:`password`. ``generate()`` hands back what the route found, keyed
    by the name of each PDF — the name it was uploaded or unpacked under.

    That is the name as sent: ``sort_files_by_call()`` sends each file given to ``files()``
    under its name prefixed with its rank, so the answer is keyed by the prefixed names —
    ``000001-report.pdf``, not ``report.pdf``. Left to ``sort_files_by_name()``, the default,
    the names are sent, and come back, as they were given.

    A subclass names its route in ``_endpoint``, and declares the options of its own.
    """

    def password(self, password: str) -> Self:
        """Give the password the encrypted PDFs open with.

        Never configurable: it belongs to the documents read, and a configuration holding it
        would show it wherever it is shown.

        Args:
            password: The user or the owner password.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PASSWORD, password)
        return self

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        """The route reads PDFs only."""
        return _PDF

    @override
    def _validate(self) -> None:
        """Refuse a request giving the route no PDF to read.

        Raises:
            MissingRequiredFieldError: When no PDF is given in any way.
        """
        self._require_files()
