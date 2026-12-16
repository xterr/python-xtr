"""The builder stamping an image over the pages of each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.stage import StampImageStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource

__all__ = ["StampImagePdfBuilder"]


@final
class StampImagePdfBuilder(StageOptionsBuilder, stage=StampImageStage):
    """Stamps a PNG or JPEG image — a logo, a seal — over pages of each PDF.

    Sends to ``forms/pdf/stamp-image``, the options of
    :class:`~xtr_gotenberg.stage.StampImageStage`. The image given to :meth:`image` is
    uploaded with the PDFs, and only read from. How big and where the image goes are
    configuration nodes; the image and the pages are the document's own. Coordinates and
    sizes are in points from the bottom-left corner of the page, or offsets from
    :meth:`position` when it is given.
    """

    def image(self, image: FileSource) -> Self:
        """Give the image to stamp.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; Gotenberg tells its type by its extension.

        Args:
            image: A ``.png``, ``.jpg`` or ``.jpeg`` file, as a path, a
                :class:`~xtr_http_client_contracts.MultipartFile`, or a name with its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the image has no name left once sanitized.
        """
        return self._set_stage_option("image", upload(image))

    def pages(self, pages: str) -> Self:
        """Say which pages to stamp; every page by default.

        Args:
            pages: Such as ``"1"`` or ``"1-3"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

    @configuration_node
    def x(self, x: float) -> Self:
        """Place the image across the page.

        Args:
            x: In points from the left edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("x", x)

    @configuration_node
    def y(self, y: float) -> Self:
        """Place the image up the page.

        Args:
            y: In points from the bottom edge, or an offset from :meth:`position`.

        Returns:
            This builder.
        """
        return self._set_stage_option("y", y)

    @configuration_node
    def position(self, position: StampPosition) -> Self:
        """Place the image against the page, with :meth:`x` and :meth:`y` as offsets.

        Args:
            position: Such as :attr:`StampPosition.BOTTOM_RIGHT`.

        Returns:
            This builder.
        """
        return self._set_stage_option("position", position)

    @configuration_node
    def width(self, width: float) -> Self:
        """Set the width the image is drawn at.

        Args:
            width: In points.

        Returns:
            This builder.
        """
        return self._set_stage_option("width", width)

    @configuration_node
    def height(self, height: float) -> Self:
        """Set the height the image is drawn at.

        Args:
            height: In points.

        Returns:
            This builder.
        """
        return self._set_stage_option("height", height)

    @configuration_node
    def opacity(self, opacity: float) -> Self:
        """Let the page show through the image; opaque by default.

        Args:
            opacity: From 0, invisible, to 1, opaque.

        Returns:
            This builder.
        """
        return self._set_stage_option("opacity", opacity)

    @configuration_node
    def rotation(self, degrees: float) -> Self:
        """Turn the image.

        Args:
            degrees: Counter-clockwise.

        Returns:
            This builder.
        """
        return self._set_stage_option("rotation", degrees)
