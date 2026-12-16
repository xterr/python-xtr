from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import DownloadFrom


def test_a_download_of_a_url_alone_sends_no_extra_header() -> None:
    assert DownloadFrom("https://example.com/a.pdf").to_json() == {
        "url": "https://example.com/a.pdf",
        "extraHttpHeaders": {},
    }


def test_its_headers_and_filename_are_sent_under_the_keys_gotenberg_reads() -> None:
    download = DownloadFrom(
        "https://example.com/a.pdf",
        extra_http_headers={"Authorization": "Bearer abc"},
        filename="report.pdf",
    )

    assert download.to_json() == {
        "url": "https://example.com/a.pdf",
        "extraHttpHeaders": {"Authorization": "Bearer abc"},
        "filename": "report.pdf",
    }


def test_its_json_is_a_copy_of_the_headers_it_holds() -> None:
    headers = {"X-Job": "42"}
    download = DownloadFrom("https://example.com/a.pdf", extra_http_headers=headers)

    assert download.to_json()["extraHttpHeaders"] is not headers


@pytest.mark.parametrize("url", ["", "   "])
def test_it_refuses_a_blank_url(url: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="URL"):
        _ = DownloadFrom(url)


def test_it_refuses_a_blank_filename() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="filename"):
        _ = DownloadFrom("https://example.com/a.pdf", filename=" ")


def test_its_headers_are_kept_out_of_its_repr() -> None:
    download = DownloadFrom(
        "https://files.test/a.pdf", extra_http_headers={"Authorization": "Bearer planted"}
    )

    assert "planted" not in repr(download)
