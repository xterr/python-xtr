<div align="center">

# xtr-gotenberg

**PDFs and screenshots made by a Gotenberg 9 server from HTML, URLs, Markdown and office documents, and every PDF operation it runs — through fluent builders with configured defaults, streamed results and processors.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what
removing it undoes.

- **Install** — `uv add xtr-gotenberg`; xtr-http-client and xtr-dependency-injection come with
  it. Install [xtr-jinja](../xtr-jinja) beside it to give a page as a template, and
  [xtr-logging](../xtr-logging) for the `gotenberg` channel a dated server is reported to. The
  documents are made by a Gotenberg 9 server:
  `docker run --rm -p 3000:3000 gotenberg/gotenberg:9.14.0` starts one on a development machine.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate*, *Configure* and
  *Environment* steps below: it lists `GotenbergBundle`, writes
  `<app>/config/packages/gotenberg.py` and adds `GOTENBERG_DSN` to `.env`. There is no ignore
  line to write; it prints the step it cannot make, which is running the server (see
  [xtr-recipes](../xtr-recipes)).
- **Activate** — `GotenbergBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`,
  imported from `xtr_gotenberg.bundle`.
- **Brings along** — the HTTP client bundle, which it sends through. A page is rendered from a
  template while the jinja bundle is active, and the builders report to the `gotenberg` logging
  channel while the logging bundle is.
- **Configure** — `<app>/config/packages/gotenberg.py` holds two `@configure` functions. One
  returns a `GotenbergConfig` — with nothing set, Gotenberg is reached through the scoped HTTP
  client `gotenberg`, the server is asked its version once, assets are read from
  `<project>/assets` and no builder has a default. The other adds that scoped client, with
  `base_uri=env("GOTENBERG_DSN")`, to the `HttpClientConfig` the application already has: a
  transform, so `<app>/config/packages/http_client.py` keeps its own clients.
- **Environment** — `GOTENBERG_DSN`, the URL of the Gotenberg server, read the first time the
  application asks for Gotenberg; `.env` starts it at `http://localhost:3000`. Without the
  scoped client, the bundle still builds and boots, and asking for Gotenberg fails, naming the
  client and the variable, before anything is sent.
- **Ignore** — nothing; a document goes where its processor writes it.
- **Remove** — drop the `BUNDLES` entry and every call making a document;
  `uv run xtr-recipes recipes:remove xtr-gotenberg` deletes
  `<app>/config/packages/gotenberg.py`, unless you edited it, in which case it is moved aside to
  `gotenberg.py.removed`, and the `GOTENBERG_DSN` block of `.env`. Then `uv remove xtr-gotenberg`.
- **Check** — `debug:bundles` lists `gotenberg` and `http_client` as active.

## License

MIT — see [LICENSE](LICENSE).
