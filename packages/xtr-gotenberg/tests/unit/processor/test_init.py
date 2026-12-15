from __future__ import annotations

from xtr_gotenberg import processor


def test_every_exported_name_resolves() -> None:
    assert [name for name in processor.__all__ if not hasattr(processor, name)] == []


def test_it_exports_the_interface_and_every_processor() -> None:
    assert sorted(processor.__all__) == [
        "ChainProcessor",
        "FileProcessor",
        "InMemoryProcessor",
        "NullProcessor",
        "ProcessorInterface",
        "StorageProcessor",
        "TempfileProcessor",
    ]
