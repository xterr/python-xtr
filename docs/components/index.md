# Components

This page lists each xtr package by the job that it does. Each package has a
README with its full description and its examples. The API reference shows its
classes and functions.

To add a package to an application, read [Add a package](../setup/add-a-package.md).
To use a package alone, install it with `uv add` and read its README.

## Application and kernel

| Package | What it does | API |
|---|---|---|
| [xtr-dependency-injection](https://github.com/xterr/python-xtr/tree/main/packages/xtr-dependency-injection) | Collects the bundles of an application and builds its container. It also runs the start and the stop of the application. | [API](https://xterr.github.io/python-xtr/api/xtr_dependency_injection/) |
| [xtr-console](https://github.com/xterr/python-xtr/tree/main/packages/xtr-console) | Async console applications. A command is a function or a class, and the container gives it its services. | [API](https://xterr.github.io/python-xtr/api/xtr_console/) |
| [xtr-cli](https://github.com/xterr/python-xtr/tree/main/packages/xtr-cli) | Makes a new console application or web application in one command, and serves it. | [API](https://xterr.github.io/python-xtr/api/xtr_cli/) |
| [xtr-recipes](https://github.com/xterr/python-xtr/tree/main/packages/xtr-recipes) | Applies the recipe of each package to a project, and undoes it when you remove the package. | [API](https://xterr.github.io/python-xtr/api/xtr_recipes/) |
| [xtr-maker](https://github.com/xterr/python-xtr/tree/main/packages/xtr-maker) | Console commands that write the files of a message, an entity, a command or a listener. It refuses a file that exists. | [API](https://xterr.github.io/python-xtr/api/xtr_maker/) |
| [xtr-dotenv](https://github.com/xterr/python-xtr/tree/main/packages/xtr-dotenv) | Loads layers of `.env` files into the environment. It also gives the same layers as a typed settings model. | [API](https://xterr.github.io/python-xtr/api/xtr_dotenv/) |
| [xtr-logging](https://github.com/xterr/python-xtr/tree/main/packages/xtr-logging) | Channels, handlers, processors and formatters behind one logger interface. | [API](https://xterr.github.io/python-xtr/api/xtr_logging/) |
| [xtr-clock](https://github.com/xterr/python-xtr/tree/main/packages/xtr-clock) | A clock that the container gives to your code, a date and time with a time zone, and a frozen clock for tests. | [API](https://xterr.github.io/python-xtr/api/xtr_clock/) |
| [xtr-stopwatch](https://github.com/xterr/python-xtr/tree/main/packages/xtr-stopwatch) | Measures named events in sections. Each request that runs at the same time keeps its own events. | [API](https://xterr.github.io/python-xtr/api/xtr_stopwatch/) |
| [xtr-jinja](https://github.com/xterr/python-xtr/tree/main/packages/xtr-jinja) | Renders templates through one shared async environment. Each bundle has a template folder that the application can replace file by file. It also has lint and debug commands, a cache and a profiler panel. | [API](https://xterr.github.io/python-xtr/api/xtr_jinja/) |

## HTTP

| Package | What it does | API |
|---|---|---|
| [xtr-http-kernel](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-kernel) | Serves a FastAPI application from the kernel. Events turn each request into a response, in the locale it settles on. | [API](https://xterr.github.io/python-xtr/api/xtr_http_kernel/) |
| [xtr-web-profiler](https://github.com/xterr/python-xtr/tree/main/packages/xtr-web-profiler) | In development, shows a toolbar on each page and a profile of each request: time, logs, events, route and errors. | [API](https://xterr.github.io/python-xtr/api/xtr_web_profiler/) |
| [xtr-asset](https://github.com/xterr/python-xtr/tree/main/packages/xtr-asset) | Gives the URLs and tags of the files that a frontend build writes, from the manifest of the build. It can also serve these files. | [API](https://xterr.github.io/python-xtr/api/xtr_asset/) |
| [xtr-csp](https://github.com/xterr/python-xtr/tree/main/packages/xtr-csp) | Writes a content security policy and the other browser security headers on every response, with a nonce for each request. It also receives the reports of violations. | [API](https://xterr.github.io/python-xtr/api/xtr_csp/) |
| [xtr-http-foundation](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-foundation) | Matchers for a request, tools for IP networks, the language that a request asks for, and the session of a request. | [API](https://xterr.github.io/python-xtr/api/xtr_http_foundation/) |
| [xtr-http-message](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-message) | HTTP requests, responses, streams, URIs and uploaded files, with one factory for all of them. | [API](https://xterr.github.io/python-xtr/api/xtr_http_message/) |
| [xtr-http-client](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-client) | An async HTTP client with typed options, scoped clients, retries, a guard for private networks and a mock client for tests. | [API](https://xterr.github.io/python-xtr/api/xtr_http_client/) |
| [xtr-gotenberg](https://github.com/xterr/python-xtr/tree/main/packages/xtr-gotenberg) | Makes PDFs and screenshots with a Gotenberg server, from HTML, URLs, Markdown and office documents, and runs its PDF operations. Builders collect each request, and a processor streams the result, so a large file never sits in memory. | [API](https://xterr.github.io/python-xtr/api/xtr_gotenberg/) |

## Translation

| Package | What it does | API |
|---|---|---|
| [xtr-translation](https://github.com/xterr/python-xtr/tree/main/packages/xtr-translation) | Translates messages from catalogue files into the request's locale, with fallbacks, ICU plurals and the commands that find what is missing. | [API](https://xterr.github.io/python-xtr/api/xtr_translation/) |

## Security

| Package | What it does | API |
|---|---|---|
| [xtr-security](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security) | The bundle of the security family. It configures and connects the security components. | [API](https://xterr.github.io/python-xtr/api/xtr_security/) |
| [xtr-security-core](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-core) | Users, tokens, roles, voters and the authorization decision. | [API](https://xterr.github.io/python-xtr/api/xtr_security_core/) |
| [xtr-security-http](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-http) | Firewalls, authenticators and bearer access tokens for HTTP requests. | [API](https://xterr.github.io/python-xtr/api/xtr_security_http/) |
| [xtr-security-csrf](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-csrf) | Protection against cross-site request forgery: it makes and checks tokens, and keeps them in the session. | [API](https://xterr.github.io/python-xtr/api/xtr_security_csrf/) |
| [xtr-password-hasher](https://github.com/xterr/python-xtr/tree/main/packages/xtr-password-hasher) | Password hashes behind one interface. The default is argon2id. It also upgrades old hashes. | [API](https://xterr.github.io/python-xtr/api/xtr_password_hasher/) |
| [xtr-security-jwt](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-jwt) | JSON Web Tokens that the application signs: key sets, an encoder and a token manager. | [API](https://xterr.github.io/python-xtr/api/xtr_security_jwt/) |
| [xtr-security-oauth2-server](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-oauth2-server) | An OAuth 2.0 authorization server, and an authenticator for a resource server. | [API](https://xterr.github.io/python-xtr/api/xtr_security_oauth2_server/) |
| [xtr-security-oauth2-server-core](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-oauth2-server-core) | The library of the OAuth 2.0 server: grants, servers, entities and response types. | [API](https://xterr.github.io/python-xtr/api/xtr_security_oauth2_server_core/) |
| [xtr-security-openid-connect-server](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-openid-connect-server) | OpenID Connect on the OAuth 2.0 server: ID tokens, a userinfo endpoint and a configuration document. | [API](https://xterr.github.io/python-xtr/api/xtr_security_openid_connect_server/) |
| [xtr-security-two-factor](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-two-factor) | A second step after the password: a code from an authenticator app or sent by email, a backup code or a trusted browser. | [API](https://xterr.github.io/python-xtr/api/xtr_security_two_factor/) |
| [xtr-security-webauthn](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-webauthn) | Passkeys and security keys for a firewall: the sign-in with a passkey, and the routes where a user adds and removes passkeys. | [API](https://xterr.github.io/python-xtr/api/xtr_security_webauthn/) |

## Messages, events and workflows

| Package | What it does | API |
|---|---|---|
| [xtr-messenger](https://github.com/xterr/python-xtr/tree/main/packages/xtr-messenger) | A message bus with envelopes, stamps, a chain of middleware and transports. | [API](https://xterr.github.io/python-xtr/api/xtr_messenger/) |
| [xtr-amqp-messenger](https://github.com/xterr/python-xtr/tree/main/packages/xtr-amqp-messenger) | A message bus transport on a RabbitMQ broker. | [API](https://xterr.github.io/python-xtr/api/xtr_amqp_messenger/) |
| [xtr-scheduler](https://github.com/xterr/python-xtr/tree/main/packages/xtr-scheduler) | Recurring messages on the message bus, with cron and periodic triggers. | [API](https://xterr.github.io/python-xtr/api/xtr_scheduler/) |
| [xtr-event-dispatcher](https://github.com/xterr/python-xtr/tree/main/packages/xtr-event-dispatcher) | Sends events to listeners and subscribers by priority. A listener can stop the event. | [API](https://xterr.github.io/python-xtr/api/xtr_event_dispatcher/) |
| [xtr-remote-event](https://github.com/xterr/python-xtr/tree/main/packages/xtr-remote-event) | Events from other systems, as one value type, sent to the consumer of their source. | [API](https://xterr.github.io/python-xtr/api/xtr_remote_event/) |
| [xtr-webhook](https://github.com/xterr/python-xtr/tree/main/packages/xtr-webhook) | Receives webhooks as events after it checks them, and sends signed webhooks. | [API](https://xterr.github.io/python-xtr/api/xtr_webhook/) |
| [xtr-workflow](https://github.com/xterr/python-xtr/tree/main/packages/xtr-workflow) | Moves objects through workflows and state machines, with guards and events at each step. | [API](https://xterr.github.io/python-xtr/api/xtr_workflow/) |

## Data and resources

| Package | What it does | API |
|---|---|---|
| [xtr-orm](https://github.com/xterr/python-xtr/tree/main/packages/xtr-orm) | Async database engines, sessions and versioned schema migrations. | [API](https://xterr.github.io/python-xtr/api/xtr_orm/) |
| [xtr-orm-fixtures](https://github.com/xterr/python-xtr/tree/main/packages/xtr-orm-fixtures) | Fills a development database from fixture classes, in one transaction, after it empties the tables in foreign key sequence. | [API](https://xterr.github.io/python-xtr/api/xtr_orm_fixtures/) |
| [xtr-orm-messenger](https://github.com/xterr/python-xtr/tree/main/packages/xtr-orm-messenger) | A message bus transport that keeps its messages in a database table. | [API](https://xterr.github.io/python-xtr/api/xtr_orm_messenger/) |
| [xtr-cache](https://github.com/xterr/python-xtr/tree/main/packages/xtr-cache) | Cache pools in memory, in files or in Redis, with tags and protection against a stampede. | [API](https://xterr.github.io/python-xtr/api/xtr_cache/) |
| [xtr-storage](https://github.com/xterr/python-xtr/tree/main/packages/xtr-storage) | Files on a local disk, in memory or in object stores, behind one async interface. | [API](https://xterr.github.io/python-xtr/api/xtr_storage/) |
| [xtr-lock](https://github.com/xterr/python-xtr/tree/main/packages/xtr-lock) | Exclusive and shared locks in memory, in files, in Redis or in more than one store. | [API](https://xterr.github.io/python-xtr/api/xtr_lock/) |
| [xtr-rate-limiter](https://github.com/xterr/python-xtr/tree/main/packages/xtr-rate-limiter) | Limits on how often an action can occur, by fixed window, sliding window or token bucket. | [API](https://xterr.github.io/python-xtr/api/xtr_rate_limiter/) |
| [xtr-serializer](https://github.com/xterr/python-xtr/tree/main/packages/xtr-serializer) | Changes objects to JSON and JSON to objects. It refuses each value that it cannot change back to an equal value. | [API](https://xterr.github.io/python-xtr/api/xtr_serializer/) |

## Language models

| Package | What it does | API |
|---|---|---|
| [xtr-ai](https://github.com/xterr/python-xtr/tree/main/packages/xtr-ai) | Language-model platforms and agents on pydantic-ai. You configure them once, and the container gives each agent by its name. | [API](https://xterr.github.io/python-xtr/api/xtr_ai/) |
| [xtr-ai-orm-conversation-store](https://github.com/xterr/python-xtr/tree/main/packages/xtr-ai-orm-conversation-store) | Keeps the conversations of agents in database tables. | [API](https://xterr.github.io/python-xtr/api/xtr_ai_orm_conversation_store/) |

## Notifications

| Package | What it does | API |
|---|---|---|
| [xtr-notifier](https://github.com/xterr/python-xtr/tree/main/packages/xtr-notifier) | Sends notifications to chat, SMS and push channels through providers that a DSN configures. | [API](https://xterr.github.io/python-xtr/api/xtr_notifier/) |
| [xtr-slack-notifier](https://github.com/xterr/python-xtr/tree/main/packages/xtr-slack-notifier) | The Slack provider of `xtr-notifier`. | [API](https://xterr.github.io/python-xtr/api/xtr_slack_notifier/) |
| [xtr-telegram-notifier](https://github.com/xterr/python-xtr/tree/main/packages/xtr-telegram-notifier) | The Telegram provider of `xtr-notifier`. | [API](https://xterr.github.io/python-xtr/api/xtr_telegram_notifier/) |

## Email

| Package | What it does | API |
|---|---|---|
| [xtr-mailer](https://github.com/xterr/python-xtr/tree/main/packages/xtr-mailer) | Sends email through SMTP, `sendmail` or the API of a provider. A DSN configures each transport. It sends at once or through the message bus. | [API](https://xterr.github.io/python-xtr/api/xtr_mailer/) |
| [xtr-mime](https://github.com/xterr/python-xtr/tree/main/packages/xtr-mime) | Makes email messages with addresses, headers, text and HTML bodies, attachments and inline images. It writes them as standard MIME. It can also sign them with DKIM or S/MIME. | [API](https://xterr.github.io/python-xtr/api/xtr_mime/) |

## Contracts

Each contracts package contains only interfaces. [Contracts](../architecture/contracts.md)
describes why they exist.

| Package | Its interfaces | API |
|---|---|---|
| [xtr-cache-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-cache-contracts) | Cache reads, item pools, tags and namespaces. | [API](https://xterr.github.io/python-xtr/api/xtr_cache_contracts/) |
| [xtr-event-dispatcher-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-event-dispatcher-contracts) | An event, a dispatcher and the list of listeners. | [API](https://xterr.github.io/python-xtr/api/xtr_event_dispatcher_contracts/) |
| [xtr-http-client-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-client-contracts) | An async HTTP request, its response, options and errors. | [API](https://xterr.github.io/python-xtr/api/xtr_http_client_contracts/) |
| [xtr-http-message-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-http-message-contracts) | HTTP messages and their factories. | [API](https://xterr.github.io/python-xtr/api/xtr_http_message_contracts/) |
| [xtr-logging-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-logging-contracts) | The logger, eight levels and a logger that discards each record. | [API](https://xterr.github.io/python-xtr/api/xtr_logging_contracts/) |
| [xtr-service-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-service-contracts) | The container, and what a container does with a service. | [API](https://xterr.github.io/python-xtr/api/xtr_service_contracts/) |
| [xtr-translation-contracts](https://github.com/xterr/python-xtr/tree/main/packages/xtr-translation-contracts) | A translator, a message translated later, a service told the locale, and the plural rules they share. | [API](https://xterr.github.io/python-xtr/api/xtr_translation_contracts/) |
