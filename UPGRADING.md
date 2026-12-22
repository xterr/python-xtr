# Upgrading

## To 7.13

7.13 lets every login say where it lands — an application whose single-page client is served from
another origin than its login names that origin once — and weighs every page kept for a return
trip by the same-origin rule. Every package moves to 7.13 together; only the changes below are
ones you can observe.

### xtr-security

- `RememberMeConfig` no longer takes `success_handler` or `failure_handler`. Nothing ever read
  them: a remembered login answers nothing on success and clears its cookie on failure, whatever
  they named. Drop them from the configuration; a configuration still naming them now fails at
  build with a `TypeError` instead of being ignored.
- `FormLoginConfig` takes the target settings its handlers always read: `default_target_path`,
  `always_use_default_target_path`, `target_path_parameter`, `use_referer`, `failure_path` and
  `failure_path_parameter`. `LoginLinkConfig` takes the same, and `login_path`. `OidcLoginConfig`
  takes `default_target_path`, `always_use_default_target_path`, `success_handler` and
  `failure_handler`. `AccessTokenConfig` takes `success_handler` and `failure_handler`. Every
  new field comes after the existing ones, and the family's default handlers read every default
  as before.
- An application's own `success_handler` or `failure_handler` on a form login or a login link is
  now handed every target setting through `set_options`, the defaults included — a form login
  handed it `login_path` alone before, a login link nothing. A handler that merges what it is
  handed over defaults of its own has those overridden by the bundle's.
- An application's own `success_handler` or `failure_handler` — on any login, and a passkey
  firewall's `success_answer` and `failure_answer` — may now be a service of any lifetime: its
  wrapper takes the handler's own. A singleton handler is wrapped once per firewall, as before; a
  scoped or transient one each time the request's authenticator is built. A scoped handler on a
  form login or a login link failed the build before.
- An application's own `success_handler` or `failure_handler` on a JSON login is now answered
  through the bundle's wrappers, as on every other login. The wrapper answers through a shallow
  copy of the service. A handler with `set_options` is handed `{}` — no target setting applies
  to a JSON login — so a handler that replaces its options there loses those its constructor
  set; and the success handler is handed the firewall's name through `set_firewall_name` when
  it has one. An attribute the handler rebinds on itself is no longer seen on the service the
  container holds. An access token's new `success_handler` and `failure_handler` are answered the
  same way.
- A configured redirect target must be a path opening with one `/` or an absolute `http(s)` URL;
  anything else — a relative `dashboard`, a protocol-relative `//host`, `javascript:…`, a
  character outside ASCII — now fails the build. This covers `default_target_path` and
  `failure_path` on `FormLoginConfig` and `LoginLinkConfig`, and `default_target_path` on
  `OidcLoginConfig`. `OidcLoginConfig.failure_path` must be a path of the application's own:
  a `//host` or a path outside ASCII, which passed before, now fails too, while a `%parameter%`
  reference, which failed before, now waits for its value. A `%parameter%` reference is weighed
  once the container resolves it, failing the build. A value read from the environment is weighed
  when a request first builds the firewall, the whole value included, and one no redirect can
  carry fails every request through that firewall.
- New public names: `is_configured_redirect_target` and `FollowLoginHandlerLifetimePass` from
  `xtr_security.bundle`, and `register_success_handler` and `register_failure_handler` from
  `xtr_security.factory`, which wrap and register an application's own handlers for a kind of
  login a library adds, as the built-in logins do.

### xtr-security-http

- `is_same_origin(request, target)` is public, from `xtr_security_http.util`: the rule the
  family's handlers weigh a redirect target by, for a handler of the application's own. It now
  also refuses a target carrying a character outside ASCII, and a bracketed host that is no IPv6
  address: a `_target_path` of either kind, followed before, now gives way to the default.
- `is_redirect_target(target)` is public, from `xtr_security_http.util`: whether a target can be
  written into a redirect at all, whatever its origin.
- With `use_referer`, a failed login keeps the referer only when it is on the request's own
  origin — the rule a successful one follows it by. A referer of the same host over another
  scheme was kept before, then never followed.

### xtr-security-two-factor

- A finished sign-in follows the page kept for its return trip only when it is on the request's
  own origin; a foreign one is removed and the sign-in goes to `default_target_path`.
- `default_target_path` must be a path opening with one `/` or an absolute `http(s)` URL; any
  other value fails the build. A value read from the environment is weighed when a request first
  builds the firewall, and fails every request through it if it is no target.
- A denial of a pending sign-in is answered by `answer_denied_pending_sign_in`, exported from
  `xtr_security_two_factor` and `xtr_security_two_factor.firewall`, a listener function filled per
  call, which builds the firewall's `TwoFactorExceptionListener` for the request; the
  `<firewall>#two_factor_exception_listener` service is gone. The required handler is reached
  through an `AuthenticationRequiredHandlerInterface` alias, `<firewall>#two_factor_required_answer`
  (`required_answer_name(firewall_name)`, public from the listener's module), so an
  `authentication_required_handler` may now be a service of any lifetime — a scoped one failed
  the build before. The listener asks for the
  required handler only for a failure that denies access; the firewall's access listener and the
  second-step authenticator still take it as built, on every request through the firewall.
- `TwoFactorExceptionListener` is no longer an `EventSubscriberInterface`: nothing subscribes it,
  and it has no `get_subscribed_events`. `denies_access(error)`, the check it answers by, is
  public from its module.

### xtr-security-webauthn

- `WebauthnAuthenticatorConfig` takes `default_target_path` and `always_use_default_target_path`:
  the `target_path` a sign-in no page was kept for answers, `/` before. `default_target_path` must
  be a path opening with one `/` or an absolute `http(s)` URL; any other value fails the build,
  since the page navigates to it. A value read from the environment is weighed when a request
  first builds the firewall, and fails every request through it if it is no target.
- The kept page is named only when it is on the request's own origin; a foreign one is removed
  and the answer names `default_target_path`.
- `success_answer` and `failure_answer` are answered through the family's wrappers, as every
  login's handlers are, registered as `<firewall>#webauthn_success_handler` and
  `<firewall>#webauthn_failure_handler` with the answer's own lifetime: through a shallow copy of
  the service, the success answer handed `default_target_path` and
  `always_use_default_target_path` through `set_options` and the firewall's name through
  `set_firewall_name`, the failure answer handed `{}`. An attribute the answer rebinds on itself
  is no longer seen on the service the container holds. The page kept for the return trip is
  left on the session for the success answer to follow — the family's
  `DefaultAuthenticationSuccessHandler` follows it; before, it was removed before the answer ran.

## To 7.12

7.12 answers a failure nothing answered inside the request lifecycle, so error pages get the
same response headers as every other page. Every package moves to 7.12 together; only the
changes below are ones you can observe.

### xtr-http-kernel

- An `Exception` raised before the response started, which no `ExceptionEvent` listener
  answered, is now answered by the lifecycle itself, then raised on as before — the server still
  logs it, and a test client that raises application exceptions still raises it. The response is
  the one the framework's own error handling would have sent: the traceback page when the
  application runs with `debug=True`, else the application's handler for `500` or `Exception` —
  the last registered — else plain `Internal Server Error`. Where it was sent from outside the
  lifecycle, it now goes through `ResponseEvent`: it carries the request id (`X-Request-Id`),
  `X-Debug-Token` when the profiler is on, and every header a response listener writes.
- Every `ResponseEvent` listener therefore now also runs on those 500s: the session is saved, the
  firewall's security context is stored, remember-me cookies are set or cleared, the
  trusted-device cookie is written, and the profiler collects the 500 at the response and names
  it on the response. Two-factor preparation is the one that holds back — see
  [xtr-security-two-factor](#xtr-security-two-factor) below. A listener that assumed a response
  event meant success checks `event.status_code`.
- The application's handler for `500` or `Exception` (`@app.exception_handler(Exception)`) now
  runs twice per failure: once inside the lifecycle, building the answer, and once more when the
  framework's outermost error handling sees the failure raised on — after `TerminateEvent`,
  outside the request's unit of work, its return value dropped because the response already
  left. Such a handler must not resolve scoped services, nor do anything it cannot do twice; to
  answer a failure inside the unit of work, exactly once, answer it from an `ExceptionEvent`
  listener. See
  [Failures nothing answered](packages/xtr-http-kernel/README.md#failures-nothing-answered).
- An enforced content security policy now applies to the debug traceback page as to any page:
  one allowing no inline style and script leaves it unstyled, every frame shown.
- A `RequestEvent` listener that raises, and a response a request listener answered with that
  raises — a built file served while its manifest is half-written, say — now fail as the
  application does: the failure is dispatched to `ExceptionEvent`, whose listeners may answer
  it, and one nothing answered gets the lifecycle's 500, with the headers above, before it is
  raised on. Before, the lifecycle announced neither, and both left as the framework's bare
  500. A request listener's own read past `max_body_size` is now announced to `ExceptionEvent`
  too, and is still answered 413.
- Unchanged: a cancellation, an interrupt or an exit, a failure once the response started, and
  an HTTP exception raised past the framework's handling of them — a read past `max_body_size`
  is still answered 413 — go on as they did.

### xtr-security-http

- A request that failed with nothing answering it now keeps the security state it reached, on the
  lifecycle's own 500: the firewall stores the request's token into the session — or removes it,
  after a logout or a deauthentication — and the session is saved. A fresh or rotated session is
  saved too, its cookie sent on the 500; before, the session such a request started was dropped.
- A remember-me cookie the request staged leaves on that 500 as well. A persistent series whose
  value the request spent sends the browser the new one; before, the browser kept presenting the
  spent value, which — without a token verifier accepting it — was read as a stolen cookie, the
  series dropped and the user signed out.
- `Firewall.on_request` takes the event alone: its `name` and `dispatcher` arguments are gone. A
  failure the chain raises now always goes on out of it, and the request lifecycle announces it
  on `ExceptionEvent` — once, so it is logged once — and sends what a listener answered; before,
  the firewall dispatched the exception event itself and set the answer on the `RequestEvent`.
  A served application sees the same answers. A test driving the firewall by hand, with a
  dispatcher but no lifecycle, now sees every failure raised: serve the request through
  `RequestLifecycleMiddleware` to have it answered.

### xtr-security-two-factor

- A provider asked to be prepared as the response is decided — with `prepare_on_login` or
  `prepare_on_access_denied` — is no longer prepared when the response is a server error, status
  500 or above, the lifecycle's own 500 included: a request that failed sends no code. The
  provider stays unprepared on the pending sign-in the session keeps, and the code form prepares
  it when it is shown.
- The trusted-device cookie a request staged leaves on the lifecycle's own 500, so the browser
  holds the validator its record was rotated to.

### xtr-asset

- New package. It gives the URLs of the files a frontend build wrote, from the build's manifest,
  the tags that load a Vite entry point, and hands out the built files from the application. It
  adds the `asset`, `asset_version`, `asset_integrity`, `entry_script_tags` and `entry_link_tags`
  functions to [xtr-jinja](packages/xtr-jinja/README.md) templates, and the `assets:check` and
  `debug:assets` commands. To add it to an application, follow
  [Use in an application](packages/xtr-asset/README.md#use-in-an-application).

### xtr-csp

- New package. It writes a content security policy, with a nonce for each request, and the other
  browser security headers on every response, error pages included, and receives violation
  reports. It adds the `csp_nonce` function and the `{% csp_script %}` and `{% csp_style %}` tags
  to [xtr-jinja](packages/xtr-jinja/README.md) templates. To add it to an application, follow
  [Use in an application](packages/xtr-csp/README.md#use-in-an-application).

### xtr-web-profiler

- The package now depends on [xtr-csp](packages/xtr-csp/README.md), which comes with it; its
  bundle does not, and need not be listed.
- `xtr_web_profiler.csp` is removed, with `ContentSecurityPolicyHandler`, `NonceGenerator`,
  `CSP_HEADERS`, `SCRIPT_NONCE_HEADER` and `STYLE_NONCE_HEADER`: the toolbar merges its nonce
  with `xtr_csp.Policy.merge_into` and makes it with `xtr_csp.NonceGenerator`. The bundle no
  longer registers either service, and `WebDebugToolbarMiddleware` and
  `WebDebugToolbarMiddlewareFactory` no longer take a `csp` argument, nor does the middleware have
  a `csp` property.
- The toolbar's script and style share one nonce. On a page whose policy xtr-csp's bundle sent
  with a nonce, that is the page's own, read from the request's state, so the policy names no
  second one; otherwise a fresh one, now 22 URL-safe characters where it was 32 hexadecimal ones.
- A redirect shown as a page by `intercept_redirects` now has the toolbar's nonce added to the
  policy it carries, as any page drawn into does; the toolbar on it was blocked before.

## To 7.11

7.11 adds xtr-jinja, the template environment and loader the packages render through, and
xtr-gotenberg, which makes PDFs and screenshots with a Gotenberg server. It names the templates a
package ships after its bundle, and the HTTP client now streams multipart uploads and can read an
answer once. Every package moves to 7.11 together; only the changes below are ones you can observe.

### xtr-jinja

- New package: templates rendered through one shared async `jinja2.Environment`, and its bundle,
  `JinjaBundle`, named `jinja`. Every active bundle has a namespace of its name —
  `@blog/post.html.j2` is `templates/post.html.j2` of the package whose bundle is `blog` — which a
  copy in the application's `templates/bundles/blog/` overrides; `@!blog/...` always reads the
  shipped file. It brings extensions and the `as_jinja_filter`, `as_jinja_function` and
  `as_jinja_test` decorators, template extensions for translation, serialization, workflows,
  security, CSRF tokens and the stopwatch, the `debug:jinja` and `lint:jinja` commands, compiled
  templates cached under `var/cache/<environment>/jinja`, and a `jinja` profiler panel. See
  [xtr-jinja](packages/xtr-jinja/README.md#use-in-an-application).

### xtr-dependency-injection

- `Bundle.get_path()` is new: the directory of the package a bundle ships in, where the files it
  ships beside its code are found. By default it is the directory of the top-level package the
  bundle class is defined in — the first directory of a namespace package — read from the
  imported package, never from disk; override it for a bundle whose files live elsewhere.
- The kernel publishes every active bundle's path as the parameter `kernel.bundles_metadata`,
  `{name: {"path": ...}}`, beside `kernel.bundles`. The paths are stored escaped, so a `%` in one
  is never read as a parameter reference. See
  [Helpers for bundles](packages/xtr-dependency-injection/README.md#helpers-for-bundles).
- A bundle whose package is in no directory — one defined in an interactive session — now fails
  the kernel build with a `BundleDefinitionError` saying so, where it built. Override `get_path`
  on such a bundle.
- `alias_by_priority(builder, tag, interface)` is exported from `xtr_dependency_injection` and
  `xtr_dependency_injection.compiler`: it aliases every service tagged `tag` under `interface`,
  by the tag's `priority`, and returns the qualifiers in that order, for a bundle's `process` to
  hand to the service collecting them. New only; its behaviour is unchanged.

### xtr-translation

- The translations a bundle ships are read from `translations/` under its `get_path()`, the
  directory `kernel.bundles_metadata` publishes. A bundle overriding `get_path` has them read from
  there, and a bundle in a namespace package — skipped before — now has them read from its first
  directory. Every other bundle reads the same directory as before.

### xtr-web-profiler

- The profiler's pages and panels render through the application's jinja environment. The bundle
  requires `JinjaBundle`, which is therefore active wherever the web profiler is, with its own
  defaults: templates under `<project>/templates`, compiled templates cached under
  `var/cache/<environment>/jinja`, the `debug:jinja` and `lint:jinja` commands where the console
  is active, and a `jinja` panel in the profiler. The pages see the environment's globals and
  extensions; a panel's blocks still fail on an undefined name, whatever the application's
  `strict_variables`.
- The package's templates are named `@web_profiler/<path>`, where they were
  `@xtr_web_profiler/<path>`: `@web_profiler/profiler/layout.html.j2`. An application changes one
  with a copy of the same path under `templates/bundles/web_profiler/`, and `@!web_profiler/...`
  names the shipped one, to extend it from the copy. See
  [Templates](packages/xtr-web-profiler/README.md#templates).
- `xtr_web_profiler.templating.TemplateLoader` and `create_environment` are removed, with their
  modules `template_loader` and `environment_factory`. The filters — `profiler_dump`,
  `format_bytes`, `format_ms`, `format_time` and `file_link` — come from `WebProfilerExtension`,
  new in `xtr_web_profiler.templating`, which also adds the function `dump(value)`.
  `format_bytes`, `format_ms`, `format_time` and `dump` are still exported there.
- `TemplateManager(environment, templates)` takes an async environment, built with
  `enable_async=True` — a synchronous one is refused with xtr-jinja's `LogicError` — and its
  `render` and `render_block` are coroutines. The toolbar middleware's `snippet` and
  `redirect_page` are coroutines too. Await them where you call them yourself.

### xtr-http-kernel

- The `template` attribute of the `http_kernel.data_collector` tag (`DATA_COLLECTOR_TAG`) is
  `"@<bundle name>/<path under the package's templates folder>"`, resolved by xtr-jinja, where it
  was `"@<import package>/<path>"`: `@shop/collector/cart.html.j2` is
  `templates/collector/cart.html.j2` of the package whose bundle is named `shop`, unless the
  application keeps a copy in `templates/bundles/shop/`. Only an active bundle has a namespace.
  A collector whose template is still named the old way makes the profiler's pages fail with
  `TemplateNotFoundError`: no alias for the old names is kept.
- The core panels — request, time, memory and the others the http kernel registers — are
  `@web_profiler/collector/<name>.html.j2`, where they were `@xtr_web_profiler/collector/...`.

### Every package shipping a panel

- The panels of xtr-cache, xtr-http-client, xtr-mailer, xtr-messenger, xtr-notifier, xtr-orm,
  xtr-security, xtr-serializer, xtr-translation and xtr-workflow are named after their bundle,
  where each was `@xtr_<package>/...`: `@cache/collector/cache.html.j2`,
  `@http_client/collector/http_client.html.j2`, `@mailer/...`, `@messenger/...`,
  `@notifier/...`, `@orm/...`, `@security/...`, `@serializer/...`, `@translation/...` and
  `@workflow/...`. Each imports the toolbar macro from `@web_profiler/...`. An application
  overrides any of them with a copy under `templates/bundles/<bundle name>/collector/`.
- A panel of your own renames its imports of `@xtr_web_profiler/...` to `@web_profiler/...` —
  `{% from "@web_profiler/profiler/toolbar_item.html.j2" import toolbar_item %}` — and the
  template its collector's tag names to `@<its bundle's name>/...`. A panel template the
  application keeps itself goes in its templates directory and is named without a namespace,
  `collector/cart.html.j2`. `debug:jinja <name>` shows which file a name reads, or the closest
  names when it reads none.

### xtr-maker

- The makers render through xtr-jinja: the bundle requires `JinjaBundle`, active wherever the
  maker is, and the package depends on xtr-jinja instead of Jinja2 directly. The code the makers
  write is unchanged.
- The shipped templates are `@maker/<path>` — `@maker/message/message.py.jinja` — and an
  application replaces one with a copy in `templates/bundles/maker/<path>`; `@!maker/<path>`
  always names the shipped one.
- `TemplateRenderer(loader)` takes the xtr-jinja `FilesystemLoader` it reads templates through,
  where `TemplateRenderer(template_dirs=())` took directories searched before the package's own.
  Its `render` takes a namespaced name, `@maker/...`: a name without a namespace is looked up in
  the loader's main namespace, which in an application is its templates directory.

### xtr-http-client-contracts

- `MultipartFile(content, filename, content_type=None)` is new: a file of any size in a `body`
  mapping, whose content is bytes, an `os.PathLike` path or an async iterable of bytes; any other
  content, a `bytearray` or a file object included, and a `content_type` holding a control
  character are refused with `InvalidArgumentError` when it is made. Several
  files go under one field as a list or a tuple of `MultipartFile`, one part each in the list's
  order; such a list holds files alone, and mixing one with a plain value is refused with
  `InvalidArgumentError`.
- A `body` mapping goes as `multipart/form-data` when the caller sets a `Content-Type` of
  `multipart/form-data; boundary=...`, even with no file among its values: the boundary is the
  one named, and every value is a part. A multipart content type naming no boundary asks for
  nothing. Until now such a mapping went url-encoded.
- `buffer` is a new request option, `True` by default: `False` has the response body read once,
  forward, off the network, and kept nowhere.
- `trace_masked_headers` is a new hint for `extra`: the names of headers a trace is to record as
  masked. A client that does not trace ignores it. See
  [Request options](packages/xtr-http-client-contracts/README.md#request-options).

### xtr-http-client

- A `body` mapping with a `MultipartFile`, a binary file object or a multipart `Content-Type` is
  written out as it is sent, never held. A path is read 64 KiB at a time off the event loop. The
  body declares a `Content-Length` when every part's size is known, as it is for bytes, paths and
  file objects that can seek, and goes chunked once an async iterable is among them. A path
  naming no file is refused with `InvalidArgumentError` before anything is sent.
- A form holding an async iterable, or a binary file object that cannot seek, is sent once:
  `RetryableHttpClient` makes a single attempt for it, and a 307 or 308 redirect, which repeats
  the body, fails with `TransportError`, through `NoPrivateNetworkHttpClient` too. Bytes, paths
  and file objects that can seek are read again from the start.
- A file whose size changed after the body was put together fails the transfer with
  `TransportError`, naming it and both sizes, instead of sending more or less than the declared
  `Content-Length`.
- `buffer=False` gives an answer whose body is read once, off the network, with no temporary file
  and nothing in memory beyond the piece handed over. `get_content()` and `to_array()` still
  read it whole while none of it has been read, and raise `TransportError` after; `rewind()`,
  `seek()` and `get_contents()` on its stream raise `RuntimeError`. `RetryableHttpClient`,
  `TraceableHttpClient` and the profiler panel never read such a body. `MockHttpClient` honours
  the option. See
  [Reading a large body once](packages/xtr-http-client/README.md#reading-a-large-body-once).
- `trace_masked_headers` is honoured: `TraceableHttpClient` records every header a request names
  in `extra={"trace_masked_headers": ("X-Signature",)}` as `"***"`, and the profiler panel as
  `******`, whatever the case of the names.
- A request that finds every connection of its pool held — by answers not yet read to their end
  nor closed, `buffer=False` ones above all — still gives up after its `timeout` (60 seconds by
  default) with `TransportTimeoutError`, but the error now names `max_host_connections` and what
  holds the connections instead of reading `PoolTimeout for "<url>".`; code matching the old
  message should match the type instead.

### xtr-gotenberg

- New package: PDFs and screenshots made by a Gotenberg 9 server, through a builder per route,
  and its bundle, `GotenbergBundle`, named `gotenberg`, which requires the HTTP client bundle.
  Results stream to a processor, so a large document never has to be held. Nothing changes for an
  application that does not install it. `uv run xtr-recipes recipes:add xtr-gotenberg` lists the
  bundle, writes `config/packages/gotenberg.py` and adds `GOTENBERG_DSN` to `.env`. See
  [xtr-gotenberg](packages/xtr-gotenberg/README.md#use-in-an-application).

## To 7.8

7.8 tells a remembered login from a proven one, and a sign-in still in progress from a finished
one, and its ID tokens say how the end-user signed in. Every package moves to 7.8 together; only
the changes below are ones you can observe.

### xtr-http-kernel

- `paths_by_endpoint` is new in `xtr_http_kernel.routing`: the path every route of an application
  is served at, keyed by the endpoint function it calls, prefixes applied. It moved here from
  xtr-security-oauth2-server, so any package can find a route of its own wherever a routes file
  moved or renamed it. See
  [Finding where a route is mounted](packages/xtr-http-kernel/README.md#finding-where-a-route-is-mounted).

### xtr-http-foundation

- `client_address(request)` is new: the address the server accepted the request from, or an empty
  string when it reported nothing readable. The security family's client-key, login-throttling and
  IP-whitelist readers now share it instead of each keeping a private copy.

### xtr-orm

- `own_unit_session(scope_factory, connection)` is new: work that serves the whole application —
  a stored repository, a sweeper — opens with it a unit of work of its own, never the request's,
  and is handed that unit's session on the connection, the same one the connection registry
  returns within the unit. Its keyword-only `primary=True` sends the unit's reads to the
  primary even before any write, for work that must see the latest committed state — a count
  guarded by a lock, a lookup deciding whether to sign a session out — where a replica could
  answer with a state already stale; the default reads where the connection routes, as before.
- `UtcDateTime` is new: the column an instant is stored in, in UTC whatever the database keeps —
  a naive instant is refused with `InvalidArgumentError`, a stored one read back as UTC.
- `mapped_table(model)` and `columns(table, fields)` are new: the table a model was mapped to —
  where a repository names its conditions' columns, whichever table an application mapped its own
  class to — and the pairing of each attribute with the column keeping it.
- `MappingDriver` is new with them: the driver a library that ships models maps them through, one
  table per model under a prefix, skipping every model whose configured class is another's. It is
  handed one `ModelMapping` per model — the shipped model, the class configured for it, the
  table's name, what builds it, and where each attribute lives — and `refusal`, the error a second
  deployment mapping a shipped model onto another table is refused with, so a library keeps
  raising its own. `load_metadata` is idempotent and `_dispose` unmaps only what the driver
  installed, exactly as the drivers that already did this by hand behaved; the security family's
  own drivers now share it instead of each keeping a copy.

### xtr-security

- A firewall's login throttling is handed the clock bundle's clock: a refused attempt is told the
  minutes to wait as that clock measures them — a frozen `MockClock` included — where the system
  clock measured them, and the counts are read on it rather than on whatever clock is in force.
  With the lock bundle active, both counts now lock through its default `LockFactory`, as
  documented, where they locked within one process only: servers sharing the counters' storage
  count one attempt at a time.
- Remember-me cookies, login links and the OIDC login are handed the clock bundle's clock too,
  where they read the system clock: a cookie's or a link's expiry is set and checked on it, and
  the OIDC login reads its ID and logout tokens, verifies their signatures, refreshes its tokens,
  dates a signed client assertion and mints its tokens on it — a frozen `MockClock` included.
- An application whose OIDC login carries a `token_generator` builds with a console active,
  where the build failed naming `OidcTokenGenerateCommand.generators`: the
  `security:oidc:generate-token` command asked for its generators in a shape the container does
  not fill. It is now built with every firewall's generator and, with the clock bundle active,
  that bundle's clock, which an offset `--not-before` (`-5 minutes`) is counted from as the
  token's `iat` and `exp` are.

### xtr-security-core

- `AuthenticationTrustResolver.is_remember_me(token)` answers `True` for a `RememberMeToken`,
  where it answered `False` for every token. A login a remember-me cookie re-established is
  therefore no longer fully authenticated: `IS_AUTHENTICATED_FULLY` and the two recency
  attributes are refused it, while `IS_AUTHENTICATED_REMEMBERED`, `IS_REMEMBERED` and
  `IS_AUTHENTICATED` are granted, and the firewall's exception listener sends it to the entry
  point instead of refusing it with a `403`. Guard a page a remembered caller must still reach
  with `IS_AUTHENTICATED_REMEMBERED` or a role rather than `IS_AUTHENTICATED_FULLY`; a resolver
  of your own overriding `is_remember_me` keeps deciding as it did.
- `AuthenticationMethod.PROOF_OF_POSSESSION` is new: `pop`, the proof of possession of a key
  whether hardware- or software-secured is left open, as OpenID Connect EAP ACR Values 1.0
  registered it beside RFC 8176's methods. An authenticator that proves a key is held but cannot
  tell where the key lives records it rather than `hwk` or `swk`.

### xtr-security-http

- `AuthenticationTokenCreatedEvent` carries the request the login arrived with: an optional
  third argument, read back through `get_request()`. The authenticator manager passes it on both
  paths that create a token — a request-driven login and `authenticate_user` — so a listener that
  must decide what comes next for this very request no longer has to find the request elsewhere.
  Nothing breaks: an event built with the two arguments it took before still builds, and its
  request reads `None`.
- `OidcTokenGenerateCommand` takes its generators as a `Mapping[Hashable, OidcTokenGenerator]`,
  the collection the container fills, where it took a `Mapping[str, OidcTokenGenerator]` the
  container could not. A mapping written in the call still type-checks; one held in a variable
  typed `dict[str, OidcTokenGenerator]` is refused by a type checker until it is typed
  `dict[Hashable, OidcTokenGenerator]`. A refusal lists each firewall as its key reads in
  `str()`.
- `xtr_security_http.util` gains the helpers a route of your own answers and guards with:
  `json_answer`, `json_response`, `written_as_json`, `uncached` and `UNCACHED` (JSON answers kept
  out of every cache), `media_type_of` and `wants_json`, `is_unforged` and `DEFAULT_CSRF_HEADER`
  (the forgery check: exact `application/json`, or a validated token), and `with_state_bag`. New
  only; nothing that exists changes. See
  [Helpers for routes of your own](packages/xtr-security-http/README.md#helpers-for-routes-of-your-own).
- `xtr_security_http.util` also publishes the base64url pair — `base64url`, the writer of unpadded
  base64url, and `decoded_base64url`, its strict reader (text holding any character outside the
  alphabet, padding anywhere but at its end, or a length no encoding has reads `None`), with
  `BASE64URL`, the alphabet itself — and `client_key`, the client a request is counted as: its
  IPv4 address, its IPv6 /64 (an IPv4-mapped one read as the IPv4 address it carries), or one
  shared key when the server reported nothing readable. The family's own packages read these
  published helpers now, their private copies removed. New only; nothing that exists changes.
- `FactorChangeGuardInterface`, `FactorChangeStanding` and `RecencyFactorChangeGuard` are new in
  `xtr_security_http.authentication`, and `FactorChangedEvent` in `xtr_security_http.event`: the
  guard every package weighs a change of a user's factors with, and the event announcing one.
  Register a guard of your own from a bundle's `load_extension` as a factory returning
  `FactorChangeGuardInterface` — never as an alias of it, never from `process`. See
  [Changing what protects an account](packages/xtr-security-http/README.md#changing-what-protects-an-account).

### xtr-security-openid-connect-server

- The prompt step and `stamp_auth_time` read the login firewall's token through the application's
  `AuthenticationTrustResolverInterface`: an end-user is signed in when the token is fully
  authenticated or remembered, and a sign-in is still in progress when it is authenticated short
  of that — a second step after the password still to take. Such a sign-in now answers
  `prompt=none` with `login_required`, where it went on to the code; `prompt=login`, and a
  `max_age` its newest proof is older than, abandon it — the token is cleared — before sending to
  the login page; and it states no `auth_time`. The shipped resolver calls no token a sign-in in
  progress, so only a deployment whose resolver does sees a difference.
- When `prompt=login` or an exceeded `max_age` sends the end-user to the login page, the session
  is marked: `SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE` holds
  `RE_AUTHENTICATION_PROMPT_LOGIN` or `RE_AUTHENTICATION_MAX_AGE`, new in
  `xtr_security_openid_connect_server.prompt`, until the login succeeds. A login page reading
  `AuthenticationUtils.get_re_authentication_attribute()` now finds one of them there, where it
  found nothing.
- `OpenIdPromptListener` takes a required keyword argument, `trust_resolver`. The bundle hands it
  the application's resolver; a step built by hand passes one.
- The ID token states `amr`, the methods the signed-in end-user proved: every method on the
  firewall's token but the unspecified `*`, sorted; when the request carried a `max_age`, only
  those proven within it; and `mfa` beside them when they prove factors of two kinds, or one of
  them already says `mfa`. A sign-in proving no named method — one an access token establishes, a
  remembered one — states none, and the discovery document's `claims_supported` names `amr`.
  `OpenIdAuthorizationRequest` holds the methods (`get_amr`, `set_amr`), the authorization code
  seals them, and `IdTokenResponse.set_identity` takes them as a keyword-only `amr`; a code sealed
  before the upgrade still redeems, its ID token stating no `amr`.
- `pop`, the proof of possession of a key, counts as something the end-user holds when `amr`
  weighs whether a sign-in proved factors of two kinds: with `pwd` it adds `mfa`, with `otp` it
  does not — both are possession.
- `stamp_auth_time` is handed the trust resolver and the clock beside the security facade. The
  dispatcher fills them from the container; a call made by hand passes them.
- `max_age=0` asks what `prompt=login` asks, as OpenID Connect Core's errata reads it: the
  end-user signs in again whenever they last did, `prompt=none` beside it is answered
  `login_required`, and the request kept to return to leaves `max_age` out. A sign-in made in the
  same second as the request read as fresh enough for it, and went on to the code.
- On the way back from a sign-in the client demanded — `prompt=login`, `max_age=0`, or a
  `max_age` exceeded — the ID token's `amr` names only the methods proven since the demand, and
  its `auth_time` is the newest of them. A method proven at an earlier sign-in and carried over to
  the token — a one-time password an hour before, say — was listed beside the password just typed
  again, and made the list `mfa`. The session keeps the demand beside the request to return to;
  reaching that request without signing in again now sends the end-user back to the login page,
  where it went on to the code with the earlier sign-in.
- `ReAuthenticationDemand` is new, exported from the package: what a request returning from a
  demanded sign-in carries. `stamp_auth_time` takes it as a fifth parameter,
  `re_authentication_demand`, and `OpenIdPromptListener` as a required keyword argument of the
  same name. The bundle registers one per request and hands it to both; a call made by hand, and a
  step built by hand, pass one.

### xtr-security-oauth2-server

- `/authorize` asks the application's `AuthenticationTrustResolverInterface` about the token it
  finds: a sign-in authenticated yet neither fully authenticated nor remembered — one with a
  second step still to take — is answered `access_denied` and nobody is asked for consent, where
  it was asked like a signed-in resource owner. The shipped resolver calls no token that, so only
  a deployment whose resolver does sees a difference.
- `AuthorizationController` takes a required `trust_resolver` after `security`. The bundle hands
  it the application's resolver; a controller built by hand passes one.
- `paths_by_endpoint` lives in `xtr_http_kernel.routing`, and
  `xtr_security_oauth2_server.routing` still exports it, the same function. The module
  `xtr_security_oauth2_server.routing.mounted_paths` is gone: import the function from either
  package instead.
- The stored managers and the credentials revoker open their units of work through xtr-orm's
  `own_unit_session`, and the tables' instants are stored through its `UtcDateTime` — internal;
  no public name of the managers changed. `persistence.type` no longer exports `UtcDateTime`
  (import it from `xtr_orm`), and a revision an application generated before the move names
  `xtr_security_oauth2_server.persistence.type.utc_datetime`, a module this package no longer
  ships: write `xtr_orm.utc_datetime` in its place — the type behaves the same — or diff the
  revision again.
- The mapping scaffolding this package kept a private copy of moved to xtr-orm beside it: import
  `mapped_table` from `xtr_orm` — `persistence.mapping.mapped_table` is gone — and `columns`
  likewise. Internal; no behaviour changed, and the driver keeps its own shape.

## To 7.7

7.7 measures what building the kernel costs and keeps the costliest step from one start to the
next. Every package moves to 7.7 together; only the changes below are ones you can observe.

### xtr-dependency-injection

- Every build outside the `test` environment keeps the engine's compiled factory code in
  `var/cache/<environment>/container/factories.<interpreter>.bin`, and the next build loads it
  instead of compiling again. Each entry is keyed by the source it was compiled from, so the
  file never needs clearing by hand; a damaged file is ignored and written again. A directory
  that cannot be written leaves the build uncached, never failed: keep `var/` writable, or
  write the file at image build by running any command once, `cache:warmup` say. See
  [Factory code cache](packages/xtr-dependency-injection/README.md#factory-code-cache) and the
  [deployment guide](docs/guides/deployment.md).
- `KernelReport` gains `boot`, a `BootReport`: every phase of the build as a `BootPhase`
  with its duration and the modules loaded, the peak memory, and a `FactoryCodeReport` of how
  many factories the build loaded and compiled. `render("boot")` prints it. See
  [Diagnostics](packages/xtr-dependency-injection/README.md#diagnostics).
- The testing plugin keeps the factory code of the kernels a suite builds for other
  environments in the session's temporary directory (the `xtr_factory_code_root` fixture), so a
  suite leaves nothing in the project.

### xtr-console

- New `debug:boot` command: the boot report of the build it runs in.

### xtr-cli

- The README of a new application gains a *Deploy* section: compile bytecode at image build
  and keep `var/` writable.

## To 7.6

7.6 adds translation and the request's locale. Every package moves to 7.6 together; only the
changes below are ones you can observe.

### xtr-translation, xtr-translation-contracts

- New packages: a translator over catalogue files, its bundle and its commands. See
  [xtr-translation](packages/xtr-translation/README.md#use-in-an-application).

### xtr-http-kernel

- Each request now has a locale, kept on its state bag as `locale` and told to every service
  implementing `LocaleAwareInterface`: `HttpKernelConfig` gains `default_locale` (`"en"`),
  `enabled_locales`, `set_locale_from_accept_language` and `set_content_language_from_locale`,
  both off by default. `RouteLocale()` names it from a route's `_locale` path parameter. Nothing
  changes for an application that sets none of them.

### xtr-http-foundation

- xtr-http-foundation gains `AcceptHeader`, `AcceptHeaderItem`, `languages(request)` and
  `preferred_language(request, locales)`, reading what a request's `Accept-Language` asks for.

### xtr-security, xtr-security-http, xtr-security-jwt, xtr-security-oauth2-server

- A failed JSON login now answers `{"error": <public message>}` — the error's message key with
  its parameters filled in — where it answered the error's internal message before.
- A refused JWT or OAuth2 access token's body fills the message's parameters in too: a client
  that read `%minutes%` there now reads the number.
- A failed access-token request's body is now
  `{"error": "invalid_token", "error_description": <public message>}`; it carried `error`
  alone before. `WWW-Authenticate`'s `error_description` carries the message key itself, its
  parameters unfilled, so the header stays Latin-1 whatever the translation.
- The JWT payload error's key no longer holds the claim name: it reads
  `Unable to find key "%key%" in the token payload.`, the claim in its message data. The
  rendered text is unchanged.
- With `TranslationBundle` listed beside the security bundle (and xtr-translation's `xliff`
  extra installed), these messages are answered in the request's locale, from the translations
  xtr-security-core now ships.
- New runtime dependencies: xtr-http-kernel now requires xtr-http-foundation and
  xtr-translation-contracts; xtr-security, xtr-security-http, xtr-security-jwt and
  xtr-security-oauth2-server require xtr-translation-contracts. The contracts carry interfaces
  only — no translator is installed with them.

## To 7.5

7.5 adds the http kernel's OpenAPI export. Every package moves to 7.5 together; only the change
below is one you can observe.

### xtr-http-kernel

- `api:openapi:export` writes the application's OpenAPI description as JSON, to standard output
  or with `-o PATH` to a file. `-y`/`--yaml` writes YAML and needs PyYAML: install
  `xtr-http-kernel[yaml]`. `--api-gateway` reshapes it for an Amazon API Gateway import and
  `--filter-tags TAG` keeps the operations of the tags named. Like the router commands, it reads
  the application from `--app` or `HttpKernelConfig.app`.

## To 7.4

7.4 adds the console's environment options. Every package moves to 7.4 together; only the
changes below are ones you can observe.

### xtr-console

- An application run by a kernel takes `-e`/`--env` and `--no-debug`, anywhere on the command
  line: they choose the kernel, so call `use_environment_options()` first in the console entry
  point, before the environment files load and the kernel is built. Without it, a run asking for
  another environment than the kernel's is refused with `INVALID` rather than run against the
  wrong one. `-e`, `--env` and `--no-debug` are now global options, so a command can no longer
  declare them.
- Help lays its sections out as `list` does: each title starts the line, a namespace one column
  in, entries two columns in. A test matching a section title reads `Options:` and
  `Available commands:` now.

### xtr-dependency-injection

- A `ServiceLocator[T]` a class asks for on its `__call__` — a command's or a handler's
  parameter — is provided even when nothing is registered under `T`: it is empty, where the
  call used to fail with an unknown dependency. `orm:fixtures:load` in an application without
  fixtures now says it found none.

## To 7.3

7.3 adds the recipes' upgrade command and tightens what each package requires of its siblings.
Every package moves to 7.3 together; only the changes below are ones you can observe.

### Every package

- A package requires each sibling from the minor version it is released at, up to the next major:
  `xtr-messenger` 7.3.0 requires `xtr-logging-contracts>=7.3,<8`, where 7.2 asked for `>=7.0,<8`.
  A lock can no longer keep an older sibling beside a newer package — `xtr-messenger[amqp]` 7.2
  beside `xtr-amqp-messenger` 7.1, whose transports `messenger:setup-transports` could not set up.
  An application still requires the packages by major.

### xtr-recipes

- `recipes:upgrade` runs `uv lock` with an `--upgrade-package` for every `xtr-*` package installed
  in the project's environment, then syncs the recipes afresh: one command moves them all to their
  newest release. Run it rather than upgrading one xtr package at a time.

### xtr-console

- `list <namespace>` lists a nested namespace too: `list orm:migrations` shows the
  `orm:migrations:*` commands, where it used to report no commands in that namespace.

## To 7.2

7.2 adds the console's about command, the orm's two schema commands and the xtr-orm-fixtures
package. Every package moves to 7.2 together; only the packages below change anything you can
observe.

### xtr-orm

- The console gains two commands, seventeen in all. `orm:schema:update` brings the database
  schema to the table definitions without a revision — `--dump-sql` prints the statements,
  `--force` runs them, and with neither the command only describes them and exits 1 — and
  `orm:schema:validate` exits 1 when the mapping does not validate, 2 when the schema differs
  from the table definitions and 3 for both. Tables the database has but the definitions do not
  are dropped by an update; `MigrationsConfig.include_object` keeps them. Neither command writes
  a revision or records anything: the migration history stays the way to production.
- `Migrator.compare()` returns what differs as a `SchemaComparison` — `is_empty`, `changes`,
  `dropped_tables` — and `Migrator.apply()` and `apply_sql()` run or render it. A connection
  whose table definitions hold no table is refused: comparing against empty definitions would
  drop everything.
- Every refusal of the migration tooling arrives as `MigrationError`. A `ValueError` raised
  while a comparison or a revision read runs — alembic's duplicate-table-key refusal, or one
  from a hook — used to escape raw, and now carries its message in the error the package
  documents.

### xtr-console

- `about` shows the project at a glance: its directories, environment, locale and timezone, and
  the versions it runs on.

### xtr-dependency-injection

- The kernel takes a `log_dir` parameter: `var/log` in the project, where every environment's
  logs go; nothing is created until something writes.
- Where a listed bundle is not active, a module needing a package that is not installed is set
  aside in a namespace of its own instead of failing the import of its module tree; a set-aside
  module is refused to every import.

### xtr-orm-fixtures

- New package, development-only: a database seeded from fixture classes — ordered, grouped and
  sharing references — loaded in one transaction after an emptying in foreign-key order.

## To 7.1

7.1 adds the messenger's console commands for transports and failed messages, and has workers
send a message that failed for good to the configured failure transport. Every package moves to
7.1 together; only the packages below change anything you can observe.

### xtr-messenger

- `failure_transport` — on `MessageBusConfig`, or on a `TransportConfig` — now moves messages.
  Once a message's last attempt fails, the worker sends it to the failure transport configured
  for its transport, stamped with a `SentToFailureTransportStamp`, and acknowledges the original;
  before, it only told the `messenger:failed:*` commands where to look and the transport kept the
  message its own way. That send and the acknowledgement are two steps: a crash between them
  leaves the message in both places, so a handler reading the failure transport must be
  idempotent, as every handler already must. Leave `failure_transport` unset to keep the old
  behaviour.
- A message that failed in a failure transport — consumed there, or retried from it — is never
  sent on to another one, whatever the configuration: it stays where it is.
- Only a configured transport has a failure transport. A receiver registered on its own — the
  scheduler's — keeps rejecting what fails, as before.
- A receiver that is not a `RetryingReceiverInterface` has every failure treated as final, so
  with a failure transport configured its first failure is moved there. Implement `will_retry`
  on a receiver that retries a rejected message itself.
- `WorkerProvidingInterface.worker()` is unchanged. An adapter whose worker should send final
  failures on implements the new `FailureTransportWorkerProvidingInterface`; one that does not
  keeps working, its final failures staying with the broker, and `WorkerFactory` logs a warning
  on `messenger` when its group has a failure transport.
- `WorkerFactory.close_publishers()` closes what sending to a failure transport, or a redispatch,
  opened; call it once a worker run without a container is done.

### xtr-amqp-messenger

- Delays need no plugin. The `delay` setting (`auto`, `native`, `queue`, `plugin`) replaces
  `delayed_message_exchange_plugin`, which still reads: `true` is `delay=plugin`, `false` is
  `delay=auto`. By default (`auto`) a delayed message waits natively on RabbitMQ 4.4 and later
  quorum queues and in a delay queue of its own otherwise, so an application relying on the
  plugin by default now uses the queue or native mode — set `delay=plugin` to keep the plugin. A
  delayed send is never refused any more.
- `AmqpTransportFactory.create()` returns `AmqpTransport` objects, not `TaskiqSender` ones: an
  `isinstance(..., TaskiqSender)` check no longer matches. `AmqpTransport` reads `broker`,
  `queue` and `serializer` as the sender did, and the sender itself is `.sender`.
- With a failure transport configured, a message out of attempts goes there instead of
  `taskiq.dlq`; a delivery that cannot be decoded still goes to `taskiq.dlq`.

### xtr-orm-messenger

- With a failure transport configured for an `orm://` transport, a message out of attempts is
  sent there and its row deleted — a new row in the failure transport, with a new id — instead of
  being moved to `failure_queue` in one update. Without one, it is moved to `failure_queue` as
  before.

## To 7.0

7.0 makes every unit of work — a request, a message, a command — keep its own state when several
run at once, closes the races that let a burst of requests slip past a check, and turns on safer
defaults. Every package moves to 7.0 together. Below, each package lists what can change for an
application or a library built on it, and how to keep the old behaviour where that is still
possible. A package not listed changes nothing you can observe.

No package ships a database migration for 7.0: no table gains or loses a column.

### Every package

- Python 3.14.4 or later is required (`requires-python = ">=3.14.4"`). Python 3.14.0 to 3.14.3
  are left out: their email header folding never returns for some subjects — words mixed with
  long runs of spaces — which would hang xtr-mime and everything that sends mail through it.
- `typing-extensions` is no longer a dependency of any package. Import `override`, `Self`,
  `TypeIs`, `Unpack` and `TypedDict` from `typing`; xtr-maker's generated code does.
- Type aliases are `type` statements and generics declare their type parameters inline. An alias
  a package exports — `Callback`, `ZonedDateTime`, `Policy`, `StorageAttributes`, a
  configuration's entry types — is now a `typing.TypeAliasType`: annotations and pydantic read it
  as before, but code that took it apart at run time reads `Alias.__value__` instead
  (`get_args(Policy.__value__)`). `Injected` and `NormalizedValue` stay plain aliases: the first
  is the marker the container, wireup and the web framework read, the second is pydantic's own
  `JsonValue`.
- Every module-level type variable is gone, each package's generics declaring theirs inline. None
  was exported, but those not named with a leading underscore could be imported: among them
  `xtr_console.decorator.as_command.CommandT`,
  `xtr_workflow.decorator.workflow_listener_declaration.ListenerT`,
  `xtr_dependency_injection.bundle.bundle.ConfigT`, `xtr_messenger.envelope.StampT`,
  `xtr_storage.directory_listing.PathT`, the `T_co` of `xtr_service_contracts`'
  `service_provider_interface` and `service_collection_interface`, the `R` of xtr-webhook's
  `request_parser_interface`, `abstract_request_parser` and `webhook_controller`, and the `T`,
  `F`, `D`, `B`, `P` and `M` of the decorator modules. Code that imported one declares its own.
- Third-party dependencies need at least the first release that supports Python 3.14, and that
  every package's tests pass on:

  | Dependency | Was | Now | Used by |
  |---|---|---|---|
  | `aio-pika` | 9.4 | 9.6 | xtr-amqp-messenger |
  | `aiosmtplib` | 5.1 | 5.1.3 | xtr-mailer — earlier releases let a line break into a command and whitespace into the local hostname |
  | `anyio` | 4.0 | 4.10 | the development groups, and xtr-http-client-contracts `testing` |
  | `asyncmy` | 0.2.9 | 0.2.12 | xtr-orm `mysql` |
  | `asyncpg` | 0.29 | 0.31 | xtr-orm `postgres` |
  | `cryptography` | 43, 45 | 46 | xtr-mime `dkim` and `smime`, xtr-recipes |
  | `email-validator` | 2.3 | 2.4 | xtr-mime |
  | `fastapi` | 0.121.3 | 0.143.1 | xtr-dependency-injection `fastapi`, as every package serving requests already required |
  | `idna` | 3.10 | 3.11 | xtr-mime, and xtr-http-client, which now depends on it |
  | `libcst` | 1.4 | 1.8.6 | xtr-maker |
  | `msgspec` | 0.18 | 0.20 | xtr-logging, xtr-orm-messenger |
  | `pydantic-settings` | 2.4 | 2.12 | xtr-dotenv |
  | `pynacl` | 1.5 | 1.6 | xtr-cache `sodium` |
  | `python-dotenv` | 1.0 | 1.2.2 | xtr-dotenv |
  | `python-multipart` | 0.0.9, 0.0.18 | 0.0.21 | xtr-http-kernel, xtr-security-oauth2-server, xtr-security-openid-connect-server |
  | `redis` | 5.0 | 7.1 | xtr-cache, xtr-lock and xtr-rate-limiter `redis` |
  | `rich` | 13.6 | 15.0 | xtr-console — earlier releases warn instead of answering empty when a hidden question meets input that has ended |
  | `sqlalchemy` | 2.0.41 | 2.0.52 | xtr-orm, xtr-orm-messenger, xtr-ai-orm-conversation-store |
  | `starlette` | 1.3.1 | 1.6 | xtr-security-http, as xtr-http-kernel already required |
  | `taskiq-aio-pika` | 0.6.0 | 0.6.1 | xtr-amqp-messenger |

  Every other floor already supported Python 3.14 and stays as it was.
- Every library runs on asyncio, through the standard library alone. `anyio` is no longer a
  dependency of xtr-clock, xtr-dotenv, xtr-http-client, xtr-security-http,
  xtr-security-oauth2-server, xtr-ai or xtr-amqp-messenger, so xtr-clock depends on nothing. An
  application that imports `anyio` itself declares it; most still receive it from httpx, the web
  framework or pydantic-ai.

### xtr-dependency-injection

- `Kernel(concurrent_scoped_access=...)` defaults to `True`, and `create_container()` compiles the
  same way: two tasks of one unit asking for the same scoped service get one instance. Passing
  `concurrent_scoped_access=True` is no longer needed.
- A `bind_callable` call made outside any unit of work now opens a unit of its own for the call,
  so its scoped services are built for that call and closed after it.
- A unit's container refuses to resolve once its unit has exited (`UnitOfWorkClosedError`), and
  every container refuses once its kernel has shut down (`KernelShutDownError`).
- Closing a unit is shielded from cancellation and bounded at 30 seconds
  (`ScopeTeardownTimeoutError` when nothing else is being raised). A cleanup that fails after a
  clean unit raises an `ExceptionGroup` of what failed, no longer wireup's `ContainerCloseError`.
  A failing or hung cleanup while the unit raised is a
  note on the unit's own error, and is also logged once as a warning on the
  `xtr_dependency_injection` standard-library logger.
- Shutting a kernel down waits up to 30 seconds for the units still open, after the shutdown hooks
  and before the bundles shut down.
- Only built singletons are reset between messages (`kernel.reset`); scoped and transient services
  end with their unit, so they need no `__weakref__` and are no longer tracked.
- State kept for one unit belongs to a `UnitParticipantInterface` participant (tag
  `kernel.unit_participant`); a context variable that must not reach a new connection is
  registered with `register_detached_variable` (`DetachedVariableConflictError` when registered
  twice with different values). `open_unit_of(container)` and `detached_context()` are new.
- In a debug kernel, a singleton factory reading `current_unit_of_work()` or `current_connection()`
  raises `UnitReadDuringSingletonBuildError`.
- A note about a failed rollback after a failed boot, or about a failed cleanup, names an error
  that cannot be printed as `[unprintable module.Class]` instead of replacing the error.
- Every annotation the container reads means what a `type` alias in it stands for: a
  constructor's or a factory's parameters and a factory's return — plain, async or a generator —,
  a bound callable's parameters (a command, a message handler, an event listener) and the
  signature handed to `bind_callable`, a hook's, a served route's injected parameters, a
  `@configure` function's, and an `AliasOf` field. An alias may stand alone
  (`type Mailer = Smtp`), be chained, be applied to arguments (`type Qualified[T] = Annotated[T,
  Target("smtp")]`), hold a marker (`type Db = Injected[AsyncSession]`) or sit inside one
  (`Injected[Mailer]`, `Sequence[Mailer]`, `ServiceLocator[Mailer]`, `Mailer | None`). Before, an
  alias named a service nothing registered, a factory returning one failed the build, and a
  bound callable left a parameter marked through an alias unfilled. An annotation holding no alias
  reads exactly as before. A type passed as a value — `container.get(Mailer)` with `Mailer` an
  alias — is still not expanded: name the class.
- A marker on a member of a union — `Injected[T] | None`, `Annotated[T, Target("x")] | None` — is
  honoured on a bound callable too, as `is_container_supplied()` already reported: the parameter is
  filled with the optional service, where it was left for the caller to pass.

### xtr-service-contracts

- `UnitParticipantInterface` is new: `unit_began()` and `unit_ended(token)`.

### xtr-http-kernel

- `LogUnitListener` is removed: the log unit of a request comes from xtr-logging's
  `LogUnitParticipant`, which the logging bundle registers.
- `setup()` serves every connection in a detached context, so nothing a library keeps for one
  request reaches the next request on the same connection. A server's `--reset-contextvars` (or
  `reset_contextvars=True`) is needed only for the application's own context variables.
  Middleware added after `setup()` runs outside the request's unit of work.
- Every request finishes, whatever ends it: one `ResponseEvent` per request, `FinishRequestEvent`
  on every path, and the terminate step bounded at 30 seconds, in its own task.
- `HttpKernelConfig.max_body_size` defaults to 10 MiB; a larger body is answered `413` before the
  application sees it. Set it to `None` to lift the limit, or raise it per route.
- `HttpKernelConfig.trusted_hosts` (empty by default) refuses any other `Host` with a `400` before
  the lifecycle. A malformed `Host` no longer fails the request.
- A `4xx` exception is logged at `INFO`, not `ERROR`.
- `starlette>=1.6` is required.

### xtr-http-foundation

- Session storage: `write(session_id, data, ttl, *, must_exist=False) -> bool`; a write to an
  entry that must exist but is gone is refused, and a destroyed session is never written back.
- Only an id of the generated length (48 hexadecimal characters) is reattached; any other cookie
  value starts a new session.
- `SessionCookieConfig.secure` defaults to unset: the cookie is `Secure` over https and not over
  plain http. `secure=False` keeps it insecure everywhere. A `__Host-` or `__Secure-` name, or
  `samesite="none"`, refuses an insecure cookie.
- A session starts once per request, however many tasks read it at once.

### xtr-security

- A stateful firewall's logout and switch-user ask for a CSRF token by default (`enable_csrf`
  unset means "on for stateful firewalls"). Render their URLs through the generators, or set
  `enable_csrf=False` to keep the old behaviour.
- A saved target from another origin is dropped after login; a path matcher strips `root_path`
  on a segment boundary only.
- `LoginLinkConfig.max_uses` (unset by default) limits how often one login link logs in.
- An `InMemoryUserProviderConfig` reads the `env(...)` placeholders in its users — a password
  hash, a role — from the environment, where the users carried the placeholders' text and no
  login could succeed. A user table holding a placeholder is checked when the provider is first
  built, against the values read; one holding none is still checked when the container is built.
- Successful logins count against the per-IP login limit, so a burst of requests cannot slip past
  it; the local per-user count is reset by a success, the per-IP count is not refunded.
- Remember-me cookies are `Secure` over https by default (`RememberMeConfig(secure=False)` keeps
  them insecure).
- With the logging bundle active, the oauth2 and userinfo token handlers write the failures their
  server explains to the application's logger; with the clock bundle active, introspected times
  are judged by the application's clock. Authenticator factories now receive the real container
  builder instead of `None`.
- `Kernel(concurrent_scoped_access=True)` is no longer a step of this bundle's setup: it is the
  default.

### xtr-security-core

- `TokenProviderInterface.update_token(series, expected_value, token_value, last_used) -> bool` is
  conditional: it writes only while the stored value is still `expected_value`, so two requests
  rotating one remember-me token at once rotate it once.

### xtr-security-http

- The remember-me handler rotates a token once under concurrent requests, and a losing rotation
  stages no cookie.
- The access-token handlers name an error that cannot be printed by its class.
- Passwords are hashed and verified on the event loop's default thread pool, which holds
  `min(32, CPUs + 4)` threads, rather than on a pool of 40 shared with synchronous endpoints. On a
  small host fewer hashes run at once under a burst of logins; give the loop a larger pool with
  `loop.set_default_executor(ThreadPoolExecutor(max_workers=...))` where that matters.

### xtr-security-oauth2-server-core and xtr-security-oauth2-server

- Client secrets are hashed and verified on the event loop's default thread pool, as
  [xtr-security-http](#xtr-security-http) describes for passwords.

- Two concurrent redemptions of one authorization code, or one device code, issue one pair of
  tokens. `DeviceCodeRepositoryInterface.revoke_device_code` returns whether it won, and gains
  `record_device_code_decision` and `record_device_code_poll`, each a conditional write returning a
  `bool`. Device flows in progress during the upgrade fail once.
- A spent or foreign device code is answered `invalid_grant`.
- Basic client credentials are form-decoded (`%` and `+`); Basic and body credentials together
  are refused; a public client cannot introspect; `invalid_grant` carries no hint.
- A custom response type implements `set_refresh_token_scopes`; a narrowed refresh keeps the
  original scopes on the next refresh token.
- A password grant for a user named like the client it goes through issues no token.
- Every authorization redirect carries `iss`; `make_redirect_uri` needs `set_private_key`. An
  unregistered scope is refused at `/authorize` with `invalid_scope`. A stored redirect URI with a
  fragment no longer loads: register it without one.

### xtr-security-openid-connect-server

- The build refuses an HMAC ID-token algorithm, and a login firewall that does not list
  `PROMPT_LISTENER`.
- `login_required` and `consent_required` redirects carry `iss`.

### xtr-logging

- `LoggingConfig` redacts credentials by default; listing `processors` replaces that default, so
  add the redacting processor yourself when you list your own.
- `include_stacktraces` no longer implies `allow_inline_line_breaks`; bidirectional control
  characters and U+2028/U+2029 are stripped from records.
- Fields declared `repr=False` are not logged.
- Deduplication keeps digests, not the records' text (an existing store stops matching once), and
  holds 10 000 entries by default.
- `RotatingFileHandler` follows the clock it is given, not the record's date.
- `clear_context()` inside a unit keeps the lasting values bound outside it.

### xtr-event-dispatcher

- A listener service that is not a singleton is refused at build (`InvalidListenerError`).
- `ScopedEventDispatcher.reset()` is async.
- In debug mode, a traced dispatcher's per-request trace is reset for every new connection.

### xtr-messenger

- `xtr_messenger.bridge.amqp` is removed: import from `xtr_amqp_messenger.transport`.
- Only singletons are reset between messages; a failing reset is logged on `messenger` and never
  changes a message's outcome.
- A held-back follow-up that fails no longer fails, or re-runs, its committed parent: it is
  announced on its own (`WorkerMessageFailedEvent`, `will_retry=False`).
  `DelayedMessageHandlingError(envelope, failures)` carries each follow-up with its error.
- `RetryingReceiverInterface.will_retry(envelope)` and `WorkerMessageFailedEvent.will_retry` are
  new.
- A stopping worker waits up to 30 seconds for the messages in hand, then cancels them; a
  cancelled handler counts as a failed attempt.

### xtr-amqp-messenger

- See xtr-messenger: the bridge module moved here.
- No behaviour change, but the README now states the retry delay (each retry waits n times the
  one before it, from `base_delay_seconds`, at most 60 seconds) and how to bound `taskiq.dlq`: with a RabbitMQ
  policy, since declaring limits on the existing queue fails with `PRECONDITION_FAILED`.

### xtr-orm

- SQL parameters are hidden from errors and logs outside debug (`hide_parameters`).
- A message dispatched from code already in a transaction runs in a savepoint: the caller's work is
  neither committed nor rolled back by it.
- `orm_close_connection` closes the unit's session before its connection's pool.
- `orm_open_transaction_logger` logs the message type and id, never its body.

### xtr-orm-messenger

- A rejected `orm://` message is retried — `max_attempts` (3), `base_delay_seconds` (1.0) — then
  moved to `failure_queue` (`"failed"`) instead of deleted.
- A message a long handler holds is kept alive automatically; handlers must still be idempotent.
- A claim cancelled midway is released; a dropped LISTEN connection is replaced.

### xtr-console

- `Application` no longer takes `backend`, and the extra that went with it is gone: commands run
  on asyncio. Drop the argument and the extra.
- A command is cancelled on SIGTERM: its shutdown hooks run and it exits `143`. A second SIGTERM
  uses the handler in force before the command.
- `debug:*` commands print application text literally.
- An error that cannot be printed is reported as `[unprintable module.Class]`.
- A bare `-` on the command line is a value: a text or path argument or option receives `"-"`
  (`Path("-")`), so a command can read standard input from it —
  `security:hash-password -` now does. It was refused as an unknown option; it still is where
  the command cannot take it, with the same message. A mistyped option is still an unknown option.

### xtr-cache

- A cached value that fails to unpickle is a miss for that key only; the rest of a batch read is
  kept.
- `WarmedCache.lock()` is async (`async with`); `cache:clear` keeps the lock file.

### xtr-storage

- `LocalAdapter` writes replace the file (a new inode: hard links to the old file no longer see
  updates). A local storage rooted at `/` works.

### xtr-serializer

- The default context is read-only to the steps that read it.

### xtr-lock

- After a failed read-to-write upgrade, a lock re-reads from its store whether it still holds the
  read lock.

### xtr-rate-limiter

- A shared limiter keeps its limit under concurrent consumers, and works across event loops.

### xtr-http-client

- `HttpxHttpClient` keeps its connection pools per event loop: `aclose()` closes the running loop's
  pools only.
- A custom `RetryStrategyInterface` reads `Retry-After` from `context.response`; a server's
  `Retry-After` is capped at 60 seconds by default.
- The private-network guard sends no default headers or query on a cross-origin redirect.
- The private-network guard takes a URL whose host is written in another script —
  `https://münchen.de/` — checking and pinning the host in its `xn--` form, as `HttpxHttpClient`
  already did; it refused it as an invalid URI. The host is resolved under IDNA 2008, through
  `idna`, now a dependency.
- A request's resolved address pins that request only; traces are bounded and mask credentials.
- A `ThrottlingHttpClient` booking is never handed back.

### xtr-webhook

- Signatures default to the Standard Webhooks format at both ends; set `signature_format="legacy"`
  on both to talk to 6.x peers.
- `RequestParser` claims every `POST` and decodes it only after the signature is verified; the
  private-network guard is on by default. `WebhookConfig.id_store` / `id_ttl` acknowledge a
  duplicate without handling it again.

### xtr-mailer

- SMTP refuses `AUTH` over an unencrypted session to a server that is not on this machine; use TLS
  or add `allow_plain_auth=1` to the DSN.

### xtr-mime

- A file to attach or embed named with a trailing slash — `attach_from_path("report.pdf/")` — is
  refused with `InvalidArgumentError`, as a path naming no readable file is; it was read as the
  file.

### xtr-notifier

- `NotificationLoggerListener` is registered in debug only; failure reports carry no traceback
  unless `include_traceback=True`, and skip the notifier's own messages.

### xtr-telegram-notifier

- Uploads are read when the option is set and travel as base64 (larger queued payloads); an error
  names its cause's class.

### xtr-ai

- A delegated agent runs under the caller's `usage_limits`; its own no longer apply.
- A service that is not a singleton under one of the abstract ai keys is refused at build.
- Platform `options` values are hidden in `repr`; each platform keeps at most 64 models.
- `AgentCallCommand` takes a `ScopeFactoryInterface`: each prompt of `ai:agent:call` is a unit of
  work of its own.

### xtr-remote-event

- Consumers are built in the unit of work of the message they consume, so a consumer may be
  scoped; `ConsumeRemoteEventHandler` and its locator are scoped.

### xtr-workflow

- One transition at a time is applied per subject; a store implementing
  `CompareAndSetMarkingStoreInterface` refuses a transition whose marking changed meanwhile.

### xtr-scheduler

- `CheckpointInterface.keep()` is new: a batch whose lock is lost stops without saving.
