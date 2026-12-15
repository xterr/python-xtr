from __future__ import annotations

import pytest

from tests.support.recording_client import RecordingClient
from tests.unit.builder.pdf.chromium_pdf_options import (
    asset_base_dir_formatter,
    version_fetcher,
    webhook_configuration_registry,
)
from xtr_gotenberg.builder.pdf import HtmlPdfBuilder, MergePdfBuilder, RotatePdfBuilder
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def _rotate() -> RotatePdfBuilder:
    return RotatePdfBuilder(RecordingClient(), version_fetcher(), webhook_configuration_registry())


def _merge() -> MergePdfBuilder:
    return MergePdfBuilder(RecordingClient(), version_fetcher(), webhook_configuration_registry())


def _html() -> HtmlPdfBuilder:
    return HtmlPdfBuilder(
        RecordingClient(),
        version_fetcher(),
        webhook_configuration_registry(),
        asset_base_dir_formatter(),
        None,
    )


def test_a_builder_takes_the_defaults_configured_for_its_class() -> None:
    configurator = BuilderConfigurator({RotatePdfBuilder: {"angle": 90}})

    builder = configurator.configure(_rotate())

    assert builder.build_payload().body == {"angle": "90"}


def test_the_builder_configured_is_handed_back() -> None:
    builder = _rotate()

    assert BuilderConfigurator({RotatePdfBuilder: {"angle": 90}}).configure(builder) is builder


def test_a_builder_of_a_class_given_no_default_is_left_as_it_was() -> None:
    configurator = BuilderConfigurator({RotatePdfBuilder: {"angle": 90}})

    builder = configurator.configure(_merge())

    assert builder.build_payload().body == {}


def test_an_option_whose_default_is_none_is_left_unset() -> None:
    # paper_width(None) is refused, so it is not called at all.
    configurator = BuilderConfigurator({HtmlPdfBuilder: {"paper_width": None, "landscape": True}})

    builder = configurator.configure(_html())

    assert builder.build_payload().body == {"landscape": "true"}


def test_each_item_of_a_sequence_is_an_argument_of_a_setter_taking_any_number() -> None:
    configurator = BuilderConfigurator({HtmlPdfBuilder: {"fail_on_http_status_codes": (499, 500)}})

    builder = configurator.configure(_html())

    assert builder.build_payload().body == {"failOnHttpStatusCodes": "[499,500]"}


def test_a_single_value_is_the_one_argument_of_a_setter_taking_any_number() -> None:
    configurator = BuilderConfigurator(
        {HtmlPdfBuilder: {"ignore_resource_http_status_domains": "example.com"}}
    )

    builder = configurator.configure(_html())

    assert builder.build_payload().body == {"ignoreResourceHttpStatusDomains": '["example.com"]'}


def test_the_defaults_are_set_in_the_order_they_are_configured() -> None:
    configurator = BuilderConfigurator({HtmlPdfBuilder: {"scale": 1.5, "landscape": True}})

    builder = configurator.configure(_html())

    assert list(builder.build_payload().body) == ["scale", "landscape"]


def test_an_option_that_is_no_configuration_node_is_refused_when_configured() -> None:
    # file_name() is a setter of the builder, but not one declared configurable.
    with pytest.raises(InvalidBuilderConfigurationError, match=r"MergePdfBuilder.*'file_name'"):
        _ = BuilderConfigurator({MergePdfBuilder: {"file_name": "report"}})
