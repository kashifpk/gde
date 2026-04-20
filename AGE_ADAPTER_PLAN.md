# Apache AGE Adapter — Status & Plan

This document tracks GDE's Apache AGE adapter: what has landed, the
schema-driven design we're building toward, and what remains to be done.

## Context

- `/MyWork/Projects/age-forge/age-orm` is a Python ORM for Apache AGE, currently at v0.2.0 (Pydantic v2 models, query builder, sync+async, relationships, events, bulk import).
- GDE is the chosen viewer for age-orm (no separate AGE UI will be built).
- GDE has an `age` adapter at `backend/gde/adapters/age.py` connecting via psycopg3 async and executing Cypher through `ag_catalog.cypher()`.

## Design decision: one adapter, optional schema JSON

Earlier we considered either a single "sampling" adapter or a pair (raw `age` + a model-aware `age-orm` that imports user Python). Both were rejected.

**The chosen design: a single `age` adapter that accepts an *optional* JSON Schema document describing the graph.**

- When schema is absent → existing sampling behavior.
- When schema is present → structure / validation / typed-field rendering come from the schema.
- The schema is *data*, not code. GDE does not import user Python.
- The schema is format-agnostic. age-orm provides an exporter; users of other ORMs (or none) can hand-write one.

### Why this beats the two-adapter split

| | Two adapters | Single + schema JSON |
|---|---|---|
| Hosted deployment safety | Clean split | No code execution at all |
| UX | "Which adapter?" per connection | One adapter, optional schema field |
| Language lock-in | Python / age-orm only | Any producer of the JSON |
| Coupling | GDE depends on age-orm package | GDE has no age-orm dependency |
| Drift visibility | Silent until runtime | File timestamp / versioned export |
| Validators | Full Pydantic | ~90% via JSON Schema keywords |

The validator gap is narrow in practice — `enum`, `pattern`, `format`, `minimum`/`maximum`, `required`, `minLength`, etc. cover most real-world rules. Arbitrary Python validators that don't round-trip to JSON Schema stay in age-orm server-side, outside GDE's path.

### Why not make AGEOrmAdapter anyway

Because the work it would do in the backend — consuming Pydantic model metadata — is exactly what consuming a JSON Schema does, except it also forces GDE to `importlib` user files. We lose all of the wins above for no additional capability GDE can actually expose through an HTTP API.

## What has landed

### On top of commit b3813d4

| Commit | Change |
|---|---|
| `074766c` | Add ArangoDB and Apache AGE adapters (AGE hardened against Cypher injection: `_check_ident` + `_cypher_literal` applied across all Cypher-construction paths) |
| `bafbccc` | Validate `graph_name` in `AGEAdapter.__init__` — graph name interpolates into SQL with no bind, same regex as labels |
| `7b3f8eb` | Extract `backend/gde/adapters/_age_common.py`: `_check_ident`, `_cypher_literal`, `_parse_agtype`, `_parse_return_columns`, `_vertex_to_record`, `_edge_to_record`, `_setup_age_connection`, plus `_IDENT_RE` / `_AGTYPE_RE` / `_TYPE_MAP` |

The shared module is ready to host the schema helpers (JSON-Schema → `EntityStructure`, field-level validation, relationship lookup) without adding them to `age.py` itself.

## The schema document

### Shape

```json
{
  "graphName": "social",
  "exportedAt": "2026-04-20T14:22:01Z",
  "exporterVersion": "age-orm 0.2.0",
  "vertices": {
    "Person": {
      "type": "object",
      "required": ["name"],
      "properties": {
        "name": { "type": "string", "minLength": 1 },
        "age":  { "type": "integer", "minimum": 0 },
        "role": { "type": "string", "enum": ["admin", "user", "guest"] }
      }
    }
  },
  "edges": {
    "KNOWS": {
      "type": "object",
      "from": "Person",
      "to": "Person",
      "properties": {
        "since": { "type": "string", "format": "date" }
      }
    }
  },
  "relationships": [
    {
      "from": "Person",
      "via": "KNOWS",
      "to": "Person",
      "name": "friends",
      "cardinality": "many"
    }
  ]
}
```

### Conventions layered on JSON Schema

- `vertices[label]` → a standard JSON Schema object. Every key inside `properties` becomes a field on the label.
- `edges[label]` → same, with two extra keys: `from` (source vertex label) and `to` (target vertex label).
- `relationships[]` → a convenience layer on top: named traversals exposed in the detail-panel "linked data" view.
- Any `vertex`/`edge` schema may include `"additionalProperties": true` if the ORM allows drift; GDE uses it as a hint to keep the sampling path active for that label.

### Why separate from pure JSON Schema

JSON Schema has no native vocabulary for "this is a graph." Rather than shoe-horn it into `$defs` or invent a custom dialect, GDE owns the top-level document shape. `vertices[X]` is pure JSON Schema, but the envelope is GDE-specific. Trade: producers can't point a generic validator at the whole document, but each sub-schema remains validate-able with any JSON Schema library.

## Remaining work in GDE

### Immediate (this branch)

- [x] `graph_name` validation in `AGEAdapter.__init__`
- [x] Extract `_age_common.py` shared helpers
- [ ] **Add the `jsonschema` dependency** (`uv add jsonschema`)
- [ ] **Extend `AGEAdapter` config:** accept `schema_path: str | None = None` and/or `schema_json: dict | None = None`. Exactly one may be set.
- [ ] **Schema loader** in `_age_common.py`:
  - `_load_schema(path_or_dict) -> GraphSchema` (a dataclass or TypedDict)
  - Validate envelope structure on load (graphName, vertices, edges present and well-typed)
  - Compile per-vertex / per-edge JSON Schemas with `jsonschema.Draft202012Validator`
- [ ] **Integrate into `AGEAdapter`:**
  - `list_entities()` → union of schema-declared labels and `ag_catalog.ag_label`
  - `get_structure()` → derive from schema if label is declared; fall back to sampling otherwise
  - `get_linked_data()` → use schema `relationships[]` when present; fall back to edge-label traversal
  - `create_record` / `update_record` → validate payload against vertex/edge schema before issuing Cypher
  - `delete_record` → unchanged
  - `execute_query` → unchanged (raw Cypher, no schema involvement)
- [ ] **Extend `EntityStructure`** to carry JSON-Schema-derived hints (enum options, min/max, regex pattern) so the frontend can render richer inputs.

### Frontend follow-ups

- [ ] Connection-config form: optional "Schema file (JSON)" field under the `age` adapter. Accept file upload or path — on submit, POST schema contents inline via `schema_json` in the connection payload.
- [ ] Detail-panel form generation: when `EntityStructure` carries enum / pattern / min-max hints, render proper widgets (select, validated text, numeric input with bounds, required markers).
- [ ] Indicator in the detail panel: "Schema: social.json · exported 2026-04-20" when a schema is loaded, vs. "Inferred from samples" otherwise.

### Testing

- [ ] Unit tests for `_age_common._load_schema` against well-formed and malformed documents.
- [ ] Unit tests for JSON-Schema-driven CRUD validation (valid create accepted, invalid create rejected with field-level error).
- [ ] End-to-end: AGE container (age-forge podman-compose), connect with and without schema, verify structure / validation / relationships.

### External (age-forge repo)

- [ ] `age-orm export-schema --graph social --out schema.json` CLI producing the envelope above. Lives in age-orm, not GDE.

## Open questions

- **Multiple schemas per graph.** A team may want separate views of the same graph (e.g., "admin view" with more fields exposed than "reader view"). Defer — connection-per-schema handles it trivially for now.
- **Schema staleness.** If models change but the file isn't re-exported, GDE shows the old shape. Mitigation: surface `exportedAt` in the UI; teams can wire `age-orm export-schema` into CI.
- **Additive sampling.** Even with a schema, should GDE still merge fields it sees in live data that the schema doesn't mention? Probably yes, marked as "(unschematized)" — defer until a user asks.
- **Hosted multi-tenant.** Schema-only input means this is safe to expose — no Python import path. Tracked as resolved.

## Pointers

- age-orm source: `/MyWork/Projects/age-forge/age-orm/age_orm/`
- age-orm docs: https://age-forge.github.io/docs/
- Existing GDE adapter: `backend/gde/adapters/age.py`
- Shared helpers (new): `backend/gde/adapters/_age_common.py`
- Adapter base interface: `backend/gde/adapters/base.py`
- Adapter registry: `backend/gde/adapters/__init__.py`
- AGE container for local testing: `/MyWork/Projects/age-forge/containers/podman-compose-quick.yml` — AGE at `localhost:5433`, user `ageuser`, password `agepassword`, db `agedb`.
