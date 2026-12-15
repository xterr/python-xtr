"""The defaults of every builder having Chromium load a page."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from xtr_gotenberg.enumeration import ConsoleMessageType, EmulatedMediaType
from xtr_gotenberg.value_object import Cookie, DownloadFrom

from ._builder_options_config import BuilderOptionsConfig
from ._option_checks import DURATION, check_text

__all__ = ["ChromiumOptionsConfig"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ChromiumOptionsConfig(BuilderOptionsConfig):
    """The defaults of every builder having Chromium load a page, to print or to capture.

    The webhook the result goes to, the files Gotenberg downloads, what Chromium waits for and
    fails on, the media it emulates, and the headers and cookies it sends. The extra headers
    and the cookies are kept out of the ``repr``: they often carry a credential.
    """

    webhook_configuration: str | None = None
    download_from: tuple[DownloadFrom, ...] | None = None
    wait_delay: str | None = None
    wait_for_expression: str | None = None
    wait_for_selector: str | None = None
    wait_for_window_status: str | None = None
    skip_network_idle_event: bool | None = None
    skip_network_almost_idle_event: bool | None = None
    fail_on_http_status_codes: tuple[int, ...] | None = None
    fail_on_resource_http_status_codes: tuple[int, ...] | None = None
    ignore_resource_http_status_domains: tuple[str, ...] | None = None
    fail_on_resource_loading_failed: bool | None = None
    ignore_resource_loading_failed_domains: tuple[str, ...] | None = None
    fail_on_console_exceptions: bool | None = None
    fail_on_console_message_types: tuple[ConsoleMessageType, ...] | None = None
    emulated_media_features: Mapping[str, str] | None = None
    emulated_media_type: EmulatedMediaType | None = None
    extra_http_headers: Mapping[str, str] | None = field(default=None, repr=False)
    user_agent: str | None = None
    cookies: tuple[Cookie, ...] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        """Refuse a wait delay that is no duration, as the builder does.

        Raises:
            InvalidBuilderConfigurationError: When ``wait_delay`` is no duration Gotenberg
                reads.
        """
        check_text(self, "wait_delay", DURATION)
