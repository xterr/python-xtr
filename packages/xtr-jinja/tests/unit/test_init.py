from __future__ import annotations

import xtr_jinja

PUBLIC = {
    "AbstractExtension",
    "AppVariable",
    "AttributeExtension",
    "EnvironmentOptions",
    "ExtensionInterface",
    "FileExtensionEscapingStrategy",
    "FilesystemLoader",
    "SaltedFileSystemBytecodeCache",
    "TemplateCacheWarmer",
    "TemplateIterator",
    "TemplateRenderer",
    "TemplateRendererInterface",
    "as_jinja_filter",
    "as_jinja_function",
    "as_jinja_test",
    "create_environment",
    "environment_salt",
}


def test_the_public_api_is_exactly_what_is_declared() -> None:
    assert set(xtr_jinja.__all__) == PUBLIC


def test_every_public_name_is_importable() -> None:
    assert [name for name in PUBLIC if not hasattr(xtr_jinja, name)] == []
