# Apache AGE Adapter — Status & Plan

Handoff document from the age-forge session (2026-04-20). This explains what just landed in GDE's AGE adapter, the decision for a second (model-aware) adapter, and what remains to be done.

## Context

- `/MyWork/Projects/age-forge/age-orm` is a Python ORM for Apache AGE, currently at v0.2.0 (Pydantic v2 models, query builder, sync+async, relationships, events, bulk import).
- GDE is the chosen viewer for age-orm (no separate AGE UI will be built). Integration is via GDE's adapter pattern.
- GDE already has an `age` adapter at `backend/gde/adapters/age.py` (uncommitted on top of commit `b3813d4`). It connects via psycopg3 async and uses AGE's native Cypher through `ag_catalog.cypher()`.

## What just landed in this repo

**File:** `backend/gde/adapters/age.py` (uncommitted).

**Change:** Fixed a Cypher-injection bug in the filter builder and hardened all label / property-name interpolations.

**Before (vulnerable):**
```python
# get_data filter clause — values interpolated into Cypher with no escaping
for key, value in filters.items():
    if isinstance(value, str):
        conditions.append(f"n.{key} = '{value}'")
    else:
        conditions.append(f"n.{key} = {value}")
```

**After:**
- Added `_IDENT_RE` + `_check_ident(name, kind)` — validates Cypher identifiers (labels, property keys) against `^[A-Za-z_][A-Za-z0-9_]*$` and raises `ValueError` otherwise.
- Added `_cypher_literal(val)` — formats Python values (None, bool, int, float, str, list, dict) as safely-escaped Cypher literals. Strings get quote/backslash/newline/tab/CR escaping.
- `get_data` filters now validate keys and escape values via these helpers.
- `create_record` and `update_record` now use the same helpers (replacing the prior `json.dumps(v)` shortcut, which was close but not strictly Cypher-correct for edge cases).
- `get_structure`, `get_data`, `get_record`, `get_linked_data` (including `link_entity`), `create_record`, `update_record`, `delete_record` all call `_check_ident(entity_name, "label")` at entry.

**Smoke-test:**
```
_cypher_literal("O'Brien")   → 'O\\'Brien'
_cypher_literal("line\nbreak") → 'line\\nbreak'
_check_ident("Person")       → OK
_check_ident("1bad")         → ValueError
_check_ident("bad; DROP")    → ValueError
```

**Not touched (deliberately):**
- `graph_name` interpolation in SQL (it comes from adapter-construction config, not per-request input — different trust boundary). Optional defense-in-depth: validate in `__init__`.
- `_cypher()`'s `columns` / `col_types` args — only populated internally within the adapter. Not a boundary.
- `execute_query` — user-submitted Cypher is passed through verbatim, which is the intended REPL behavior. The `_parse_return_columns` helper already falls back to `col{i}` for non-identifier expressions.

## Decision: two adapters, not a hybrid

After weighing a hybrid "model-aware when models are passed, sampling otherwise" design vs. two separate adapters, **two adapters won**:

| Adapter key | Class | Purpose |
|---|---|---|
| `age` | `AGEAdapter` (exists) | Raw psycopg3. Works on any AGE graph with zero config. Introspection by sampling + `ag_catalog`. Data exploration path. |
| `age-orm` | `AGEOrmAdapter` (new) | Loads a user-specified Python module of `Vertex` / `Edge` model classes. Drives schema / validation / CRUD through age-orm. Registered-model-only. |

**Why split:**
- Config shapes are fundamentally different (models_path vs. no models_path).
- Feature sets diverge cleanly — model-aware can lean all-in on Pydantic validation, typed CRUD, relationship-driven linked-data, form generation. Raw stays lean.
- Clear mental model for the user: "have models → pick `age-orm`. Just browsing → pick `age`."
- Each evolves on its own axis. Raw adapter tracks introspection improvements; model-aware tracks age-orm versions.

**Why NOT inherit `AGEOrmAdapter` from `AGEAdapter`:** the two will diverge, and a shared base class will become fragile. Instead, extract shared primitives — `_parse_agtype`, `_check_ident`, `_cypher_literal`, `_setup_connection`, the `_sql`/`_cypher` helpers — into `backend/gde/adapters/_age_common.py` and have both adapters compose them.

## Why the second adapter is worth building — AGE's schema gap

This is the strongest technical reason for the split, and it should inform the design.

**AGE does not enforce any property schema.** A vertex with label `Person` can have any keys with any types. There is no:
- JSON Schema / JSON-Schema-like validator
- `CREATE CONSTRAINT` / node-key constraints
- Property existence constraints (Neo4j's `ASSERT exists(n.name)`)
- Uniqueness constraints at the property level (only the implicit graphid is unique)
- Typed properties — `properties` is a single agtype blob per row

**What AGE does expose (all the `age` adapter has to work with):**

| Surface | Shape | Gives you |
|---|---|---|
| `ag_catalog.ag_graph` | PG table | Graph name, namespace, graphid |
| `ag_catalog.ag_label` | PG table | Per-graph labels: name, kind (`'v'` / `'e'`), physical table, seq_name |
| `<graph_ns>.<label_name>` | PG table | `id` (agtype), `properties` (agtype). Edges add `start_id`, `end_id`. |
| `ag_catalog.age_*` helpers | PG functions | `create_graph`, `drop_graph`, `create_vlabel`, `create_elabel`, `create_property_index` (AGE 1.5+) |

**Consequence:** the raw adapter must infer a "schema" by sampling live rows. This is structurally lossy — nullable fields missing from the sample get dropped, and type inference is wrong whenever rows disagree (`age: 30` on one row, `age: "thirty"` on another). There is no fix for this within the raw adapter.

**The age-orm adapter solves this.** Pydantic models ARE the schema: exact field names, types, nullability, defaults, validators, enums. That's deterministic schema the raw path literally cannot produce.

A second-order benefit: server-side enforcement can only come from PostgreSQL-level CHECK constraints on the agtype `properties` column. It's non-idiomatic and fragile. Treat as last-resort if ever needed.

## What remains to be done in GDE

### Immediate (before the `age-orm` adapter)

- [ ] **Commit the current uncommitted adapter work** as the baseline. That includes `age.py`, `arangodb.py`, and the `adapters/__init__.py` registry changes already made. The injection fix described above is part of this commit. Suggested message: `Harden AGE adapter: validate identifiers, escape Cypher literals`.
- [ ] Optional defense-in-depth: validate `graph_name` in `AGEAdapter.__init__` (same regex as labels — graph names are identifiers too).

### Scaffold `AGEOrmAdapter`

- [ ] Add `age-orm` as a backend dependency: `uv add age-orm` in `backend/`. Expect Python 3.12+; GDE currently requires 3.13, so that's fine.
- [ ] Create `backend/gde/adapters/age_orm.py` with `AGEOrmAdapter(DatabaseAdapter)`.
- [ ] Config shape:
  ```python
  AGEOrmAdapter(
      host=..., port=..., database=..., user=..., password=...,
      graph_name="social",
      models_path="/abs/path/to/models.py",  # or dotted module, see below
  )
  ```
- [ ] On `connect()`:
  1. `importlib.util.spec_from_file_location` to load the file (if path-based) OR `importlib.import_module` (if dotted).
  2. Walk the module dict, collect `Vertex` / `Edge` subclasses.
  3. Build `{label: ModelClass}` map keyed on `__label__`.
  4. Instantiate `age_orm.Database(...)` and `graph = db.graph(graph_name, create=False)`.
- [ ] Implement methods:
  - `list_entities()` → **union** of registered model labels and `ag_catalog.ag_label` (so labels written outside the models still show up).
  - `get_structure()` → from Pydantic schema when a model exists; fall back to the shared sampling introspection helper otherwise.
  - `get_data()` → `graph.query(Model).filter(...).all()` if the label is registered; else delegate to sampling path.
  - `get_linked_data()` → use age-orm `relationship()` descriptors if declared on the model; else delegate.
  - `create_record` / `update_record` / `delete_record` → instantiate the model, validate via Pydantic, call `graph.add / update / delete`.
  - `execute_query()` → raw Cypher through age-orm's `graph.cypher(...)` — the REPL stays Cypher-level for both adapters (no age-orm query-builder in the query panel).
- [ ] Register in `backend/gde/adapters/__init__.py`:
  ```python
  from .age_orm import AGEOrmAdapter
  ADAPTERS["age-orm"] = AGEOrmAdapter
  ```

### Refactor

- [ ] Create `backend/gde/adapters/_age_common.py`. Move shared helpers: `_parse_agtype`, `_vertex_to_record`, `_edge_to_record`, `_check_ident`, `_cypher_literal`, `_setup_connection`, `_IDENT_RE`, `_AGTYPE_RE`, `_TYPE_MAP`, `_parse_return_columns`. Both adapters import from it.
- [ ] Decide ID convention for the URL path. age-orm models have a `_graph_id` (int). The raw adapter uses AGE's `id(n)` (also int). Keep `record_id: str` at the HTTP boundary and parse to int in each adapter — same as today.

### Frontend follow-ups

- [ ] Connection-config UI needs to accept `models_path` when adapter is `age-orm`. Hide the field for `age`.
- [ ] Detail-panel form: if the adapter returns a Pydantic-derived `EntityStructure` (required fields, enums, validators), generate proper form inputs (dropdowns for enums, required markers, type-aware widgets) instead of free-text.
- [ ] Query panel: no change required — Cypher for both adapters. Confirm syntax highlighting works with the age-orm adapter.

### Testing

- [ ] Unit tests for `AGEOrmAdapter` with a models fixture + real AGE via podman compose (see age-forge `containers/podman-compose-quick.yml`).
- [ ] End-to-end: open GDE → configure `age-orm` adapter pointing at a models file → list entities, browse data, edit a record, run a Cypher query.

## Open questions

- **Model drift.** If someone adds a property to a vertex via Cypher without updating the model, the `age-orm` adapter's `get_structure` won't show it. Options: (a) "refresh from live data" button that merges sampled fields into the model-derived structure, (b) always merge as a secondary signal. Defer until seen in practice.
- **Hosted multi-tenant.** Importing user-supplied Python files is fine for self-hosted GDE (user owns the file). If GDE ever becomes hosted, the `age-orm` adapter needs sandboxing or a sandboxed models-DSL — don't expose it naively.
- **Models-module discovery format.** File path vs. dotted module. Suggest starting with absolute file path (more predictable for desktop users) and adding dotted-module support later if a Python-package workflow emerges.

## Pointers

- age-orm source: `/MyWork/Projects/age-forge/age-orm/age_orm/`
- age-orm docs: `https://age-forge.github.io/docs/`
- age-forge project notes & benchmarks: `/MyWork/Projects/age-forge/`
- Existing GDE adapter under modification: `backend/gde/adapters/age.py`
- Adapter base interface: `backend/gde/adapters/base.py`
- Adapter registry: `backend/gde/adapters/__init__.py`
- AGE container (for local testing): `/MyWork/Projects/age-forge/containers/podman-compose-quick.yml` — AGE at `localhost:5433`, user `ageuser`, password `agepassword`, db `agedb`.
