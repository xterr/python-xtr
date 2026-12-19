# Bridges

The extensions of the other xtr libraries. Each is wired by `JinjaBundle` only when what it
bridges is active, with its package imported at that point and not before. None is a dependency of
xtr-jinja, and an application without one never loads its package.

| Bridge | Adds | Wired when |
|---|---|---|
| translation | `trans`, `t()`, `{% trans %}`, `{% trans_default_domain %}`, the `jinja` message extractor | the `translation` bundle is active |
| serializer | `serialize`, `normalize` | the `serializer` bundle is active |
| workflow | `workflow_can`, `workflow_transitions`, `workflow_transition`, `workflow_has_marked_place`, `workflow_marked_places`, `workflow_metadata`, `workflow_transition_blockers` | the `workflow` bundle is active |
| security | `is_granted()`, `app.user`, `app.token` | the `security` bundle is active |
| csrf | `csrf_token()` | xtr-security-csrf is installed and a `CsrfTokenManagerInterface` is registered; xtr-security registers one when a firewall asks for forgery protection |
| stopwatch | `{% stopwatch %}` | xtr-stopwatch is installed |
| asset | `asset()`, `asset_version()`, `asset_integrity()`, `entry_script_tags()`, `entry_link_tags()` | the `asset` bundle is active |
| csp | `csp_nonce()`, `{% csp_script %}`, `{% csp_style %}` | the `csp` bundle is active |

A template using a filter or a tag that is not wired does not compile: `lint:jinja` names the
unknown filter or tag, and loading it raises `TemplateAssertionError` or `TemplateSyntaxError`. A
function that is not wired is an undefined name, so the template compiles and `jinja2.UndefinedError`
is raised as it renders.

## Translation

```jinja
{{ "Hello"|trans }}
{{ "Hello %name%"|trans({"%name%": name}, "greetings") }}
{{ "Hello"|trans(domain="greetings", locale="fr") }}
{{ "%count% apples"|trans(count=3) }}
{{ t("Hello %name%", {"%name%": name}, "greetings")|trans }}
{{ t("Hello")|trans("fr") }}

{% trans_default_domain "admin" %}

{% trans count n with {"%name%": name} from "shop" into "fr" %}
    %count% apples for %name%
{% endtrans %}
```

- **`trans(message, arguments=None, domain=None, locale=None, count=None)`**. `message` is a string,
  a translatable or nothing (`""` comes out). `arguments` are the parameters written into a text
  message. `count` is written in as `%count%` and picks the plural form. A translatable carries
  its own parameters, so its second argument is the locale; parameters given to one raise a
  `LogicError`, as does a locale given in place of a text message's parameters.
- **`t(message, parameters=None, domain=None)`** makes a message to translate later, a
  `TranslatableMessage`. Pass it to `trans`, or hand it to code that translates.
- **`{% trans %}`** clauses come in the order `count`, `with`, `from`, `into`, all optional. The
  message is the text up to `{% endtrans %}`, trimmed, with `%%` read as `%`; it holds no variable
  or tag, or the template does not compile. A `%name%` placeholder takes the template variable
  `name` unless `with` gives it. `from` is the domain, `into` the locale. In an escaped template
  the translation is markup and every parameter but a number is escaped; a translatable one is
  translated first, then escaped.
- **`{% trans_default_domain "admin" %}`** names the domain of every `trans` filter and tag after
  it that names none. It ends where its block ends, or, outside any block, at the end of the
  template, the blocks of the template included. Write it at the top level of a template or of a
  block, not inside another tag. A later one replaces it from there on. It is settled as the
  template compiles, so a template it includes and the layout it extends keep their own.
- **The translator** is the application's `TranslatorInterface`, resolved when the environment is
  built. A message missing from its domain comes out as written.
- **The extractor** is registered with the translation extractors under the alias `jinja`, so
  `translation:extract` reads templates matching `file_name_pattern`. It finds the literal message
  of a `trans` filter (text joined with `~` counts as one literal), of `t()` and of `{% trans %}`,
  with the domain written as text, else the template's default domain, else `messages`. A message
  or a domain computed as the template runs goes under the domain `_undefined`. A template that
  does not parse is skipped, as `lint:jinja` is the one reporting it.

## Serializer

```jinja
{{ book|serialize }}
{{ book|serialize("json", {"groups": ["list"]}) }}
{% set data = book|normalize %}{{ data.title }}
```

`serialize(data, format="json", context=None)` is the text the application serializer writes.
`normalize(data, format=None, context=None)` is the plain data: dictionaries, lists and scalars.
Both are synchronous, and what they write is escaped like any value.

## Workflow

```jinja
{% if workflow_can(post, "publish") %}<button>Publish</button>{% endif %}
{% for transition in workflow_transitions(post) %}{{ transition.get_name() }} {% endfor %}
{% if workflow_has_marked_place(post, "draft") %}Draft{% endif %}
{{ workflow_marked_places(post) }}
{{ workflow_metadata(post, "title", "draft") }}
{% for blocker in workflow_transition_blockers(post, "publish") %}{{ blocker.get_message() }}{% endfor %}
```

| Function | Answers |
|---|---|
| `workflow_can(subject, transition, name=None)` | whether the transition is enabled |
| `workflow_transitions(subject, name=None)` | every enabled transition |
| `workflow_transition(subject, transition, name=None)` | the first enabled transition of that name, or `None` |
| `workflow_has_marked_place(subject, place, name=None)` | whether the subject is in the place |
| `workflow_marked_places(subject, place_name_only=True, name=None)` | the place names, or each place with its token count |
| `workflow_metadata(subject, key, metadata_subject=None, name=None)` | an entry of the workflow's metadata, of a place's (a name) or of a transition's |
| `workflow_transition_blockers(subject, transition, name=None)` | the list of what blocks the transition |

The workflow is found through the registry by its subject, and by `name` when several move it. A
subject no workflow moves, or several do with no `name`, raises the workflow package's
`InvalidArgumentError`. What reads a marking or checks a transition may ask the workflow's
listeners, so it is awaited, which a template does for itself.

## Security

```jinja
{% if is_granted("ROLE_ADMIN") %}Administrator{% endif %}
{% if is_granted("EDIT", post) %}<a href="/edit">Edit</a>{% endif %}
{% if app.user %}{{ app.user.get_user_identifier() }}{% else %}anonymous{% endif %}
{{ app.token.get_firewall_name() }}
```

- `is_granted(attribute, subject=None)`, `app.user` and `app.token` read the authorization checker
  and the token storage of the unit of work the template is rendered in, at the moment the template
  asks. The environment is one for the whole application, and each request gets its own user.
- Outside a unit of work they raise a `JinjaRuntimeError`.
- `app.user` and `app.token` are awaitables. A template rendered by this environment awaits them
  for itself, attribute chains included. Code writes `await app.user`. They are `None` before
  authentication. A synchronous environment, such as xtr-maker's, has no use for them.
- Without the security bundle, `app.user` and `app.token` raise a `JinjaRuntimeError` that says to
  install xtr-security and activate its bundle; `is_granted` is not defined at all, so calling it
  raises `jinja2.UndefinedError`.

## CSRF

```jinja
<input type="hidden" name="_token" value="{{ csrf_token("delete-post") }}">
```

`csrf_token(token_id)` is the value of the token for that id, minted when none is stored yet,
by the token manager of the current unit of work, whose session keeps it. Outside a unit of work
it raises a `JinjaRuntimeError`.

## Stopwatch

```jinja
{% stopwatch "product list" %}{% for product in products %}...{% endfor %}{% endstopwatch %}
```

The tag is registered whenever xtr-stopwatch is installed, so a template using it renders in every
environment. It times only when `kernel.debug` is on and a `Stopwatch` service exists, and only in
a context with an open section, which the profiler opens for a request. The event is named by any
expression and is in the category `template`. Otherwise the tag compiles to what it encloses and
costs nothing. The event is stopped even when what it encloses fails. A tag with no name is a
syntax error.

## Asset

```jinja
{{ entry_link_tags("src/main.ts") }}
{{ entry_script_tags("src/main.ts") }}
{{ entry_script_tags("src/admin.ts", "admin", {"defer": True}) }}
<img src="{{ asset("images/logo.png", "images") }}" alt="">
{{ asset_version("src/main.ts") }} {{ asset_integrity("src/main.ts") }}
```

| Function | Answers |
|---|---|
| `asset(path, package=None)` | the URL of `path` in the package, versioned |
| `asset_version(path, package=None)` | the version of `path`; for a manifest, the file the build wrote |
| `asset_integrity(path, package=None)` | the integrity hash the package's manifest wrote for `path`, or `""` |
| `entry_link_tags(entry, package=None, attributes=None)` | the stylesheets of the entry point, as markup |
| `entry_script_tags(entry, package=None, attributes=None)` | the entry's module script and a `modulepreload` per chunk it imports, as markup |

- `package` names the asset package; `None` is the default one. An unknown package raises the
  asset package's `PackageNotFoundError`; a path or an entry the manifest lacks raises
  `AssetNotFoundError` (`EntryNotFoundError` for an entry), naming the closest ones; a package
  reading no manifest has no entries and no integrity, and raises `ManifestError`.
- Every function is async, never folded into the compiled template: a manifest a debug build
  rewrites reaches the next render of a template compiled before.
- The entry tags skip the files the response loaded already, kept by the unit of work the
  template renders in, so a chunk two entries share loads once. Outside a unit of work they raise
  a `JinjaRuntimeError`.
- `attributes` go on every tag; `True` writes the name alone, `False` or `None` leaves it out.
- With the csp bundle active, every tag carries the request's nonce: script and preload tags sign
  `script-src`, stylesheets `style-src`. A `nonce` in `attributes` wins; `{"nonce": None}` writes
  none.
- In debug mode, with the package's dev server running, the entry tags load from the dev server.

## Content security policy

```jinja
<script nonce="{{ csp_nonce("script") }}">start()</script>
<style nonce="{{ csp_nonce("style") }}">p { color: red }</style>
{% csp_script %}<script>start({{ settings|tojson }})</script>{% endcsp_script %}
{% csp_style %}<style>p { color: red }</style>{% endcsp_style %}
```

- `csp_nonce(usage)` is the request's nonce, the one its header sends. `"script"` signs
  `script-src` with it, `"style"` `style-src`; any other usage raises a `LogicError`.
- `{% csp_script %}` and `{% csp_style %}` render what they enclose as written and add the hash of
  the code inside its one `<script>` or `<style>` element to `script-src` or `style-src`. The hash
  is of the rendered code. Anything but one such element raises `InvalidInlineContentError`.
- A streamed template renders after the header left: the tags raise `PolicySealedError` there.
  Use `csp_nonce()` in a streamed template.
- Both read the policy context of the current unit of work; outside one they raise a
  `JinjaRuntimeError`.

## What no bridge covers

- Templated e-mail: the mime package's body renderer is synchronous, so it cannot render on this
  async environment. Render the body with `TemplateRendererInterface`, then give the message the
  text or HTML.
- `dump()` and the profiler filters (`profiler_dump`, `format_bytes`, `format_ms`, `format_time`,
  `file_link`) belong to the web profiler's own extension, present when it is active.
