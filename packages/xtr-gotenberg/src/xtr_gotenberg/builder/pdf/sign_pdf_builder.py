"""The builder signing each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import SignStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource

__all__ = ["SignPdfBuilder"]


@final
class SignPdfBuilder(StageOptionsBuilder, stage=SignStage):
    """Signs each PDF with a PKCS#12 file, or a PEM certificate and its key.

    Sends to ``forms/pdf/sign``, the options of :class:`~xtr_gotenberg.stage.SignStage`. The
    certificate and the key are uploaded with the PDFs and only read from.

    How the signature reads — its reason, its place, the signer, PAdES, a timestamp — may be
    configured for every PDF. The certificate, its key and its password may not: a
    configuration holding them would show them wherever it is shown.
    """

    def certificate(self, certificate: FileSource) -> Self:
        """Give the PKCS#12 file, or the PEM certificate given with its :meth:`key`.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; the PDFs to work on are sorted around it.

        Args:
            certificate: A path, a :class:`~xtr_http_client_contracts.MultipartFile`, or a
                name with its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the file has no name left once sanitized.
        """
        return self._set_stage_option("certificate", upload(certificate))

    def key(self, key: FileSource) -> Self:
        """Give the PEM private key of a PEM :meth:`certificate`.

        It is uploaded as the certificate is.

        Args:
            key: A path, a :class:`~xtr_http_client_contracts.MultipartFile`, or a name with
                its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the file has no name left once sanitized.
        """
        return self._set_stage_option("key", upload(key))

    def certificate_password(self, password: str) -> Self:
        """Give the password the PKCS#12 file opens with.

        Args:
            password: The password.

        Returns:
            This builder.
        """
        return self._set_stage_option("certificate_password", password)

    @configuration_node
    def reason(self, reason: str) -> Self:
        """Say why the PDF is signed.

        Args:
            reason: Such as ``"Approved"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("reason", reason)

    @configuration_node
    def location(self, location: str) -> Self:
        """Say where the PDF is signed.

        Args:
            location: Such as a city.

        Returns:
            This builder.
        """
        return self._set_stage_option("location", location)

    @configuration_node
    def contact_info(self, contact_info: str) -> Self:
        """Say how to reach the signer.

        Args:
            contact_info: Such as an email address.

        Returns:
            This builder.
        """
        return self._set_stage_option("contact_info", contact_info)

    @configuration_node
    def name(self, name: str) -> Self:
        """Name the signer.

        Args:
            name: The signer's name.

        Returns:
            This builder.
        """
        return self._set_stage_option("name", name)

    @configuration_node
    def pades(self, pades: bool = True) -> Self:
        """Sign as PAdES, the profile European electronic signatures follow.

        Args:
            pades: Whether the signature is a PAdES one.

        Returns:
            This builder.
        """
        return self._set_stage_option("pades", pades)

    @configuration_node
    def timestamp_url(self, url: str) -> Self:
        """Give the RFC 3161 timestamp authority whose timestamp the signature embeds.

        Args:
            url: The authority, an absolute ``http`` or ``https`` URL.

        Returns:
            This builder.
        """
        return self._set_stage_option("timestamp_url", url)
