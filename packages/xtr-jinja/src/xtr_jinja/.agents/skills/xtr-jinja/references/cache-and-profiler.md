# Cache, commands and the profiler panel

## The compiled-template cache

Compiled templates are written to `<kernel.cache_dir>/jinja` (`JinjaConfig.cache=True`), to a
directory of your own (`cache="<dir>"`), or nowhere (`cache=False`, which also drops the warmer).

- **Lazy.** The directory is made when the first template is written, not when the container is
  built, and made again if it is removed while the application runs. A kernel that boots and
  renders nothing leaves no trace on disk.
- **Salted.** Each key mixes in the Jinja2 version, whether the environment is async, the
  whitespace options, `optimized`, the escaping strategy, the environment, template and code
  generator classes, the tag extensions, whether the `{% stopwatch %}` tag times, and how every
  filter, test and function asks to be called.
  A changed option or an extension swapped in never loads code compiled for another setup, and two
  environments can share a directory.
- **`cache:warmup`** compiles every template that matches `file_name_pattern` (once per file,
  whichever names reach it), before the first request. It is optional: the first render compiles
  too. A template that does not compile is skipped, since it may use what only another environment
  has; `lint:jinja` reports it. So is a file that is not UTF-8. Nothing is rendered.
- **`cache:clear`** empties the kernel's cache directory, the compiled templates included, then
  warms it up again; `--no-warmup` leaves it empty.
- **Reloading.** With `auto_reload` on (the default in debug mode) a template compiles again once
  its file's modification time changes or the file disappears. With it off, a changed template
  needs `cache:clear`.
- **The escaping service is salted by name.** The key holds the `autoescape_service` class and
  method names, not their answers: changing which templates it escapes under the same names
  needs `cache:clear`.
- **Writable by the application alone.** A compiled template is bytecode, loaded and run as code.
  Anyone able to write into the cache directory can run code in the application, so it belongs to
  the application's user only: never shared, never world-writable, never under a published web
  root.
- **Constant calls are folded.** A synchronous filter or test asking for nothing, called with
  constants, `{{ "a"|shout }}`, is evaluated while compiling and the result stored in the compiled
  template. The engine does it wherever the result is written out, `optimized` or not; `optimized`
  extends it to every other expression. Changing only the body of such a filter leaves the stale
  result in the cache until `cache:clear`. Nothing computed from the context, no filter asking for
  the context and no `async` filter is folded, so a filter or test reading per-request state (the
  locale, the user) takes `needs_context=True` (`jinja2.pass_context` in an extension class) or is
  `async`; the `trans` filter asks for the context for this reason.

## `debug:jinja`

```sh
<script> debug:jinja
<script> debug:jinja --filter=price --format=json
<script> debug:jinja @blog/post.html.j2
```

Without a name: the environment's functions, filters, tests and globals, sorted, each callable with
its parameters (a callable asking for the context or the environment first is shown without it, and
a filter without its value), then a table of every namespace with its directories, in the order
they are searched, relative to the project when inside it. A global shows its value as JSON cut to
50 characters, or `object(<module>.<class>)`. A directory under `<default_path>/bundles/` matching
no active bundle is warned about, with the closest bundle name.

With a name: the file it resolves to ("Matched File"), the copies it hides ("Overridden Files"),
and the directories configured for its namespace. A name matching nothing exits 1 with the closest
names, and a malformed one (`@name` with no path) exits 1.

`--filter` keeps the entries with that text in their name and drops the table. `--format` is `txt`
or `json`; another value exits 2, refused by the console before the command runs.

JSON, each key present only when it has something in it:

| Without a name | With a name |
|---|---|
| `functions`, `filters`, `tests`, `globals`, `loader_paths`, `warnings` | `matched_file`, `overridden_files`, `loader_paths` |

`loader_paths` maps `"@blog"`, `"@!blog"` or `"(None)"` for the main namespace to its directories.

## `lint:jinja`

| Argument or option | Meaning |
|---|---|
| `filename...` | files, directories, `@<bundle name>` or `@<bundle name>/sub/path`, or `-` for standard input. None lints every directory of every namespace |
| `--format` | `txt`, `json` or `github`; `github` when `GITHUB_ACTIONS` is set, `txt` otherwise |
| `--excludes` | directories left out of a directory, by name or by path under it |
| `-v` | print `OK in <file>` for each valid template |

Templates are compiled, never rendered, and nothing is cached. Files under a directory count only
when they match `file_name_pattern`; a file named on the command line is linted whatever its name.
A registered directory that does not exist is skipped. An unreadable path, an unknown namespace, a
path no directory of the namespace holds and one climbing out of them (`@blog/../..`, an absolute
path) exit 1. A file that is not UTF-8 is reported as invalid, at the line of its first undecodable
byte, and the rest are still linted. The exit code is 1 when any template has an error.

- `txt` writes `ERROR in <file> (line N)` with the lines around it and the message, then a summary
  (`All N template files contain valid syntax.`, or the count of valid and invalid files).
- `json` is a list of `{"file": ..., "valid": true}`, with `"line"` and `"message"` for an invalid
  one.
- `github` is `txt` plus one `::error file=...,line=...::message` per error.

With no argument it lints the templates every active bundle ships too. A shipped template using
what another package's extension adds does not compile where that package is inactive; lint the
application's own templates alone with `lint:jinja <project>/templates`.

## The `jinja` profiler panel

Registered only when xtr-http-kernel's bundle is active with the profiler on. The web profiler
turns it on in development. With it off, nothing is registered and the environment is built
without the hooks, so compiled templates carry no recording code, and the panel costs nothing.

With it on, the environment is built from a template class and a code generator class that record
the rendering of every template, every block and every macro into a tree held for the request
being profiled. The collector `JinjaDataCollector` (name `jinja`, template
`@jinja/collector/jinja.html.j2`, priority 257) reads it as the response starts and again when it
has left, so what a streamed body rendered is in it.

The panel shows:

- toolbar and menu: render time, counts of templates, blocks and macros;
- the rendered templates, each with how many times it rendered, first rendered first;
- the call graph, every rendering under the one it ran in, with inclusive and own time.

What the collector keeps is plain data:

| Key | Holds |
|---|---|
| `profile` | the tree: `kind` (`root`, `template`, `block`, `macro`), `template`, `name`, `started`, `ended`, `duration`, `self_duration` (milliseconds) and `children`; `None` outside a profiled request |
| `duration_ms` | the time the templates took, added up |
| `template_count`, `block_count`, `macro_count` | how many of each rendered |
| `templates` | `{template name: how many times}` |

When a `Stopwatch` is registered, each template also appears on the request's timeline, as an event
of the category `template` named after it.

Know what the numbers count:

- The render time is the templates' time added up. The request spends time elsewhere, in its
  endpoint or its database, and that is not in it.
- The profiler's own pages go through this environment, so the toolbar's template is counted in the
  request that served it.
- A template imported for its macros is loaded once and kept for the life of the environment. It
  is counted the first time it is imported and not on later requests; its macros are counted at
  every call.
- Renderings that run in several tasks at once during one request are all recorded with their
  time, but one task's may nest under another's in the graph.
- A request that fails mid-render still has its profile, with the tree up to the failure. A request
  that is not profiled records nothing, and two requests served at once never mix.
- Whether profiling is on is part of the cache key, so switching it never loads code compiled for
  the other setting.
