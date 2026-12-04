from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.extractor import (
    AbstractFileExtractor,
    ExtractorInterface,
    PythonAstExtractor,
)
from xtr_translation.extractor.visitor import TranslatableMessageVisitor, TransMethodVisitor
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

CALLS = FIXTURES / "extractor" / "calls"

_MESSAGES = (
    "plain key",
    "triple-quoted key",
    "raw key",
    "key with whitespace and escaped \t\\ sequences",
    r"raw key with whitespace and unescaped \n sequences",
    "\ntriple-quoted key\nspanning lines\n",
    'key with "quote mark at the end"',
    "concatenated message with triple quotes and raw",
    (
        "implicitly concatenated message, the parts of which are long enough to stay on lines"
        " of their own"
    ),
    "default domain",
    "mix-named-arguments",
    "mix-named-arguments-locale",
    "mix-named-arguments-without-domain",
    "unresolved domain",
    "translatable plain key",
    "translatable triple-quoted key",
    "translatable raw key",
    "translatable key with whitespace and escaped \t\\ sequences",
    r"translatable raw key with whitespace and unescaped \n sequences",
    "\ntranslatable triple-quoted key\nspanning lines\n",
    'translatable key with "quote mark at the end"',
    "translatable concatenated message with triple quotes",
    "translatable default domain",
    "translatable-qualified plain key",
    "translatable-qualified triple-quoted key",
    "translatable-qualified concatenated message with triple quotes",
    "translatable-qualified default domain",
    "translatable-qualified through an alias",
    "translatable-qualified by its module",
    "translatable-short plain key",
    "translatable-short triple-quoted key",
    "translatable-short raw key",
    "translatable-short key with whitespace and escaped \t\\ sequences",
    r"translatable-short raw key with whitespace and unescaped \n sequences",
    "\ntranslatable-short triple-quoted key\nspanning lines\n",
    'translatable-short key with "quote mark at the end"',
    "translatable-short concatenated message with triple quotes",
    "translatable-short default domain",
    "translatable-short-qualified plain key",
    "translatable-short-qualified triple-quoted key",
    "translatable-short-qualified concatenated message",
    "translatable-short-qualified default domain",
)
_OTHER_DOMAIN = (
    "other-domain-test-no-params",
    "other-domain-test-params",
    "other-domain-test-params-from-call",
    "typecast",
    "ordered-named-arguments",
    "disordered-named-arguments",
    "assignment-expressions-1",
    "assignment-expressions-2",
    "assignment-expressions-3",
    "assignment-expressions-in-named-arguments",
    "mix-named-arguments-without-parameters",
    "mix-named-arguments-disordered",
    "const-domain",
    "translatable other-domain-test-no-params",
    "translatable other-domain-test-params",
    "translatable typecast",
    "translatable named arguments",
    "translatable mix-named-arguments",
    "translatable-qualified other-domain-test-params",
    "translatable-short other-domain-test-no-params",
    "translatable-short other-domain-test-params",
    "translatable-short typecast",
    "translatable-short named arguments",
    "translatable-short-qualified other-domain-test-params",
)


def _extractor(prefix: str = "") -> PythonAstExtractor:
    return PythonAstExtractor([TransMethodVisitor(), TranslatableMessageVisitor()], prefix)


def _extract(resource: str | Path | Iterable[str | Path], prefix: str = "") -> MessageCatalogue:
    catalogue = MessageCatalogue("en")
    _extractor(prefix).extract(resource, catalogue)
    return catalogue


def _write(file: Path, content: str | bytes) -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        _ = file.write_text(content, encoding="utf-8")
    else:
        _ = file.write_bytes(content)
    return file


def test_it_is_a_file_extractor() -> None:
    extractor = _extractor()

    assert isinstance(extractor, ExtractorInterface)
    assert isinstance(extractor, AbstractFileExtractor)


@pytest.mark.parametrize(
    "resource",
    [
        pytest.param(CALLS, id="directory"),
        pytest.param(str(CALLS), id="directory as text"),
        pytest.param([str(file) for file in sorted(CALLS.glob("*.py"))], id="python files"),
        pytest.param(sorted(CALLS.iterdir()), id="every file"),
        pytest.param(tuple(sorted(CALLS.iterdir())), id="every file as a tuple"),
    ],
)
def test_every_message_written_as_text_is_extracted(resource: str | Path | list[Path]) -> None:
    catalogue = _extract(resource, "prefix")

    assert catalogue.all() == {
        "messages": {message: f"prefix{message}" for message in _MESSAGES},
        "not_messages": {message: f"prefix{message}" for message in _OTHER_DOMAIN},
    }


def test_files_may_be_given_by_a_generator() -> None:
    catalogue = _extract(file for file in sorted(CALLS.iterdir()))

    assert set(catalogue.all("messages")) == set(_MESSAGES)


@pytest.mark.parametrize(
    ("file", "message", "domain", "line"),
    [
        ("translation.py", "plain key", "messages", 6),
        ("translation.py", "other-domain-test-no-params", "not_messages", 24),
        ("translatable.py", "translatable plain key", "messages", 8),
        ("translatable.py", "translatable other-domain-test-no-params", "not_messages", 22),
        ("translatable_qualified.py", "translatable-qualified plain key", "messages", 12),
        ("translatable_short.py", "translatable-short plain key", "messages", 8),
        ("translatable_short.py", "translatable-short named arguments", "not_messages", 30),
        (
            "translatable_short_qualified.py",
            "translatable-short-qualified plain key",
            "messages",
            8,
        ),
    ],
)
def test_each_message_records_the_file_and_line_it_was_found_at(
    file: str, message: str, domain: str, line: int
) -> None:
    catalogue = _extract(CALLS)

    assert catalogue.get_metadata(message, domain) == {
        "sources": [f"{(CALLS / file).as_posix()}:{line}"]
    }


def test_every_place_a_message_is_used_is_recorded(tmp_path: Path) -> None:
    file = _write(tmp_path / "view.py", 't("hello")\nprint(t("bye"))\n\nt("hello")\n')

    catalogue = _extract(tmp_path)

    assert catalogue.get_metadata("hello") == {
        "sources": [f"{file.as_posix()}:1", f"{file.as_posix()}:4"]
    }
    assert list(catalogue.all("messages")) == ["hello", "bye"]


def test_the_sources_found_are_added_to_those_the_catalogue_had(tmp_path: Path) -> None:
    file = _write(tmp_path / "view.py", 't("hello")\n')
    catalogue = MessageCatalogue("en")
    catalogue.set_metadata("hello", {"sources": ["elsewhere.py:3"], "notes": ["kept"]})

    _extractor().extract(tmp_path, catalogue)

    assert catalogue.get_metadata("hello") == {
        "sources": ["elsewhere.py:3", f"{file.as_posix()}:1"],
        "notes": ["kept"],
    }


def test_the_prefix_set_is_put_before_each_message(tmp_path: Path) -> None:
    _ = _write(tmp_path / "view.py", 't("hello")\n')
    extractor = _extractor()
    extractor.set_prefix("__")
    catalogue = MessageCatalogue("en")

    extractor.extract(tmp_path, catalogue)

    assert catalogue.all() == {"messages": {"hello": "__hello"}}


def test_a_message_built_at_run_time_is_not_extracted() -> None:
    catalogue = _extract(CALLS / "dynamic.py")

    assert catalogue.all() == {"messages": {"unresolved domain": "unresolved domain"}}


def test_a_class_named_like_the_library_one_but_imported_from_elsewhere_is_skipped() -> None:
    catalogue = _extract(FIXTURES / "extractor" / "other_module")

    assert catalogue.all() == {
        "messages": {"message from the library class": "message from the library class"}
    }


def test_a_file_with_a_syntax_error_is_skipped(tmp_path: Path) -> None:
    _ = _write(tmp_path / "broken.py", 'translator.trans("from a broken file")\n\nif (\n')
    _ = _write(tmp_path / "valid.py", 'translator.trans("from a valid file")\n')

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {"messages": {"from a valid file": "from a valid file"}}


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(b't("x" + ' + b" + ".join([b'"y"'] * 200_000) + b")", id="concatenation"),
        pytest.param(b"t(" + b"-" * 100_000 + b"1)", id="unary operators"),
        pytest.param(b"t(" + b"(" * 300 + b'"x"' + b")" * 300 + b")", id="parentheses"),
    ],
)
def test_a_file_nested_too_deep_to_compile_is_skipped(tmp_path: Path, source: bytes) -> None:
    _ = _write(tmp_path / "deep.py", source)

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {}


def test_a_long_concatenation_the_interpreter_compiles_is_extracted(tmp_path: Path) -> None:
    _ = _write(tmp_path / "long.py", "t(" + " + ".join(['"ab"'] * 2_000) + ")\n")

    catalogue = _extract(tmp_path)

    assert list(catalogue.all("messages")) == ["ab" * 2_000]


def test_a_large_file_is_extracted_whole(tmp_path: Path) -> None:
    lines = [f't("message {number}")' for number in range(20_000)]
    _ = _write(tmp_path / "large.py", "\n".join(lines) + "\n")

    catalogue = _extract(tmp_path)

    assert len(catalogue.all("messages")) == 20_000
    assert catalogue.get_metadata("message 19999") == {
        "sources": [f"{(tmp_path / 'large.py').as_posix()}:20000"]
    }


def test_a_file_not_in_utf8_without_an_encoding_declaration_is_skipped(tmp_path: Path) -> None:
    _ = _write(tmp_path / "latin.py", 't("caf\u00e9")\n'.encode("latin-1"))

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {}


def test_a_file_is_read_in_the_encoding_it_declares(tmp_path: Path) -> None:
    source = '# -*- coding: latin-1 -*-\nt("caf\u00e9")\n'
    _ = _write(tmp_path / "latin.py", source.encode("latin-1"))

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {"messages": {"caf\u00e9": "caf\u00e9"}}


def test_a_byte_order_mark_is_read_as_utf8(tmp_path: Path) -> None:
    _ = _write(tmp_path / "marked.py", b"\xef\xbb\xbf" + 't("caf\u00e9")\n'.encode())

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {"messages": {"caf\u00e9": "caf\u00e9"}}


def test_a_warning_about_the_code_does_not_stop_its_extraction(tmp_path: Path) -> None:
    _ = _write(tmp_path / "escape.py", 't("hello")\npattern = "\\d"\n')

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {"messages": {"hello": "hello"}}


def test_a_file_without_a_call_a_visitor_knows_is_not_parsed(tmp_path: Path) -> None:
    # Broken, so the only way to find nothing in it without a word is not to parse it at all.
    _ = _write(tmp_path / "plain.py", "if (\n")

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {}


def test_only_python_files_are_read_from_a_directory(tmp_path: Path) -> None:
    _ = _write(tmp_path / "view.html", 't("from html")\n')
    _ = _write(tmp_path / "view.pyi", 't("from a stub")\n')
    _ = _write(tmp_path / "view.py", 't("from python")\n')

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {"messages": {"from python": "from python"}}


def test_files_in_subdirectories_are_read_after_those_of_the_directory(tmp_path: Path) -> None:
    _ = _write(tmp_path / "b" / "deeper" / "view.py", 't("b/deeper")\n')
    _ = _write(tmp_path / "a" / "view.py", 't("a")\n')
    _ = _write(tmp_path / "view.py", 't("top")\n')

    catalogue = _extract(tmp_path)

    assert list(catalogue.all("messages")) == ["top", "a", "b/deeper"]


def test_hidden_files_and_directories_are_skipped(tmp_path: Path) -> None:
    _ = _write(tmp_path / ".hidden.py", 't("hidden file")\n')
    _ = _write(tmp_path / ".venv" / "lib" / "view.py", 't("hidden directory")\n')

    catalogue = _extract(tmp_path)

    assert catalogue.all() == {}


def test_a_symbolic_link_to_a_file_is_read(tmp_path: Path) -> None:
    target = _write(tmp_path / "shared" / "source.txt", 't("linked")\n')
    code = tmp_path / "code"
    code.mkdir()
    (code / "view.py").symlink_to(target)

    catalogue = _extract(code)

    assert catalogue.all() == {"messages": {"linked": "linked"}}


def test_a_symbolic_link_to_a_directory_is_not_walked_into(tmp_path: Path) -> None:
    _ = _write(tmp_path / "elsewhere" / "view.py", 't("elsewhere")\n')
    code = tmp_path / "code"
    code.mkdir()
    (code / "linked").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    (code / "linked.py").symlink_to(tmp_path / "elsewhere", target_is_directory=True)

    catalogue = _extract(code)

    assert catalogue.all() == {}


def test_a_symbolic_link_back_up_the_tree_does_not_make_the_walk_loop(tmp_path: Path) -> None:
    _ = _write(tmp_path / "view.py", 't("once")\n')
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "up").symlink_to(tmp_path, target_is_directory=True)
    looping = tmp_path / "looping.py"
    looping.symlink_to(looping)

    catalogue = _extract(tmp_path)

    assert catalogue.get_metadata("once") == {"sources": [f"{(tmp_path / 'view.py').as_posix()}:1"]}


def test_a_python_file_asked_for_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError, match=r"missing\.py"):
        _ = _extract([tmp_path / "missing.py"])


def test_a_path_naming_nothing_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError, match="missing"):
        _ = _extract(tmp_path / "missing")


def test_a_single_file_of_another_kind_holds_no_messages(tmp_path: Path) -> None:
    file = _write(tmp_path / "view.html", 't("from html")\n')

    catalogue = _extract(file)

    assert catalogue.all() == {}


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions")
def test_a_directory_that_cannot_be_listed_stops_the_extraction(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)

    try:
        with pytest.raises(PermissionError):
            _ = _extract(tmp_path)
    finally:
        locked.chmod(0o700)


def test_without_visitors_nothing_is_found() -> None:
    catalogue = MessageCatalogue("en")

    PythonAstExtractor([]).extract(CALLS, catalogue)

    assert catalogue.all() == {}
