from __future__ import annotations

from xtr_gotenberg.stage import OptimizeStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert OptimizeStage().to_json() == {"op": "optimize"}


def test_a_step_turned_off_is_sent_as_false() -> None:
    stage = OptimizeStage(
        object_streams=False,
        dedup=True,
        recompress_images=False,
        compress_streams=True,
        subset_fonts=False,
        drop_signatures=True,
    )

    assert stage.to_json() == {
        "op": "optimize",
        "objectStreams": False,
        "dedup": True,
        "recompressImages": False,
        "compressStreams": True,
        "subsetFonts": False,
        "dropSignatures": True,
    }


def test_it_reads_no_file() -> None:
    assert OptimizeStage().files() == ()
