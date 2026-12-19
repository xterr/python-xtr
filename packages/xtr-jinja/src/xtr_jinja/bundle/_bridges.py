"""The template extensions of the other libraries, wired when the application has them.

Every library bridged is optional: its package is imported only once its bundle is known to be
active, so an application without it never loads it. An extension needing a service that some
bundle may register is wired once every bundle has loaded, when its package is installed and
the service is there.
"""

from __future__ import annotations

from importlib.util import find_spec
from typing import Final

from xtr_dependency_injection import (
    ContainerBuilder,
    Definition,
    Origin,
    ServiceConfigurator,
    bundle_active,
    named_factory,
)

from .environment_pass import EXTENSION_TAG
from .jinja_config import JinjaConfig

__all__ = ["process_bridges", "register_bridges"]

_ORIGIN: Final = Origin("bundle", "jinja")


def register_bridges(
    config: JinjaConfig, services: ServiceConfigurator, builder: ContainerBuilder
) -> None:
    """Register the extension of every bridged library whose bundle is active."""
    if bundle_active(builder, "translation"):
        _register_translation(config, services, builder)
    if bundle_active(builder, "serializer"):
        _register_serializer(services)
    if bundle_active(builder, "workflow"):
        _register_workflow(services)
    if bundle_active(builder, "security"):
        _register_security(services)
    if bundle_active(builder, "asset"):
        _register_asset(services, adds_nonce=bundle_active(builder, "csp"))
    if bundle_active(builder, "csp"):
        _register_csp(services)


def process_bridges(builder: ContainerBuilder) -> None:
    """Register the extension of every bridged service some bundle registered."""
    if find_spec("xtr_security_csrf") is not None:
        _process_csrf(builder)
    if find_spec("xtr_stopwatch") is not None:
        _process_stopwatch(builder)


def _register_translation(
    config: JinjaConfig, services: ServiceConfigurator, builder: ContainerBuilder
) -> None:
    """Translate in templates, and find the messages templates translate for the extract command."""
    # Imported here: xtr-translation is optional; its active bundle proves it installed.
    from xtr_translation.bundle import EXTRACTOR_TAG  # noqa: PLC0415 — optional peer

    from xtr_jinja.extension.translation_extension import (  # noqa: PLC0415 — imports the optional peer
        TranslationExtension,
    )
    from xtr_jinja.translation import TemplateExtractor  # noqa: PLC0415 — imports the optional peer

    _ = services.set(TranslationExtension).add_tag(EXTENSION_TAG)
    _ = (
        services.set(TemplateExtractor)
        .set_argument(
            "name_patterns",
            builder.get_parameter_bag().escape_value(list(config.file_name_pattern)),
        )
        .add_tag(EXTRACTOR_TAG, alias="jinja")
    )


def _register_serializer(services: ServiceConfigurator) -> None:
    """Serialize and normalize in templates, through the default serializer."""
    from xtr_jinja.extension.serializer_extension import (  # noqa: PLC0415 — imports the optional peer
        SerializerExtension,
    )

    _ = services.set(SerializerExtension).add_tag(EXTENSION_TAG)


def _register_workflow(services: ServiceConfigurator) -> None:
    """Ask the application's workflows from templates."""
    from xtr_jinja.extension.workflow_extension import (  # noqa: PLC0415 — imports the optional peer
        WorkflowExtension,
    )

    _ = services.set(WorkflowExtension).add_tag(EXTENSION_TAG)


def _register_security(services: ServiceConfigurator) -> None:
    """Decide roles from templates; ``app.user`` and ``app.token`` follow the bundle too."""
    from xtr_jinja.extension.security_extension import (  # noqa: PLC0415 — imports the optional peer
        SecurityExtension,
    )

    _ = services.set(SecurityExtension).add_tag(EXTENSION_TAG)


def _register_asset(services: ServiceConfigurator, *, adds_nonce: bool) -> None:
    """Write asset URLs and entry tags from templates, with the request's nonce when ``adds_nonce``.

    ``adds_nonce`` is whether the csp bundle is active: only then is there a nonce to add.
    """
    from xtr_jinja.extension.asset_extension import (  # noqa: PLC0415 — imports the optional peer
        AssetExtension,
    )

    _ = services.set(AssetExtension).set_argument("adds_nonce", adds_nonce).add_tag(EXTENSION_TAG)


def _register_csp(services: ServiceConfigurator) -> None:
    """Hand templates the request's nonce, and the tags allowing inline code by its hash."""
    from xtr_jinja.extension.csp_extension import (  # noqa: PLC0415 — imports the optional peer
        CspExtension,
    )

    _ = services.set(CspExtension).add_tag(EXTENSION_TAG)


def _process_csrf(builder: ContainerBuilder) -> None:
    """Mint forgery tokens from templates, when a token manager was registered."""
    # Imported here: xtr-security-csrf is optional; find_spec found it installed.
    from xtr_security_csrf import CsrfTokenManagerInterface  # noqa: PLC0415 — optional peer

    if not builder.has(CsrfTokenManagerInterface):
        return
    from xtr_jinja.extension.csrf_extension import (  # noqa: PLC0415 — imports the optional peer
        CsrfExtension,
    )

    _ = builder.register(CsrfExtension).add_tag(EXTENSION_TAG)


def _process_stopwatch(builder: ContainerBuilder) -> None:
    """Time sections of templates in debug mode, on the stopwatch when one was registered.

    The tag is there whether or not a stopwatch is, so a template using it renders in every
    environment; without one, or out of debug mode, it times nothing.
    """
    # Imported here: xtr-stopwatch is optional; find_spec found it installed.
    from xtr_stopwatch import Stopwatch  # noqa: PLC0415 — optional peer

    from xtr_jinja.extension.stopwatch_extension import (  # noqa: PLC0415 — imports the optional peer
        StopwatchExtension,
    )

    def stopwatch_extension(
        enabled: bool, stopwatch: Stopwatch | None = None
    ) -> StopwatchExtension:
        return StopwatchExtension(stopwatch, enabled)

    # The container hands over what the annotations name: the stopwatch only when there is one.
    annotations: dict[str, object] = {"enabled": bool, "return": StopwatchExtension}
    if builder.has(Stopwatch):
        annotations["stopwatch"] = Stopwatch
    stopwatch_extension.__annotations__ = annotations
    definition = Definition(
        (StopwatchExtension, None),
        named_factory(stopwatch_extension, "jinja_stopwatch_extension"),
        "factory",
        "singleton",
        _ORIGIN,
    )
    _ = (
        builder.set_definition(definition)
        .set_argument("enabled", "%kernel.debug%")
        .add_tag(EXTENSION_TAG)
    )
