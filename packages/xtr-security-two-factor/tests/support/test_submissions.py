"""The submissions and the sessions the tests ask the second step with."""

from __future__ import annotations

from xtr_security_http.parked_session import parked_session_of

from tests.support.submissions import JSON, a_submission, in_a_session


def test_a_submission_is_a_post_to_the_check_path_on_the_test_server() -> None:
    request = a_submission()

    assert request.get_method() == "POST"
    assert str(request.get_uri()) == "https://testserver/2fa_check"


def test_a_submission_carries_its_fields_as_its_parsed_body() -> None:
    assert a_submission(fields={"_auth_code": "123456"}).get_parsed_body() == {
        "_auth_code": "123456",
    }


def test_a_submission_names_its_media_type() -> None:
    assert a_submission(media_type=JSON).get_header_line("Content-Type") == JSON


def test_a_submission_carries_its_query() -> None:
    assert a_submission(query={"_auth_code": "1"}).get_query_params() == {"_auth_code": "1"}


def test_a_submission_carries_the_headers_it_is_given() -> None:
    request = a_submission(headers={"X-Requested-With": "XMLHttpRequest"})

    assert request.get_header_line("X-Requested-With") == "XMLHttpRequest"


def test_a_submission_in_a_session_carries_it_where_the_firewall_parks_one() -> None:
    request, session = in_a_session(a_submission())

    assert parked_session_of(request) is session


def test_a_submission_outside_a_session_carries_none() -> None:
    assert parked_session_of(a_submission()) is None
