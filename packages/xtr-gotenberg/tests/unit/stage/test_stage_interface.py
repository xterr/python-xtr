from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.stage import RotateStage, StageInterface

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue


class _Watermark:
    """A stage written without the interface, which still satisfies it by shape."""

    operation: ClassVar[StageOperation] = StageOperation.STAMP_TEXT

    def to_json(self) -> dict[str, JsonValue]:
        return {"op": "stamp-text", "text": "DRAFT"}

    def files(self) -> tuple[MultipartFile, ...]:
        return ()


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Watermark(), StageInterface)


def test_a_class_naming_no_files_does_not_satisfy_the_interface() -> None:
    class _WithoutFiles:
        operation: ClassVar[StageOperation] = StageOperation.ROTATE

        def to_json(self) -> dict[str, JsonValue]:
            return {"op": "rotate", "angle": 90}

    assert not isinstance(_WithoutFiles(), StageInterface)


def test_a_stage_of_the_package_is_one_for_the_type_checker_too() -> None:
    stage: StageInterface = RotateStage(90)

    assert stage.operation is StageOperation.ROTATE


def test_the_stage_class_alone_tells_its_operation() -> None:
    assert RotateStage.operation is StageOperation.ROTATE
