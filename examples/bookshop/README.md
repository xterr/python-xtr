# bookshop — a complete application on the xtr packages

One kernel, three entry points (a console, a web application, a message worker), every
bundle, and every decorator the packages ship — a schedule, a cache, locks, events and a
database included. It is written to be read: each module says
what it demonstrates and why, and every behaviour below was observed by running it.

It is its own uv project, **not** a member of the repository's workspace: every `xtr-*`
package comes from `../../packages`, editable, so a change there is visible here at once.

```sh
cd examples/bookshop
uv sync
uv run bookshop orm:migrations:migrate -n   # once: the orders and receipts tables
uv run bookshop jwt:generate-keypair --kid jwt-private-key --output-dir secrets   # once: the JWT signing key
uv run bookshop list                  # the console
uv run bookshop-web                   # http://127.0.0.1:8080 — Ctrl-C to stop
uv run python -m bookshop.worker jobs # a worker (in dev the queues are in-memory: returns at once)
uv run bookshop messenger:consume scheduler_default -vv   # the schedule — Ctrl-C to stop
```

The environment comes from the `.env` cascade (`APP_ENV=dev` by default). A real variable
always wins: `APP_ENV=prod uv run bookshop di:show`, `APP_ENV=test uv run bookshop list`.

## A tour in commands

| Command | Shows |
|---|---|
| `bookshop list [namespace]` | every command, grouped by namespace; hidden ones left out |
| `bookshop debug:bundles` | which bundles are active and why — listed, required, skipped |
| `bookshop debug:config [bundle]` | each config's resolution steps; placeholders shown as `env(NAME)` |
| `bookshop debug:container [--tag TAG]` | every definition, in emission order |
| `bookshop debug:router` · `router:match PATH [--method M]` | the web application's routes, and which one a path reaches — the application is only read, nothing is served |
| `bookshop di:show [-v] [--report scan]` | removals, decorations, collection order, parameters, the compiler log |
| `bookshop env:show` | every env processor's result, and the typed settings |
| `bookshop catalog:list [--genre software] [-l 2] [--output csv\|json\|markdown]` | options, `Literal`, `Enum`, a validator, a `ServiceLocator` |
| `bookshop catalog:price ISBN [QTY]` | the ordered `Sequence[PricingRule]`; the quote cached five minutes in the `quotes` pool — run it twice |
| `bookshop catalog:add ISBN TITLE PRICE [--author A] [-y]` | a class command, questions |
| `bookshop catalog:export [--output csv\|json\|markdown]` | a named storage injected by `Target("reports")`: the rendering is written under `var/storage/catalog/` and its size read back |
| `bookshop orders:place ISBN [QTY] [--email E] [--no-drain] -vv` | scoped and transient services, the bus, fan-out, a worker, logs following `-vv`; a lock per book, an `OrderPlaced` event and the tally its subscriber keeps, a handler's result, a declared stamp read back after the serialized `jobs` transport (`-vvv`); one database transaction per message, its follow-ups sent once it committed |
| `bookshop orders:place 978-0141439518 13` | a handler refusing after it wrote the order row: `orm_transaction` rolls the row back, the receipt it asked for is never sent, the command reports `rolled back` and exits 1 |
| `bookshop orders:list` | the orders in the database, newest first, with their receipts — two per order, one written by each transport `SendReceipt` fans out to |
| `bookshop orders:reindex [REASON] [--via outbox]` | a pydantic message, `TransportNamesStamp` |
| `bookshop search:query WORDS [-s]` · `search:stats` | commands a library's bundle contributes, loaded late |
| `bookshop di:reset` · `logs:recent` | `ServicesResetter`; a configured handler reached by name |
| `bookshop catalog:snapshot` · `cache:warmup` · `cache:clear [--no-warmup]` | cache warmers: the first start with a cold `var/cache/<env>` writes `catalog.json` (not optional), every later start skips it; `cache:warmup` and `cache:clear` add the optional `genres.json`; `cache:clear --no-warmup` removes both, and the next start writes the snapshot again |
| `bookshop cache:pool:list` · `cache:pool:clear quotes` · `cache:pool:prune` | the cache bundle's commands: `app`, `quotes`, and the `scheduler` pool the scheduler bundle adds |
| `bookshop debug:scheduler [--sort] [--all] [--date D]` | the schedule and its tasks with their next runs — from the saved checkpoint once it has run |
| `bookshop messenger:consume scheduler_default --time-limit 7 -vv` | the schedule, run: a heartbeat every two seconds in dev, each run's result; start it again and it resumes; start two and only one sends |
| `bookshop demo:errors` | every guided error of every package, caught and printed |
| `bookshop demo:style --end raise` (hidden) | every `ConsoleStyle` method and every way a run ends |
| `bookshop dotenv:dump` · `debug:dotenv [NAME]` | the dotenv bundle's commands |
| `bookshop orm:migrations:status` · `migrate -n` · `up-to-date` · `diff "MESSAGE"` | where the database stands; bring it to the latest revision; exit 1 while one is not applied; write a revision from what the models changed |
| `bookshop orm:run-sql "select count(*) from orders"` | a statement run on the connection, its rows as a table |
| `bookshop debug:firewall [name]` | the firewalls the security bundle built, or one described |
| `bookshop debug:bundles` | now lists `security` (required by jwt) and `jwt` (listed) active |
| `bookshop jwt:check-config` | signs a probe token with the configured key and reads it back |
| `bookshop security:hash-password [PASSWORD] [USER-CLASS] [--empty-salt]` | hashes a password with the configured factory — the hashes `config/packages/security.py` stores |
| `bookshop jwt:generate-keypair` · `jwt:generate-token IDENTIFIER` | mint a signing key, or a token for a user |
| `bookshop bundle:check` · `demo:frozen-clock` · `demo:wireup` · `demo:dotenv` · `demo:without-container` | dev and test only — the `dev_tools` bundle |
| `bookshop demo:rate-limit` | dev and test only — every limiter of `config/packages/rate_limiter.py` under a frozen clock, then every limited route served in process; each row a claim checked, exit 1 if one fails |
| `bookshop demo:security` | dev and test only — the firewall, the roles and the `ORDER_VIEW` voter served in process: 401 without a token, 200 with one, 403 on a role or an owner denial; each row a claim checked, exit 1 if one fails |

## The web application

`uv run bookshop-web` serves `bookshop.web.app:app` on `WEB_HOST` / `WEB_PORT` — the routes of
`web/routes.py`, written the way the framework documents them, with the container behind the
same markers a command uses. `uv run fastapi dev src/bookshop/web/app.py` serves the very same
application with reloading and `/docs`, once the framework's `standard` extra is installed.

In `dev`, xtr-web-profiler profiles every request: the debug toolbar sits at the foot of every
HTML page — open <http://127.0.0.1:8080/docs> — each response names its profile in
`X-Debug-Token-Link`, and <http://127.0.0.1:8080/_profiler/latest> shows the last request's
profile, with the search for the others. It is a development dependency, listed for `dev` only,
so no other environment has it.

```sh
curl -i localhost:8080/health          # every response carries an X-Request-Id
curl 'localhost:8080/books?genre=history'
curl 'localhost:8080/books/978-0135957059?quantity=5'
curl 'localhost:8080/search?q=pride'
curl localhost:8080/orders
curl -i -X POST localhost:8080/orders -H 'content-type: application/json' \
  -d '{"isbn":"978-0141439518","quantity":2,"email":"ada@example.com"}'   # 201
curl -i localhost:8080/books/nope       # 404 {"error": "no book with ISBN nope"}
```

`GET /orders` reads the database through the request's repository; `POST /orders` with 13
copies answers 409 `{"error": "rolled back", ...}`, and the order is not in the next
`GET /orders`.

Every route is rate limited, each the way it suits (`web/routes.py`, limiters in
`config/packages/rate_limiter.py`):

```sh
curl -i localhost:8080/books            # X-RateLimit-Limit: 120 — the router's limit, per client
for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w '%{http_code} ' 'localhost:8080/search?q=a'; done
                                        # 200 200 200 200 200 429 — a decorator, five a minute
curl -i 'localhost:8080/search?q=a'     # 429 {"error": "too many requests", "limiter": "search", ...}
                                        #     with Retry-After
```

- the router carries `api` — every route, 120 a minute per client, reported in
  `X-RateLimit-*`; `/books/1` and `/books/2` share one count, the route's template being the key;
- `GET /search` is decorated with `search` — five a minute, counted in this process only;
- `POST /orders` lists `ordering` in its `dependencies` — a burst of three per client, and at
  most a thousand a calendar month for the whole shop — and consumes `orders_per_email` by hand,
  injected by name, since the address is in the body: a third order from one address in an
  hour is 429 `{"error": "too many orders from this address"}`, raised by `ensure_accepted()`;
- a refusal is answered in the shop's own shape by two exception handlers in `web/app.py`, and
  written to the `security` channel by `event_listener/audit_refused_request_listener.py`, which hears the
  `RateLimitExceededEvent` every refusing route dispatches.
- **A documented deviation in the ordering.** The firewall runs before routing, hence before
  the route-level `RateLimited` dependencies: an unauthenticated request to a limited route is
  challenged *before* any limiter is consulted — it consumes none of the route's budget, and
  its `401` carries no `X-RateLimit-*` headers — while an authenticated request to the same
  route is limited exactly as before. `demo:rate-limit` pins all three claims.

Limits are not only for routes: `send_receipt` (`message_handler/send_receipt_handler.py`) reserves a slot of the
mail provider's ten a minute (`outbound_mail`) and waits for it — or, past half a minute, raises
so the worker retries the message later.

An unknown ISBN, an order the fraud check refused and one a handler refused are raised as the
errors they are; `web/app.py` gives each a status — 404, 422 and 409 — with one exception
handler apiece. A handler failing for any other reason is a fault, not a refusal: it is raised
on, and answered 500. Without the server:
`bookshop debug:router` lists every route in the order routing tries them, and
`bookshop router:match /books/978-0135957059` names the one a path reaches and what it reads
out of it — neither needs `--app`, because `config/packages/http_kernel.py` names the application.

### Security — firewalls, roles, a voter, a second step and passkeys

Two firewalls (`config/packages/security.py`), matched in order — the `shop` one first. The stateful `shop` firewall
claims the sign-in and account pages: a form login (`/login`, its form carrying a forgery token, the entry point),
a second step after it (`xtr-security-two-factor` — a code from an authenticator app checked at `/2fa_check`, its
own enrolment routes under `/account/two-factor` served by `config/routes/two_factor.py`, kept in this process),
and a passkey sign-in beside them (`xtr-security-webauthn` — its options and check paths answer JSON for the page's
script, the passkey management routes under `/account/passkeys` served by `config/routes/webauthn.py`, the pages
in `web/pages.py` with @simplewebauthn/browser loaded from a CDN). The stateless `api` firewall claims every route
the shop one leaves alone and accepts a self-issued JSON Web
Token; the JWT bundle (`config/packages/jwt.py`) signs with the key minted once into `secrets/` (see the start). The
catalog, search, the order list and placing an order stay open — the shop has always served them
so — while a single order, `/me` and the admin slice require a caller, and `/admin` an admin:

```sh
curl -i localhost:8080/me                       # 401 — WWW-Authenticate: Bearer
TOKEN=$(curl -s -X POST localhost:8080/token \
  -H 'content-type: application/json' \
  -d '{"identifier":"ada@example.com","password":"s3cret"}' | jq -r .access_token)
curl -s -H "Authorization: Bearer $TOKEN" localhost:8080/me          # {"identifier":"ada@example.com","roles":["ROLE_USER"]}
curl -i -H "Authorization: Bearer $TOKEN" localhost:8080/admin/stats # 403 — ada is not an admin
ADMIN=$(curl -s -X POST localhost:8080/token \
  -H 'content-type: application/json' \
  -d '{"identifier":"root@example.com","password":"r00t"}' | jq -r .access_token)
curl -s -H "Authorization: Bearer $ADMIN" localhost:8080/admin/stats # 200 {"orders": N}
```

The shop's own sign-in, served on localhost (WEBAUTHN_RP_ID=localhost, a WebAuthn-secure origin — start it
with WEB_PORT=8000 uv run bookshop-web, or another free port; a passkey ceremony needs the page origin's
host to be the RP id):

    open http://localhost:8000/login      # the form, beside the passkey button

Sign in as ada@example.com / s3cret; once she enrols an authenticator app (the enrolment routes under
/account/two-factor answer JSON, so drive them from a console), every later sign-in asks for the app's
code — or a backup code — at /2fa. A passkey is added on /account/passkeys, signs in without a username
from /login, and is listed, renamed and removed on the same page. The second step and the passkeys are
kept in this process — restart the server and every enrolment is gone, the demo starting over.

- `web/routes.py` carries no firewall dependency of its own: the firewalls `config/packages/security.py`
  matches run as the firewall — a subscriber the security bundle registers over the kernel
  lifecycle's events, before routing — so every route authenticates once and is checked against
  the access-control map; `/token` verifies the password with
  `UserPasswordHasherInterface` (a dummy hash burned for an unknown identifier, so the timing
  gives nothing away), then signs a token with `JwtTokenManagerInterface`, throttled by the
  `orders_per_email` limiter;
- `/me` injects the caller with `CurrentUser()`; `/admin/stats` carries `@IsGranted("ROLE_ADMIN")`,
  granted to `root@example.com` and, through the role hierarchy (`ROLE_ADMIN` reaches `ROLE_USER`),
  to nothing less;
- `GET /orders/{number}` is a customer's own order: `security/voter/order_view_voter.py`'s `OrderViewVoter`
  grants `ORDER_VIEW` to the user whose identifier is the order's `email`, checked in the body
  with `Security.deny_access_unless_granted` — another customer is answered 403;
- the three inline users (`ada@example.com`, `lin@example.com`, `root@example.com`) and their
  argon2id password hashes are in `config/packages/security.py`; `security:hash-password` prints a hash
  of the same shape, and `jwt:check-config` proves the signing key signs and verifies.

`demo:security` runs this whole loop in process (`httpx.ASGITransport`, like `demo:rate-limit`)
and checks every outcome.

> **Known gap.** `IsGranted(attribute, subject=<callable>)` does not work in a served route:
> the security-http package builds the subject dependency under `from __future__ import
> annotations`, so FastAPI reads the synthetic parameter's `Depends(...)` as an unresolved
> forward reference and treats it as a query parameter (a `422`). `IsGranted(attribute)` and
> `IsGranted(attribute, subject="path_param")` are unaffected; the owner check uses the
> `Security` facade in the body instead, the form the plan documents.

### Receiving webhooks — registration is a routes file

`WebhookBundle` contributes the endpoint webhooks arrive at as a *route resource*, named
`webhook` and filled by `xtr_webhook.routes`. Routing is never imported automatically:
`config/routes/webhook.py`, which the recipe wrote, is what registers it — delete the file
and the application stops receiving webhooks, nothing else changes.

```python
# src/bookshop/config/routes/webhook.py
@as_routes
def webhook(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    app.include_router(resources["webhook"])  # serves POST /webhook/{type}
    # app.include_router(resources["webhook"], prefix="/hooks")   # moves the whole group
```

- `config/packages/webhook.py` names each sender's type and its secret — `payments` here, verified
  against `WEBHOOK_SECRET` — and the type in the URL picks the parser and the secret, so a
  new sender is configuration, not a new route.
- A subscriber is given the URL built from the route's *name*,
  `app.url_path_for("webhook", type="payments")`, rather than a path written out: a sender
  keeps sending to the URL it was told long after the deploy that moved it.
- A delivery that is unsigned or wrongly signed is answered `406` with the reason; a type
  nothing is routed to, `404` — that URL does not exist, from the sender's side.
- The endpoint answers the sender *now* — `202` — and leaves the payload to the bus:
  `PaymentWebhookConsumer` (`@as_remote_event_consumer("payments")`, in
  `remote_event/payment_webhook_consumer.py`) puts every arrived event on the audit trail, in a worker. A
  sender waiting on a handler is a sender that times out and sends the webhook again.

### Translation — the request's language

`GET /greeting` answers in English or French, whichever the request's `Accept-Language` asks
for (`config/packages/http_kernel.py`), from `translations/messages.<locale>.yaml`; the security
messages come translated from the files xtr-security-core ships.

```sh
curl -i -H 'Accept-Language: fr' localhost:8080/greeting   # Content-Language: fr, Vary: Accept-Language
                                                           # {"greeting": "Bienvenue chez The Bookshop (dev) !"}
curl -i localhost:8080/greeting                            # English, the default
uv run bookshop lint:translations                          # every message of en and fr formats
uv run bookshop debug:translation fr                       # greeting is used and translated
```

## Layout

```
examples/bookshop/
├── .env .env.dev .env.test .env.prod          the committed cascade
├── .env.local.dist .env.dev.local.dist        templates for the two ignored layers
├── resources/            files env processors read; dotenv-demo/ holds only a .env.dist
├── secrets/              one file per variable (SecretsDirectoryLoader) + the minted JWT key (ignored)
├── migrations/           the database's revisions, written by orm:migrations:diff
├── var/                  logs and the dev / test SQLite files, written at runtime (ignored)
└── src/
    ├── fulltext/         a reusable library shipping its own bundle — the library-author side
    └── bookshop/         the application
        ├── kernel.py     the Kernel recipe, the scan exclusions, load_environment()
        ├── config/       bundles.py, the root bundles per environment; packages/, one
        │                 @configure module per bundle; plus @parameters
        ├── __main__.py   console entry · web/ the web application · worker.py worker entry
        ├── dev_tools/    an in-app bundle, active in dev and test · env/ env processors and loaders
        ├── diagnostics/  deliberately broken modules demo:errors builds on their own
        └── …             one folder per kind of class, one public class or function per module:
                          command/ entity/ event/ event_listener/ event_subscriber/ exception/
                          message/ message_handler/ middleware/ remote_event/ repository/
                          scheduler/ security/voter/ stamp/ transport/ — and service/ for the rest
```

`.env.prod` and `secrets/SHOP_VAULT_TOKEN` are committed on purpose, so the example runs as
cloned: their values are placeholders. The two `.local` layers are not — `.gitignore` keeps
them out, because one machine's values are not another's — so each ships as a `.dist` template
to copy into place (`cp .env.local.dist .env.local`); nothing the example does depends on
them. The JWT signing key is kept out the same way: a private key never enters the repository,
so it is minted once with `jwt:generate-keypair` into `secrets/`. In an application of your
own, keep every secret out of the repository too.

## Where each feature lives

### Kernel and bundles

| Feature | File |
|---|---|
| `Kernel(__package__, allowed_envs=, exclude=)` with relative excludes (`".web.app"`); env and debug from `APP_ENV` / `APP_DEBUG` | `bookshop/kernel.py` |
| An environment folder: `config/packages/dev/` is imported in `dev` only, after the common modules — where the development-only `MakerConfig` lives | `config/packages/dev/maker.py` |
| `kernel.run(console)` · `setup(app, kernel)` — build, lifespan and request scopes in one call · `kernel.boot()` | `__main__.py` · `web/app.py` · `worker.py` |
| `Kernel(environ=)`, `kernel.with_env()`, `engine_container()` | `dev_tools/commands.py`, `command/demo_errors_command.py` |
| `BUNDLES` with `{"all": True}` and `{"dev": True, "test": True}` | `bookshop/config/bundles.py` |
| A bundle with every hook: `build`, `prepend_extension`, `load_extension`, `process`, `boot`, `shutdown` | `fulltext/bundle/fulltext_bundle.py` |
| `@as_bundle(name, config=, resources=)`; `@required_bundle` by class, by `"module:Class"`, `ignore_on_invalid` | `fulltext/bundle/fulltext_bundle.py`, `dev_tools/dev_tools_bundle.py` |
| A bundle whose only job is `resources`, with `NoConfig` | `dev_tools/dev_tools_bundle.py` |
| `register_attribute_for_autoconfiguration` reading a library's own decorator | `fulltext/decorator/as_analyzer.py` + the bundle's `build` |
| `register_for_autoconfiguration(T).add_tag(...)`, `add_compiler_pass(stage=, priority=)`, `set_parameter`, `bundle_active` | `fulltext/bundle/fulltext_bundle.py` |
| `prepend_extension_config(LoggingConfig, …)` with `LoggingConfig.with_channels` | `fulltext/bundle/fulltext_bundle.py` |
| `services.set / instance / alias / load`, `.set_argument`, `.add_tag("kernel.reset", method=)`, `.set_decorated_service` | `fulltext/bundle/fulltext_bundle.py` |
| `builder.get_extension_config`, `find_tagged_service_ids`, `get_definition`, `log` | `fulltext/bundle/analyzer_pipeline_pass.py` |
| `ServiceLocator` inside a factory | `fulltext/bundle/fulltext_bundle.py`, `service/export_registry.py` |
| `AliasOf` — a config field forwarded to another bundle | `fulltext/bundle/fulltext_config.py`, `config/packages/fulltext.py`, `config/packages/clock.py` |
| `assert_zero_config` · `boot_for_test(overrides=)` | `dev_tools/commands.py` |
| `integration.wireup`: `create_container`, `injectables`, `engine_container` | `dev_tools/commands.py` |

### Every decorator of `xtr_dependency_injection`

| Decorator | File |
|---|---|
| `@as_service` bare, on a factory, `lifetime="scoped"` (a generator), `"transient"`, `qualifier=` | `service/in_memory_book_catalog.py`, `service/unit_of_work.py`, `service/order_number.py`, `service/log_notifier.py`, `service/ops_notifier.py`, `service/memory_handler.py` |
| `@as_alias(T)`, `@as_alias(T, qualifier=)` | `service/log_notifier.py`, `service/smtp_notifier.py`, `service/request_id_processor.py` |
| `@as_tagged_item(index=, priority=, before=, after=)` + `@as_alias(Base, qualifier=)` → an ordered `Sequence[Base]` / `Mapping[Hashable, Base]` | `service/pricing_rule.py` (the order), `service/vat_rule.py`, `service/bulk_rule.py`, `service/rounding_rule.py`, `service/member_rule.py`, `service/price_calculator.py` |
| `@as_tagged_item(before=, after=)` on class keys → emission order, read back from the report | `service/startup_check.py` (the order), `service/*_check.py`, followed by `service/run_startup_checks.py` |
| `@autoconfigure(tags=[(name, callable)])`, `(lifetime=)`, `(factory=)` | `service/startup_check.py`, `service/request_scoped.py`, `service/exporter.py`, `service/markdown_exporter.py` |
| `@autoconfigure_tag(name, **attrs)`, repeated, and without a name | `service/pricing_rule.py` |
| `@as_decorator(T, priority=)` stacked; `qualifier=`; `OnInvalid.IGNORE`; `OnInvalid.NULL` | `service/caching_book_catalog.py`, `service/audited_book_catalog.py`, `service/urgent_notifier.py`, `service/retrying_payment_gateway.py`, `service/limit_fraud_check.py` |
| `@remove_if_missing(service=, qualifier=)`, `(class_=)`, `(package=)`, repeated | `service/security_audit_trail.py`, `service/sms_notifier.py`, `service/redis_catalog_warmer.py`, `service/refund_service.py` |
| `@when(...)`, `@when_not(...)`, `@when` repeated | `service/log_notifier.py`, `service/smtp_notifier.py`, `service/http_payment_gateway.py`, `service/describe_development_environment.py`, `config/*.py` |
| `@exclude` | `kernel.py`, `transport/unused_transport_factory.py` |
| `@on_boot`, `@on_boot(priority=)`, `@on_shutdown(priority=)` | `service/announce_boot.py`, `service/run_startup_checks.py`, `service/describe_development_environment.py`, `service/wire_console_hooks.py`, `service/reset_between_units_of_work.py`, `service/goodbye.py` |
| `@compiler_pass`, `(stage=, priority=)` at `BEFORE_OPTIMIZATION`, `OPTIMIZE`, `AFTER_REMOVING` | `service/tag_application_services_pass.py`, `service/exporter_registry_pass.py`, `service/compilation_summary_pass.py` |
| `@configure` base, transform, `(priority=)`, under `@when` | `config/*.py` |
| `@parameters`; `%param%`, `%%`, `"%env(int:X)%"`; `env()` in every spelling | `config/packages/parameters.py` |
| `Injected[T]`, `Autowire(param=)`, `Autowire(env=)`, `Target(q)`, `AutowireDecorated` | throughout; `env/env_showcase.py` for `env=` |
| `EnvVarProcessorInterface` · `EnvVarLoaderInterface` | `env/rot13_processor.py` · `env/secrets_directory_loader.py` |
| `ContainerInterface`, `ContainerBagInterface`, `KernelInterface`, `ServicesResetter`, `bind_callable` | `command/container_showcase_command.py`, `command/clear_caches_command.py`, `service/run_startup_checks.py` |
| `CacheWarmer` (not optional · optional), `kernel.cache_dir` / `kernel.build_dir` | `service/catalog_snapshot_warmer.py` · `service/genre_index_warmer.py`, `command/catalog_snapshot_command.py` |
| The markers as the web framework's own dependencies, in a route signature | `web/routes.py` |

### The other packages

| Package | Feature | File |
|---|---|---|
| console | `@as_command` bare, named, `aliases=`, `description=`, `hidden=`; function and class commands; sync and async | `command/*_command.py`, `fulltext/command/` |
| console | `Argument(...)`, `Option(alias=, count=, negative=, name=, env_var=, validator=)`, `Range`, `escape` | `command/list_books_command.py`, `command/price_book_command.py`, `command/add_book_command.py`, `command/place_order_command.py`, `command/echo_command.py` |
| console | every `ConsoleStyle` method, questions, verbosity, exit codes | `command/demo_style_command.py` |
| console | `Application.on_configure / on_startup / on_shutdown`, from a boot hook | `service/wire_console_hooks.py` |
| console | `Application`, `CommandsLocator`, `CommandTester`, `ApplicationTester` without a kernel | `dev_tools/commands.py` |
| messenger | `@as_message(name=, transport=)` — pinned wire names, one transport or a list; dataclass and pydantic messages | `message/*.py` |
| messenger | `@as_message_handler` on functions and classes, `Envelope`, several handlers per message | `message_handler/*_handler.py` (`SendReceipt`: `send_receipt_handler.py`, `receipt_counter_handler.py`) |
| messenger | `@as_middleware`, repeated; a middleware instance in the config; custom stamps | `middleware/*_middleware.py`, `stamp/*.py` |
| messenger | every `MessageBusConfig` / `TransportConfig` field; `sync://`, `in-memory://`; AMQP in prod | `config/packages/messenger.py` |
| messenger | an application transport factory, found by the bundle | `transport/outbox_transport_factory.py`, `transport/outbox_transport.py` |
| logging | every handler, processor and formatter configuration; capture (dev) and a stdlib handler (prod) | `config/packages/logging.py` |
| logging | service ids for a handler, formatter, processor and activation strategy | `service/memory_handler.py`, `service/audit_formatter.py`, `service/request_id_processor.py`, `service/security_strategy.py` |
| logging | `@as_processor(channel=, handler=, priority=)` on classes and on a function | `service/shop_name_processor.py`, `service/orders_component_processor.py`, `service/environment_processor.py`, `service/mark_http_requests.py` |
| logging | `bound_context`, context vars; `Logger` / `LoggerFactory` without a kernel | `dev_tools/commands.py` |
| messenger | `@as_stamp` — a stamp of its own restored after a serializing transport | `stamp/origin_stamp.py`, `message_handler/send_receipt_handler.py` |
| messenger | `DispatchAfterCurrentBusStamp` — follow-ups held back until the message that asked for them committed | `message_handler/place_order_handler.py` |
| messenger | a handler's return value, on its `HandledStamp` | `message_handler/place_order_handler.py`, `service/describe_envelope.py` |
| messenger | worker events — started, stopped, a message failed — heard by listeners | `event_listener/report_worker_started_listener.py`, `event_listener/report_worker_stopped_listener.py`, `event_listener/report_failed_message_listener.py` |
| messenger | `RedispatchMessage` — a scheduled message sent on through routing | `scheduler/shop_schedule.py` |
| messenger | a receiver registered as a service (`scheduler_<name>`, by the scheduler bundle), consumable with no transport configured | `config/packages/messenger.py` names none |
| scheduler | `@as_schedule` — the README's starter schedule: `stateful` on the `scheduler` pool, a lock, `process_only_last_missed_run`, a schedule-local `before` listener | `scheduler/shop_schedule.py` |
| scheduler | `RecurringMessage.cron` hashed (`#hourly`), `.every(...).with_jitter`, a message of its own with a result | `scheduler/shop_schedule.py`, `message/restock_check.py`, `message_handler/check_restock_handler.py` |
| scheduler | `@as_periodic_task` / `@as_cron_task` on a function, a class (`method=`), methods, with `arguments=`, `jitter=`, `env=`, `transports=` | `scheduler/*_task.py` |
| scheduler | `PostRunEvent`, `FailureEvent` heard application-wide | `event_listener/report_run_listener.py`, `event_listener/report_failed_run_listener.py` |
| scheduler | `SchedulerConfig` | `config/packages/scheduler.py` |
| http-kernel | `setup(app, kernel)` — one kernel per application life, one scope per request | `web/app.py` |
| web-profiler | the debug toolbar and the profiler's pages, routed in `dev` alone | `config/bundles.py`, `config/routes/dev/web_profiler.py` |
| asset | listed as its recipe wrote it, with no package named yet: no frontend is built here, so every path is left as it is | `config/bundles.py`, `config/packages/asset.py` |
| csp | `nosniff` on every response, as its recipe wrote it; the starting policy stays commented out | `config/bundles.py`, `config/packages/csp.py` |
| http-kernel | `HttpKernelConfig(app=)`, read by `debug:router` and `router:match` | `config/packages/http_kernel.py` |
| http-kernel | the request lifecycle listed as a bundle: a fresh `X-Request-Id` per request, an uncaught exception on the `request` channel | `config/bundles.py` |
| http-kernel | `RateLimited` on a router, as a decorator, in a route's `dependencies`; `TooManyRequestsError` reshaped by an exception handler | `web/routes.py`, `web/app.py` |
| webhook | registration is a routes file: `config/routes/webhook.py` includes the contributed `webhook` resource — routing is never imported automatically; `WebhookConfig` names each sender's type and secret | `config/routes/webhook.py`, `config/packages/webhook.py` |
| remote-event | `@as_remote_event_consumer("payments")` hands an arrived webhook's event to the bus, off the request | `remote_event/payment_webhook_consumer.py` |
| rate-limiter | every policy — `sliding_window`, `fixed_window` (and on a calendar, `anchor_at`), `token_bucket`, `compound` with a shared key; in-memory, cache-pool and (prod) Redis storage | `config/packages/rate_limiter.py`, `.env.prod` |
| rate-limiter | a limiter injected by name (`Target`), `consume()` and `ensure_accepted()` in a route, `reserve(max_time=)` and `wait()` in a handler | `web/routes.py`, `message_handler/send_receipt_handler.py` |
| rate-limiter | `RateLimitExceededEvent` heard by a listener; `RateLimiterBuilder`; `reset()`; every limit checked under `mock_time` | `event_listener/audit_refused_request_listener.py`, `dev_tools/rate_limit_demo.py` |
| event-dispatcher | a domain event (`Event`), `EventDispatcherInterface` injected, `@as_event_listener(priority=)`, an `EventSubscriberInterface` | `event/order_placed.py`, `service/order_service.py`, `event_listener/log_order_placed_listener.py`, `event_subscriber/sales_tally_subscriber.py` |
| lock | a qualified `LockFactory` (`Target("stock")`), `async with lock` | `service/order_service.py`, `config/packages/lock.py` |
| lock | the default `LockFactory`, a lock kept between runs | `scheduler/shop_schedule.py` |
| cache | `CacheConfig` with a pool of its own, `@when("test")` in memory | `config/packages/cache.py` |
| cache | a qualified `CacheInterface`, fetch-or-compute with a callback | `command/price_book_command.py` |
| storage | `StorageConfig` — the `default` storage and a prefixed `reports` one, in memory under `@when("test")` | `config/packages/storage.py` |
| storage | a qualified `StorageOperatorInterface` (`Target("reports")`) written to and asked for a file's size | `command/export_books_command.py` |
| clock | `ClockInterface` injected, `Clock`, `MockClock`, `MonotonicClock`, `mock_time`, `DatePoint`, `ClockAwareMixin` | `service/order_number.py`, `fulltext/bundle/timed_search_engine.py`, `dev_tools/commands.py` |
| dotenv | `DOTENV.boot(PROJECT_DIR)` at the entry point — one description in `config/packages/dotenv.py`; `parse / load / overload / populate / load_env` | `kernel.py`, `config/packages/dotenv.py`, `dev_tools/commands.py` |
| dotenv | `DotenvSettings` — typed settings from the same cascade, its `_dotenv_*` read from `DOTENV` | `service/shop_settings.py` |
| service-contracts | `ResetInterface` (nominal) and an explicit `kernel.reset` tag | `service/caching_book_catalog.py`, `fulltext/query_log.py` |
| orm | `OrmConfig` with one connection: the URL from `env("resolve:...")`, engine and session options, migrations under the project | `config/packages/orm.py` |
| orm | engine and session options in the URL's query — `pool_pre_ping`, `expire_on_commit`, `pool_size` — taking precedence over the config | `.env`, `.env.prod` |
| orm | advanced-alchemy models, and repositories as scoped services on the unit of work's session | `entity/order.py`, `entity/receipt.py`, `repository/order_repository.py`, `repository/receipt_repository.py` |
| orm | `orm_close_connection`, `orm_transaction`, `orm_open_transaction_logger` with named arguments, in the order they need | `config/packages/messenger.py` |
| orm | handlers sharing a message's session, a refusal rolling back what they wrote, the transport a receipt came through | `message_handler/place_order_handler.py`, `message_handler/send_receipt_handler.py` |
| orm | a command and a route reading through repositories; a rolled-back message reported | `command/orders_list_command.py`, `command/place_order_command.py`, `web/routes.py`, `web/app.py` |
| orm | a generated revision | `migrations/` |
| security | `SecurityConfig` — inline users, `password_hashers`, `role_hierarchy`, one firewall, `access_control` | `config/packages/security.py` |
| security | `CurrentUser()`; `@IsGranted("ROLE_ADMIN")`; `Security.deny_access_unless_granted` in a body | `web/routes.py` |
| security | a `Voter` subclass granting `ORDER_VIEW` to an order's owner, gathered by the `security.voter` tag | `security/voter/order_view_voter.py` |
| security | `UserPasswordHasherInterface` verifying a password, with a dummy-hash timing guard | `web/routes.py` |
| security | `debug:firewall`, `security:hash-password` | the bundle registers them |
| jwt | `JwtConfig` — the signing key from `env("resolve:...")`, the `issuer` and `audience` every token is checked against, `token_ttl`, `user_id_claim` | `config/packages/jwt.py` |
| jwt | `JwtAuthenticatorConfig()` in a firewall; `JwtTokenManagerInterface.create(user)` in `/token` | `config/packages/security.py`, `web/routes.py` |
| jwt | `jwt:generate-keypair`, `jwt:generate-token`, `jwt:check-config` | the bundle registers them |

## Environment variables

`.env` documents every variable, one per env processor; `env:show` prints them resolved. The
packages themselves read or write:

| Variable | Read / written by |
|---|---|
| `APP_ENV` | the kernel's environment (`dev`, `test`, `prod` here) and the dotenv cascade |
| `APP_DEBUG` | the kernel's debug flag; `boot_env` writes `1` / `0` |
| `SHELL_VERBOSITY` | the console's starting verbosity, `-2` to `3`; `-q` / `-v` win |
| `XTR_DOTENV_VARS`, `XTR_DOTENV_PATH` | written by the dotenv loader |

The application reads `SHOP_*`, `SEARCH_*`, `DATABASE_URL`, `APP_TIMEZONE`, `WEB_HOST`,
`WEB_PORT`, and in prod `MESSENGER_DSN`, `MAILER_DSN`, `SHOP_PAYMENT_API_KEY`,
`SHOP_RATE_LIMIT_STORAGE` (a Redis DSN for the `orders` limiter; `cache` when unset).
`SHOP_DATABASE_URL` is the database — a SQLite file per environment in dev and test,
PostgreSQL in prod, which `docker compose up -d database` runs locally with the `POSTGRES_*`
values in `.env`; `DATABASE_URL` only shows the env processors.
`SHOP_VAULT_TOKEN` is set nowhere on purpose: the secrets-directory loader supplies it.
`JWT_SECRET_KEY_PATH` points `config/packages/jwt.py` at the PEM that signs self-issued tokens — the
key `jwt:generate-keypair` minted under `secrets/`; `config/packages/jwt.py` reads it with `env("resolve:...")` so
`%kernel.project_dir%` expands, and the JWT bundle's key loader reads the file. `JWT_ISSUER` is
the `iss` those tokens carry and are checked against, read with `env("JWT_ISSUER")`.
`WEBHOOK_SECRET` is what `config/packages/webhook.py` verifies the `payments` sender's deliveries
against — a demo value in `.env`; a real deployment overrides it with the sender's own.

## Rules this example follows

- **Never import what a package uses internally.** No `cyclopts`, `rich` or `msgspec` in
  application code; `wireup` only in `demo:wireup`, through `integration.wireup`, which exists
  for plain-wireup applications. Tune command parameters with `Argument` / `Option`, escape
  with `xtr_console.escape`, add a logging channel with `LoggingConfig.with_channels`.
- **Every string in a bundle config is parameter-resolved.** A literal `%` is written `%%`:
  `date_format="%%Y-%%m-%%d"` (`config/packages/logging.py`).
- **`env()` is a placeholder while the kernel builds, never a value.** It cannot decide what
  the container contains (`if env(...)` raises); give a number a `default=` so config
  validation sees something plausible.
- **A command's, handler's or route's container parameters carry a marker** — `Injected[T]`,
  `Target(q)` for a qualified service, `Autowire(param=)`, `Autowire(env=)`. A bare `T` is a
  command-line argument, an HTTP parameter in a route, or refused in a handler. `Target`
  beside `Autowire(param=/env=)` is refused: a parameter is one of the three.
- **A sync hook cannot receive a service built asynchronously** — any logger, the console
  `Application`. Make the hook `async`.
- **Scoped and transient services exist only inside a scope** — a command run, a request (one
  is opened around every one of them), a handler call. `container.get()` refuses them, and a
  singleton cannot depend on them, so they are passed as arguments (`OrderService.place`).
- **A handler never commits.** Under `orm_transaction` the message's handlers commit together
  once all of them succeeded; a handler's own `commit()` would end that transaction early.
  Everything the application writes goes through a message, so `orders:list` and
  `GET /orders` only read.
- **A follow-up waits for the commit.** What a handler dispatches to a transport is sent at
  once unless stamped `DispatchAfterCurrentBusStamp`; stamped, a worker never sees a receipt
  for an order not committed yet, and an order rolled back sends nothing.
- **Gate a class with `@when`, not its alias**: `@as_alias` is unconditional.
- **`exclude=` adds to `DEFAULT_EXCLUDES`**; a pattern starting with `.` is relative to the
  package (`kernel.py`).
- **Configure a development-only bundle in `config/packages/dev/`**, never directly under
  `config/packages/`: production does not install its package, and only `dev` imports that folder
  (`config/packages/dev/maker.py`).
- **The dotenv bundle loads nothing**: `load_environment()` boots `DOTENV` — the one
  description, in `config/packages/dotenv.py` — before the kernel is built.
- **A config another bundle forwards to with `AliasOf` takes no application base provider** —
  that is a `ConflictingConfigProvidersError`; transform it instead (`config/packages/clock.py`).
- **A validator also sees a parameter's default** — except `None`, the default of an optional
  left out.

## Deliberate escape hatches

- `io.console` / `io.error_console` return rich's consoles, on purpose: they are the escape
  hatch for anything the style's methods do not draw. Using them makes rich the
  application's own choice; this example does not.
