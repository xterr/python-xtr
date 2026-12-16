"""The operations run, in order, on what a route made or was given."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import normalize_payload

from ._upload import check_file_found

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.stage import StageInterface

__all__ = ["StagesBehavior"]

_STAGES: Final = "stages"
_FILES: Final = "files"


class StagesBehavior(BuilderInterface, ABC):
    """Stages sent as the ``stages`` JSON array, and the files they read uploaded with them.

    Each stage is an item of native JSON values; a file a stage reads goes under ``files``,
    named as the stage names it, and never renamed by the order the files to work on are
    sorted in. Which stages may follow which is Gotenberg's to check: a list it cannot run
    is answered with a 400 naming the stage.
    """

    def stages(self, *stages: StageInterface) -> Self:
        """Give the stages to run, in order, in place of any given before.

        A file a stage reads from a path is looked for now, so a path naming none is refused
        here rather than as the request goes out. That looks at the file system on the
        calling thread: from a coroutine, call this through :func:`asyncio.to_thread`.

        Args:
            *stages: The stages. None at all runs none, and sends neither the field nor
                any file a stage would have read.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a file a stage reads is a path naming no
                file, naming the stage and the path. The stages given before are then kept.
        """
        for stage in stages:
            for file in stage.files():
                check_file_found(file.content, f"for the {stage.operation} stage to read")
        if stages:
            self.get_body_bag().set(_STAGES, stages)
        else:
            self.get_body_bag().unset(_STAGES)
        return self

    @normalize_payload(_STAGES)
    def _normalize_stages(
        self, field: str, stages: tuple[StageInterface, ...]
    ) -> Iterator[tuple[str, object]]:
        """Send the stages as one JSON array, then each file they read, once."""
        yield field, [stage.to_json() for stage in stages]
        # A file several stages read — a logo stamped on two page ranges — is one upload.
        read: list[MultipartFile] = []
        for stage in stages:
            for file in stage.files():
                if file not in read:
                    read.append(file)
                    yield _FILES, file
