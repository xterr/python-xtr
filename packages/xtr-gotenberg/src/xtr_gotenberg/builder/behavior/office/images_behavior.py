"""How LibreOffice writes the pictures of a document into its PDF."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import ImageResolutionDpi
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["ImagesBehavior"]

_LOWEST_QUALITY: Final = 1
_HIGHEST_QUALITY: Final = 100


class ImagesBehavior(BuilderInterface, ABC):
    """How LibreOffice writes the pictures of a document: their quality and their resolution.

    It lowers their quality as it exports them, which no stage does later: the optimize
    stage is lossless. :meth:`downscale_images_to` shrinks them before LibreOffice reads
    them, which bounds the memory a conversion takes rather than the size of the PDF.
    """

    @configuration_node
    def native_quality(self, quality: int) -> Self:
        """Give the JPEG quality pictures are exported at; higher is sharper and heavier.

        Args:
            quality: From 1 to 100; Gotenberg's own is 90.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``quality`` is outside 1 to 100, which
                Gotenberg refuses.
        """
        if not _LOWEST_QUALITY <= quality <= _HIGHEST_QUALITY:
            raise InvalidBuilderConfigurationError(
                f"The JPEG quality of the pictures goes from 1 to 100, got {quality}"
            )
        self.get_body_bag().set("nativeQuality", quality)
        return self

    @configuration_node
    def native_lossless_image_compression(self, lossless: bool = True) -> Self:
        """Compress the pictures LibreOffice writes again without loss, rather than as JPEG.

        A picture the document holds as JPEG keeps its data: only those written again, such
        as by :meth:`native_reduce_image_resolution`, become lossless.

        Args:
            lossless: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeLosslessImageCompression", lossless)
        return self

    @configuration_node
    def native_reduce_image_resolution(self, reduce: bool = True) -> Self:
        """Lower the resolution of the pictures to :meth:`native_max_image_resolution`.

        Args:
            reduce: Whether it is lowered; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeReduceImageResolution", reduce)
        return self

    @configuration_node
    def native_max_image_resolution(self, resolution: ImageResolutionDpi) -> Self:
        """Give the resolution :meth:`native_reduce_image_resolution` lowers pictures to.

        Args:
            resolution: The resolution, in dots per inch; Gotenberg's own is 300.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeMaxImageResolution", resolution)
        return self

    @configuration_node
    def downscale_images_to(self, pixels: int) -> Self:
        """Shrink the JPEG and PNG pictures of a document before LibreOffice reads them.

        LibreOffice decodes each picture whole, so the memory a conversion needs follows the
        pixels of its pictures, not the size of the file. Each keeps its place, its size and
        its crop on the page. Only Word, Excel, PowerPoint and OpenDocument files are shrunk.

        Args:
            pixels: The longest side a picture keeps, such as 3072; 0 keeps them as they
                are. Gotenberg's own is the server's ``--libreoffice-downscale-images-to``.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``pixels`` is below 0, which Gotenberg
                refuses.
        """
        if pixels < 0:
            raise InvalidBuilderConfigurationError(
                f"The longest side pictures are shrunk to is 0 or more pixels, got {pixels}"
            )
        self.get_body_bag().set("downscaleImagesTo", pixels)
        return self
