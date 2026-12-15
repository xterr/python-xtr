# Gotenberg 9.14.0 surface

The API surface this package is built and tested against, pinned to one Gotenberg release.

| File | What it is |
|---|---|
| `openapi-9.14.0.yaml` | The OpenAPI document `https://gotenberg.dev/openapi.yaml`, byte for byte. |
| `fields-9.14.0.json` | The field table derived from it by `tests/support/field_table.py`. |

## The snapshot

- Fetched on 2026-12-15 (served with `Last-Modified: Mon, 14 Dec 2026 19:08:40 GMT`, after the
  `v9.14.0` release of 2026-12-14T18:51:00Z, the latest release at the time).
- SHA-256: `9ed9768f541e5db49ca550008d341c88c71e2edfbee35694c45a1b8a666a3ee1`.
- Checked against the `gotenberg/gotenberg:9.14.0` image
  (`sha256:8edd96f0388e01c5f6b1ea84fe53d5f98abcd68a444030260004551f84433cf9`): `/version` answers
  `9.14.0`, and every one of the 44 `POST` routes takes every form field the document lists and
  refuses one it does not.
- Checked against the source at the `v9.14.0` tag: the stage options, the LibreOffice extensions
  and the enumerated values the document gives only in prose (see `tests/support/gotenberg_facts.py`).

## The field table

For each route: its method, the headers it reads, its form fields (name, type, whether the value
travels as JSON and which JSON type, required, default, allowed values) and the content types it
answers with per status. Then each stage with its options, and each enumeration with the source
file its values are read from.

Rebuild it, or check it is current, from the package directory:

```sh
VIRTUAL_ENV= uv run python -m tests.support.field_table
VIRTUAL_ENV= uv run python -m tests.support.field_table --check
```

The run is deterministic, and fails when the snapshot and the facts disagree. To move to a new
Gotenberg release: snapshot the new document under a new name, update the facts from the source
at the new tag, and rebuild.
