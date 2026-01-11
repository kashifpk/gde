# GDE 2.0 Implementation Session

## Context

You are continuing work on **GDE (Graph Data Explorer) 2.0**, a major overhaul of the graph exploration platform. The project is located at `/MyWork/Projects/gde` on the `gde-2.0` branch.

## Background

GDE is a full-stack application (Vue 3 + FastAPI) for exploring graph databases. Version 1.x was ArangoDB-specific. Version 2.0 transforms it into a **universal graph exploration platform**.

### Key Documents
- **`/MyWork/Projects/gde/GDE_2.0_PLAN.md`** - Comprehensive migration plan (READ THIS FIRST)
- **`/MyWork/Projects/gde/MIGRATION_PLAN.md`** - Original 1.x migration history (60% complete)
- **`/MyWork/Projects/gde/CLAUDE.md`** - Development guidelines

## GDE 2.0 Changes Summary

| Area | 1.x (Current) | 2.0 (Target) |
|------|---------------|--------------|
| **Database** | ArangoDB only | Multi-database (ArangoDB, Apache AGE) |
| **UI Library** | Vuetify 3.10.2 | PrimeVue 4 |
| **Layout** | Multi-window (postMessage) | Single-page with Splitter panels |
| **Vue Flow** | 1.46.4 | 1.48.x (latest) |
| **Backend** | Direct arango-orm | Adapter pattern |

## Implementation Phases

### Phase 1: Vuetify to PrimeVue 4 Migration
- Install PrimeVue 4, @primeuix/themes (Aura), PrimeIcons, PrimeFlex
- Remove Vuetify
- Migrate 20+ components (see mapping in GDE_2.0_PLAN.md)
- Theme system: Use `.gde-dark` class selector for dark mode
- CSS variables: `--v-theme-*` → PrimeVue design tokens

### Phase 2: Single-Page Layout
- Replace multi-window with `Splitter` component
- Graph canvas (75%) | Detail panel (25%)
- Collapsible query panel at bottom
- Delete `GDEDetail.vue`, create `DetailPanel.vue`, `QueryPanel.vue`

### Phase 3: Database Adapter Architecture
- Create `backend/gde/adapters/` with:
  - `base.py` - Abstract `GraphDatabaseAdapter`
  - `arangodb.py` - ArangoDB adapter (uses arango-orm)
  - `age.py` - Apache AGE adapter (uses asyncpg)
- Update API for multi-database connections

### Phase 4: Vue Flow Update
- Update to 1.48.x
- Use new `padding` option for `fitView`

## Current File Structure

```
gde/
├── backend/
│   └── gde/
│       ├── api.py              # FastAPI routes
│       ├── main.py             # App entry
│       ├── settings.py         # Config
│       ├── db/                 # Models (gde_models.py, general_models.py)
│       └── utils/              # node_manager.py, crud.py
├── frontend/
│   └── src/
│       ├── main.js             # Vue entry (Vuetify setup HERE)
│       ├── App.vue             # Root (v-app wrapper)
│       ├── GDEMainVueFlow.vue  # Main graph UI (PRIMARY FILE)
│       ├── GDEDetail.vue       # Detail window (TO BE DELETED)
│       ├── plugins/vuetify.js  # Vuetify config (TO BE REPLACED)
│       ├── components/
│       │   ├── nodes/          # Custom Vue Flow nodes
│       │   ├── NodeEditor.vue
│       │   ├── DataEditor.vue
│       │   ├── Field.vue
│       │   ├── ConfigurationPanel.vue
│       │   ├── NodeInfoDisplay.vue
│       │   └── ThemeToggle.vue
│       ├── stores/app.ts       # Pinia store
│       ├── vueflow_utils.ts
│       ├── node_utils.ts
│       └── type_defs.ts
├── GDE_2.0_PLAN.md             # Detailed migration plan
├── MIGRATION_PLAN.md           # 1.x migration history
└── package.json / pyproject.toml
```

## Tech Stack

**Frontend:**
- Vue 3.5.21, Vue Flow 1.46.4 → 1.48.x
- Vuetify 3.10.2 → PrimeVue 4.3.x
- Pinia, Vue Router, TypeScript, Vite, Bun

**Backend:**
- Python 3.13, FastAPI, Pydantic 2.11
- arango-orm (local: /MyWork/Projects/arango-orm)
- uv for package management

## Starting Points

**To start Phase 1 (PrimeVue migration):**
1. Read `GDE_2.0_PLAN.md` section "Phase 1: Vuetify 3 to PrimeVue 4 Migration"
2. Start with `frontend/package.json` - add PrimeVue, remove Vuetify
3. Update `frontend/src/main.js` - replace Vuetify with PrimeVue config
4. Migrate `App.vue` (remove v-app)
5. Migrate `GDEMainVueFlow.vue` (main UI)

**To start Phase 3 (Adapters):**
1. Read `GDE_2.0_PLAN.md` section "Phase 3: Database Adapter Architecture"
2. Create `backend/gde/adapters/` directory
3. Implement `base.py` with abstract interface
4. Implement `arangodb.py` first (test with existing data)
5. Implement `age.py`

## Related Projects

- **arango-orm**: `/MyWork/Projects/arango-orm` (local editable dependency)
- **age-work**: `/MyWork/Projects/age-work` (AGE benchmarks, age-forge planning)
- **age-forge.github.io**: `/MyWork/Projects/age-work/age-forge.github.io` (project website)

## Commands

```bash
# Frontend
cd /MyWork/Projects/gde/frontend
bun install
bun run dev          # Dev server on :3333

# Backend
cd /MyWork/Projects/gde/backend
uv sync
uv run uvicorn gde.main:app --reload --port 8000

# Docker (full stack)
cd /MyWork/Projects/gde
./dc dev up          # Uses docker-compose.dev.yml
```

## Notes

- GDE is part of the **age-forge** ecosystem but keeps its own name (database-agnostic)
- The FastAPI backend is essential (not optional) - provides security, ORM testing, unified API
- PrimeVue was chosen over Vuetify for: design-agnostic styling, better DataTable/TreeTable, lighter weight
- Vue Flow remains the graph visualization library (still best choice for Vue 3)
