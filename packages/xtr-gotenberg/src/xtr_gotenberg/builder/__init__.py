"""What every builder is made of.

A builder collects what one request to Gotenberg sends in a :class:`BodyBag` and a
:class:`HeadersBag`, and writes them out as a :class:`Payload` when a document is asked for.
:class:`AbstractBuilder` holds that, the options any request takes, and the sending; a
builder of its own route adds its options on top, declared with the
:mod:`xtr_gotenberg.decorator` decorators. :class:`AbstractFileBuilder` is the one every
route that answers with a file derives from, and adds the file's name and its processor;
:class:`AbstractJsonBuilder` the one every route answering with what it read from the files
derives from. Each says what is made of the answer. A behaviour several builders share is a
mixin over :class:`BuilderInterface`; those of :mod:`~xtr_gotenberg.builder.behavior` —
files, archives, downloads, stages, webhooks — are exported here too.
"""

from __future__ import annotations

from .abstract_builder import AbstractBuilder
from .abstract_file_builder import AbstractFileBuilder
from .abstract_json_builder import AbstractJsonBuilder
from .behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    FilesBehavior,
    StagesBehavior,
    WebhookBehavior,
)
from .body_bag import BodyBag
from .builder_interface import BuilderInterface
from .configuration_node import ConfigurationNode
from .headers_bag import HeadersBag
from .payload import Payload

__all__ = [
    "AbstractBuilder",
    "AbstractFileBuilder",
    "AbstractJsonBuilder",
    "ArchivesBehavior",
    "BodyBag",
    "BuilderInterface",
    "ConfigurationNode",
    "DownloadFromBehavior",
    "FilesBehavior",
    "HeadersBag",
    "Payload",
    "StagesBehavior",
    "WebhookBehavior",
]
