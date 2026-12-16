from __future__ import annotations

import unicodedata
from pathlib import Path
from types import MappingProxyType

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.builder import Payload
from xtr_gotenberg.enumeration import HttpMethod, ImageResolutionDpi, PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, JsonEncodingError

_FIRST = MultipartFile(b"%PDF-1", "a.pdf")
_SECOND = MultipartFile(b"%PDF-2", "b.pdf")
_THIRD = MultipartFile(Path("c.pdf"), "c.pdf")


def _body(*fields: tuple[str, object]) -> dict[str, object]:
    return dict(Payload.create(fields, ()).body)


def _headers(*headers: tuple[str, object]) -> dict[str, str]:
    return dict(Payload.create((), headers).headers)


def test_nothing_given_is_nothing_sent() -> None:
    assert Payload.create((), ()) == Payload({}, {})


def test_text_is_sent_as_it_is() -> None:
    assert _body(("nativePages", "1-3")) == {"nativePages": "1-3"}


@pytest.mark.parametrize(("given", "sent"), [(True, "true"), (False, "false")])
def test_a_boolean_is_sent_as_the_word_gotenberg_reads(given: bool, sent: str) -> None:
    assert _body(("landscape", given)) == {"landscape": sent}


@pytest.mark.parametrize(("given", "sent"), [(3, "3"), (0, "0"), (0.5, "0.5"), (-90, "-90")])
def test_a_number_is_sent_as_its_digits(given: float, sent: str) -> None:
    assert _body(("scale", given)) == {"scale": sent}


def test_an_enumeration_member_is_sent_as_its_value() -> None:
    assert _body(("paperSize", PaperSize.LETTER), ("dpi", ImageResolutionDpi.DPI_300)) == {
        "paperSize": "Letter",
        "dpi": "300",
    }


def test_a_list_is_sent_as_json_text() -> None:
    assert _body(("failOnHttpStatusCodes", [499, 599])) == {"failOnHttpStatusCodes": "[499,599]"}


def test_a_tuple_is_sent_as_a_json_array() -> None:
    assert _body(("ranges", ("1", "2-3"))) == {"ranges": '["1","2-3"]'}


def test_an_object_is_sent_as_json_text() -> None:
    assert _body(("permissions", {"print": False})) == {"permissions": '{"print":false}'}


def test_an_empty_list_or_object_is_still_sent() -> None:
    assert _body(("failOnHttpStatusCodes", []), ("fileBookmarks", {})) == {
        "failOnHttpStatusCodes": "[]",
        "fileBookmarks": "{}",
    }


def test_values_inside_json_keep_their_json_types() -> None:
    stages = [{"op": "rotate", "angle": 90, "dropSignatures": True, "pages": None}]

    assert _body(("stages", stages)) == {
        "stages": '[{"op":"rotate","angle":90,"dropSignatures":true,"pages":null}]'
    }


def test_an_enumeration_member_inside_json_is_written_as_its_value() -> None:
    assert _body(("profile", [PaperSize.A4])) == {"profile": '["A4"]'}


def test_text_outside_ascii_is_written_as_it_is_inside_json() -> None:
    assert _body(("stages", [{"source": "résumé.pdf"}])) == {"stages": '[{"source":"résumé.pdf"}]'}


def test_a_field_holding_nothing_is_left_out() -> None:
    assert _body(("nativePages", None), ("landscape", True)) == {"landscape": "true"}


@pytest.mark.parametrize("empty", [[], ()])
def test_an_empty_download_list_is_left_out(empty: object) -> None:
    assert _body(("downloadFrom", empty), ("landscape", True)) == {"landscape": "true"}


def test_a_download_list_holding_a_download_is_sent() -> None:
    assert _body(("downloadFrom", [{"url": "https://example.com/a.pdf"}])) == {
        "downloadFrom": '[{"url":"https://example.com/a.pdf"}]'
    }


def test_fields_are_sent_in_the_order_given() -> None:
    body = _body(("scale", 0.5), ("files", _FIRST), ("landscape", True), ("cookies", []))

    assert list(body) == ["scale", "files", "landscape", "cookies"]


def test_a_field_written_twice_holds_what_was_written_last() -> None:
    assert _body(("scale", 0.5), ("landscape", True), ("scale", 2)) == {
        "scale": "2",
        "landscape": "true",
    }


def test_a_file_is_sent_under_its_field_as_a_list_of_one() -> None:
    assert _body(("files", _FIRST)) == {"files": (_FIRST,)}


def test_every_file_given_under_one_field_is_sent_under_it_in_the_order_given() -> None:
    body = _body(("files", _FIRST), ("landscape", True), ("files", _SECOND), ("files", _THIRD))

    assert body == {"files": (_FIRST, _SECOND, _THIRD), "landscape": "true"}


def test_several_archives_are_sent_under_their_own_field() -> None:
    assert _body(("archives", _FIRST), ("files", _THIRD), ("archives", _SECOND)) == {
        "archives": (_FIRST, _SECOND),
        "files": (_THIRD,),
    }


def test_two_files_uploaded_under_one_name_are_refused_naming_it() -> None:
    again = MultipartFile(b"%PDF-3", "a.pdf")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"uploaded as 'a\.pdf'"):
        _ = _body(("files", _FIRST), ("files", again))


def test_two_files_of_one_name_under_two_fields_are_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"'a\.pdf'"):
        _ = _body(("files", _FIRST), ("image", MultipartFile(b"\x89PNG", "a.pdf")))


def test_two_names_gotenberg_composes_into_one_are_refused() -> None:
    composed = MultipartFile(b"%PDF-1", unicodedata.normalize("NFC", "résumé.pdf"))
    decomposed = MultipartFile(b"%PDF-2", unicodedata.normalize("NFD", "résumé.pdf"))

    with pytest.raises(InvalidBuilderConfigurationError, match="uploaded"):
        _ = _body(("files", composed), ("files", decomposed))


def test_archives_may_share_a_name_with_each_other_and_with_a_file() -> None:
    first, second = MultipartFile(b"PK-1", "docs.zip"), MultipartFile(b"PK-2", "docs.zip")
    file = MultipartFile(b"PK-3", "docs.zip")

    body = _body(("archives", first), ("archives", second), ("files", file))

    assert body == {"archives": (first, second), "files": (file,)}


def test_a_file_given_after_text_under_one_name_takes_its_place() -> None:
    assert _body(("files", "a.pdf"), ("files", _FIRST)) == {"files": (_FIRST,)}


def test_json_holding_what_json_cannot_write_is_refused_naming_the_field() -> None:
    with pytest.raises(JsonEncodingError, match="cookies"):
        _ = _body(("cookies", [{"name": {"a", "set"}}]))


def test_json_holding_a_number_json_has_no_form_for_is_refused() -> None:
    with pytest.raises(JsonEncodingError, match="opacity"):
        _ = _body(("opacity", [float("nan")]))


def test_a_value_no_form_field_can_hold_is_refused_naming_field_and_type() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"margins.*mappingproxy"):
        _ = _body(("margins", MappingProxyType({"top": 1})))


def test_a_header_is_sent_as_text() -> None:
    assert _headers(("Gotenberg-Trace", "order-42")) == {"Gotenberg-Trace": "order-42"}


def test_a_header_holding_an_enumeration_member_is_sent_as_its_value() -> None:
    assert _headers(("Gotenberg-Webhook-Method", HttpMethod.PUT)) == {
        "Gotenberg-Webhook-Method": "PUT"
    }


def test_a_header_holding_an_object_is_sent_as_json_text() -> None:
    assert _headers(("Gotenberg-Webhook-Extra-Http-Headers", {"X-Job": "42"})) == {
        "Gotenberg-Webhook-Extra-Http-Headers": '{"X-Job":"42"}'
    }


def test_a_header_holding_json_is_written_in_ascii() -> None:
    sent = _headers(("Gotenberg-Webhook-Extra-Http-Headers", {"X-Name": "Zoë"}))

    assert sent == {"Gotenberg-Webhook-Extra-Http-Headers": '{"X-Name":"Zo\\u00eb"}'}


def test_a_header_holding_text_outside_ascii_is_refused_naming_it() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"'Gotenberg-Trace'.*'ă'"):
        _ = _headers(("Gotenberg-Trace", "factură-7"))


def test_a_header_holding_nothing_is_left_out() -> None:
    assert _headers(("Gotenberg-Trace", None)) == {}


def test_headers_are_sent_in_the_order_given() -> None:
    headers = _headers(("Gotenberg-Trace", "t"), ("Gotenberg-Output-Filename", "report"))

    assert list(headers) == ["Gotenberg-Trace", "Gotenberg-Output-Filename"]


def test_a_file_is_no_header() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="Gotenberg-Trace"):
        _ = _headers(("Gotenberg-Trace", _FIRST))


def test_repr_leaves_the_body_and_headers_out() -> None:
    payload = Payload({"userPassword": "s3cret"}, {"Gotenberg-Webhook-Extra-Http-Headers": "tok3n"})

    assert "s3cret" not in repr(payload)
    assert "tok3n" not in repr(payload)
