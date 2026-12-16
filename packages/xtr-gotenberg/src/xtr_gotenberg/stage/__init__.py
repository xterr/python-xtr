"""The operations a PDF goes through, as items of the ``stages`` a request sends.

A route that converts documents, and the pipe route, take a list of stages and run them in
order on what they made or were given: stamp, then encrypt, then render a preview. Each stage
here is one operation, holding exactly the options Gotenberg reads for it; an option left out
takes Gotenberg's default. A stage reading a file of its own takes it as a
:class:`~xtr_http_client_contracts.MultipartFile`, names it the way Gotenberg keys the upload,
and gives it back from ``files()`` for the request to upload. Which stages may follow which
is Gotenberg's to check: a list it cannot run is answered with a 400 naming the stage.
"""

from __future__ import annotations

from .attach_stage import AttachStage
from .autotag_stage import AutotagStage
from .clear_metadata_stage import ClearMetadataStage
from .compose_stage import ComposeStage
from .convert_colors_stage import ConvertColorsStage
from .decrypt_stage import DecryptStage
from .delete_stage import DeleteStage
from .detach_stage import DetachStage
from .encrypt_stage import EncryptStage
from .extract_attachments_stage import ExtractAttachmentsStage
from .extract_text_stage import ExtractTextStage
from .flatten_form_stage import FlattenFormStage
from .flatten_transparency_stage import FlattenTransparencyStage
from .insert_stage import InsertStage
from .merge_stage import MergeStage
from .optimize_stage import OptimizeStage
from .redact_stage import RedactStage
from .remediate_stage import RemediateStage
from .render_stage import RenderStage
from .rotate_stage import RotateStage
from .select_stage import SelectStage
from .set_bookmarks_stage import SetBookmarksStage
from .set_form_stage import SetFormStage
from .set_metadata_stage import SetMetadataStage
from .sign_stage import SignStage
from .split_stage import SplitStage
from .stage_interface import StageInterface
from .stamp_image_stage import StampImageStage
from .stamp_pdf_stage import StampPdfStage
from .stamp_text_stage import StampTextStage
from .timestamp_stage import TimestampStage

__all__ = [
    "AttachStage",
    "AutotagStage",
    "ClearMetadataStage",
    "ComposeStage",
    "ConvertColorsStage",
    "DecryptStage",
    "DeleteStage",
    "DetachStage",
    "EncryptStage",
    "ExtractAttachmentsStage",
    "ExtractTextStage",
    "FlattenFormStage",
    "FlattenTransparencyStage",
    "InsertStage",
    "MergeStage",
    "OptimizeStage",
    "RedactStage",
    "RemediateStage",
    "RenderStage",
    "RotateStage",
    "SelectStage",
    "SetBookmarksStage",
    "SetFormStage",
    "SetMetadataStage",
    "SignStage",
    "SplitStage",
    "StageInterface",
    "StampImageStage",
    "StampPdfStage",
    "StampTextStage",
    "TimestampStage",
]
