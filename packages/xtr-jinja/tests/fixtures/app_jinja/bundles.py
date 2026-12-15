"""The application's root bundles: the jinja bundle, and a bundle shipping templates."""

from __future__ import annotations

from tests.fixtures.jinja_fixture_bundle import FixtureBundle
from xtr_jinja.bundle import JinjaBundle

BUNDLES = {JinjaBundle: {"all": True}, FixtureBundle: {"all": True}}
