"""The office conversion builder the office behaviours are tested through."""

from __future__ import annotations

import pytest

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry


@pytest.fixture
def builder() -> OfficePdfBuilder:
    return OfficePdfBuilder(
        RecordingClient(),
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({}),
    )
