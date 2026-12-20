"""The root bundles, each mapped to the environments it is active in.

Installing a package activates nothing: a bundle is active because it is listed here, or
because an active bundle requires it with ``@required_bundle``. Run ``bookshop debug:bundles``
to see which is which — the ``Source`` column says ``listed`` or ``required``.

Flags: ``{"all": True}`` is every environment; an environment named explicitly wins over
``"all"``, so ``{"all": True, "prod": False}`` is everywhere but prod.

``xtr-recipes recipes:sync`` writes this file whole, so what an entry is for is recorded
here rather than in a comment beside it.

What each entry brings:

- ``OrmBundle`` — the database: engines, sessions per unit of work, migrations, and — with the
  messenger bundle active — the ``orm_*`` middleware the bus lists in
  ``config/packages/messenger.py``.
- ``HttpKernelBundle`` — brings ``EventDispatcherBundle`` with it; the web entry point's
  request lifecycle.
- ``SchedulerBundle`` — brings ``MessengerBundle`` with it; with the cache bundle active it
  adds a ``"scheduler"`` pool.
- ``RateLimiterBundle`` — limits on routes, on outgoing mail, on anything; with the cache and
  lock bundles active its limiters keep their state in a ``"rate_limiter"`` pool it adds,
  under the default lock.
- ``JwtBundle`` — self-issued JSON Web Tokens: brings ``SecurityBundle`` with it (which in
  turn needs the event-dispatcher and http-kernel bundles, already active), and registers the
  jwt authenticator the api firewall lists. It boots without a key; ``config/packages/jwt.py`` names
  the one it signs with, and signing without it raises ``MissingKeyError``.
- ``DevToolsBundle`` — development helpers, never active in prod. Its resources are only
  scanned when active.
- ``WebhookBundle`` — brings ``RemoteEventBundle`` with it: the endpoint webhooks arrive at —
  a route resource that ``config/routes/webhook.py`` registers, routing never being imported
  automatically — the parser verifying each sender's signature, and the bus handoff of what
  a webhook carried to its consumer in ``remote_event/payment_webhook_consumer.py``.
- ``MakerBundle`` — the ``make:*`` commands, which write application code; dev only, like
  the dependency it comes from. Where the development dependencies are not installed, a
  deployment's, the kernel stands in for it, inactive there, and never needs its package.
- ``ClockBundle`` — the clock every bundle that tells the time reads; ``LoggingBundle``
  (softly) and ``FulltextBundle`` (hard) require it, and a sync lists it like every
  recipe's bundle.
- ``RemoteEventBundle`` — what ``WebhookBundle`` requires: the consumers the events a
  webhook carried are handed to.
- ``SecurityBundle`` — what ``JwtBundle`` requires: the firewalls, and the token storage
  the api firewall's jwt authenticator registers into.
- ``TwoFactorBundle`` — the second sign-in step: after the shop firewall's form login, a
  code from an authenticator app — or a backup code. Brings the security family, the clock,
  the event dispatcher, the HTTP kernel and (xtr-lock being installed) the lock bundle with
  it; the step's factors are kept in this process, and its enrolment routes are served by
  ``config/routes/two_factor.py`` behind a recent sign-in that proved a second factor.
- ``WebauthnBundle`` — passkeys: the WebAuthn ceremonies, a passkey authenticator listed
  beside the shop firewall's form login, and the routes a signed-in user manages their
  passkeys through, served by ``config/routes/webauthn.py``. Passkeys are kept in this
  process; the family's factor-change guard is how this bundle and the step meet.
- ``WebProfilerBundle`` — dev only, like the dependency it comes from: profiles every request
  the http kernel serves, draws the debug toolbar at the foot of every HTML page — ``/docs``,
  say — and serves each profile under ``/_profiler``, which ``config/routes/dev/web_profiler.py``
  registers. Where the development dependencies are not installed, the kernel stands in for it,
  inactive there, as for ``MakerBundle``.
- ``AssetBundle`` — the URLs of the files the frontend build under ``frontend/`` wrote, read
  off its manifest; the tags a page loads an entry with; and the built files themselves,
  handed out under ``/build`` (and the unbuilt ones under ``/static``) before routing. The
  packages are named in ``config/packages/asset.py``.
- ``CspBundle`` — the content security policy every response is sent, enforced and
  report-only, with the request's nonce and the hashes its page asked for, and the other
  security headers; written in ``config/packages/csp.py``. Its violation report endpoint is
  served by ``config/routes/csp.py``.
- ``JinjaBundle`` — the templates the shop's pages render, under ``templates/``; with the
  asset and csp bundles active, they call ``asset()``, ``entry_script_tags()``,
  ``csp_nonce()`` and the rest.

Not listed, and active anyway:

- ``fulltext_metrics.bundle:MetricsBundle`` — required softly by ``FulltextBundle`` and not
  installed, so it is reported as skipped.
"""

from __future__ import annotations

from xtr_asset.bundle import AssetBundle
from xtr_cache.bundle import CacheBundle
from xtr_clock.bundle import ClockBundle
from xtr_console.bundle import ConsoleBundle
from xtr_csp.bundle import CspBundle
from xtr_dotenv.bundle import DotenvBundle
from xtr_event_dispatcher.bundle import EventDispatcherBundle
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_jinja.bundle import JinjaBundle
from xtr_lock.bundle import LockBundle
from xtr_logging.bundle import LoggingBundle
from xtr_maker.bundle import MakerBundle
from xtr_messenger.bundle import MessengerBundle
from xtr_orm.bundle import OrmBundle
from xtr_rate_limiter.bundle import RateLimiterBundle
from xtr_remote_event.bundle import RemoteEventBundle
from xtr_scheduler.bundle import SchedulerBundle
from xtr_security.bundle import SecurityBundle
from xtr_security_jwt.bundle import JwtBundle
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_storage.bundle import StorageBundle
from xtr_translation.bundle import TranslationBundle
from xtr_web_profiler.bundle import WebProfilerBundle
from xtr_webhook.bundle import WebhookBundle

from bookshop.dev_tools import DevToolsBundle
from fulltext.bundle import FulltextBundle

__all__ = ["BUNDLES"]

BUNDLES = {
    LoggingBundle: {"all": True},
    ConsoleBundle: {"all": True},
    MessengerBundle: {"all": True},
    OrmBundle: {"all": True},
    DotenvBundle: {"all": True},
    FulltextBundle: {"all": True},
    EventDispatcherBundle: {"all": True},
    HttpKernelBundle: {"all": True},
    LockBundle: {"all": True},
    CacheBundle: {"all": True},
    SchedulerBundle: {"all": True},
    RateLimiterBundle: {"all": True},
    JwtBundle: {"all": True},
    DevToolsBundle: {"dev": True, "test": True},
    StorageBundle: {"all": True},
    WebhookBundle: {"all": True},
    MakerBundle: {"dev": True},
    ClockBundle: {"all": True},
    RemoteEventBundle: {"all": True},
    SecurityBundle: {"all": True},
    TwoFactorBundle: {"all": True},
    WebauthnBundle: {"all": True},
    WebProfilerBundle: {"dev": True},
    TranslationBundle: {"all": True},
    AssetBundle: {"all": True},
    CspBundle: {"all": True},
    JinjaBundle: {"all": True},
}
