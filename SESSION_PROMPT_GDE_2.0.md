# GDE 2.0 Implementation Session

## Context

You are continuing work on **GDE (Graph Data Explorer) 2.0**, a major overhaul of the graph exploration platform. The project is located at `/MyWork/Projects/gde` on the `gde-2.0` branch.

## Background

GDE is a full-stack application (Vue 3 + FastAPI) for exploring graph databases. Version 1.x was ArangoDB-specific. Version 2.0 transforms it into a **universal graph exploration platform**.

### Key Documents
- **`/MyWork/Projects/gde/GDE_2.0_PLAN.md`** - Comprehensive migration plan (READ THIS FIRST)
- **`/MyWork/Projects/gde/MIGRATION_PLAN.md`** - Original 1.x migration history (60% complete)
- **`/MyWork/Projects/gde/CLAUDE.md`** - Development guidelines

## GDE 2.0 Architecture

| Area | Status |
|------|--------|
| **UI Library** | PrimeVue 4 with Aura theme (done) |
| **Layout** | Single-page with Splitter, 4-tab right panel (done) |
| **Storage** | File-based `.gde.json` via File System Access API (done) |
| **Graph Viz** | Vue Flow 1.48.x with 7 custom node components (done) |
| **Theme** | Light/dark via `.gde-dark` + `--gde-*` CSS vars (done) |
| **Detail Panel** | Node/edge inspection on click with edit button (done) |
| **Database** | Adapter pattern (PostgreSQL done, ArangoDB/AGE pending) |
| **Backend** | FastAPI — needed for database connections, not for local graph editing |

## What's Done

- PrimeVue 4 migration (Vuetify fully removed)
- Single-page layout with graph canvas + right panel (Details, Database, Nodes, Fields tabs)
- File-based graph storage (`.gde.json` open/save/save-as)
- 10 node types, 6 edge types with schema fields and titleField
- Detail panel showing node/edge data on click
- Node/edge selection, Delete/Backspace removal
- Search with fitView centering and auto-select
- Edge labels and style editing (bezier/smooth/straight)
- All 7 node components cleaned up for GDE 2.0 (no more GDE 1.0 artifacts)
- Theme-aware CSS custom properties on all nodes and edge labels
- PostgreSQL database adapter + REST API endpoints

## What's Next (GDE)

- Database Browser tab (connect to live databases)
- ArangoDB and Apache AGE adapters
- Query panel (native SQL/AQL/Cypher)
- Linked nodes view in detail panel
- Drag-and-drop from DB browser to canvas
- Undo/redo, export (PNG/SVG/JSON)

## Future: GDE MCP App

A simplified standalone GDE as an MCP App for displaying LLM-generated graphs in conversations. Reuses DetailPanel, node components, defaultTypes, and type interfaces from GDE. See `GDE_2.0_PLAN.md` Phase 5 for full details.

## Current File Structure

```
gde/
├── backend/
│   └── gde/
│       ├── api.py              # FastAPI routes (v1 API)
│       ├── main.py             # App entry
│       ├── settings.py         # Config
│       ├── adapters/           # Multi-database adapters (v2 API)
│       │   ├── __init__.py     # Registry and exports
│       │   ├── base.py         # Abstract DatabaseAdapter
│       │   ├── postgresql.py   # PostgreSQL adapter
│       │   └── api.py          # REST endpoints for adapters
│       ├── db/                 # Models (gde_models.py, general_models.py)
│       └── utils/              # node_manager.py, crud.py
├── frontend/
│   └── src/
│       ├── main.js             # Vue entry (PrimeVue 4 + Aura theme)
│       ├── App.vue             # Root component
│       ├── GDEMainVueFlow.vue  # Main graph UI (canvas, toolbar, right panel)
│       ├── defaultTypes.ts     # 10 node types, 6 edge types
│       ├── components/
│       │   ├── nodes/          # 7 custom Vue Flow nodes (Default, Person, Organization, Icon, Image, General, Titled)
│       │   ├── DetailPanel.vue # Node/edge detail view (click to inspect)
│       │   ├── NodeEditor.vue  # Modal editor for node/edge fields
│       │   ├── FileMenu.vue    # File open/save/new
│       │   ├── DatabaseBrowser.vue
│       │   ├── NodeTypeManager.vue
│       │   ├── FieldManager.vue
│       │   ├── ThemeToggle.vue
│       │   └── DataEditor.vue
│       ├── stores/app.ts       # Pinia store (file state, types, layout)
│       └── services/
│           ├── fileService.ts  # File System Access API, type interfaces
│           └── adapters.ts     # Connection config types
├── GDE_2.0_PLAN.md             # Plan including MCP app phase
└── CLAUDE.md                   # Dev guidelines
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

## Key Entry Points

**Frontend (main graph editing):**
- `frontend/src/GDEMainVueFlow.vue` — main app: canvas, toolbar, selection, right panel
- `frontend/src/stores/app.ts` — Pinia store: file state, node/edge types
- `frontend/src/services/fileService.ts` — type interfaces, file I/O
- `frontend/src/defaultTypes.ts` — built-in node/edge type definitions
- `frontend/src/components/DetailPanel.vue` — node/edge detail view

**Backend (database connections):**
- `backend/gde/adapters/base.py` — abstract `DatabaseAdapter` interface
- `backend/gde/adapters/postgresql.py` — PostgreSQL adapter (done)
- `backend/gde/adapters/api.py` — REST endpoints for adapter operations
- Remaining: `arangodb.py`, `age.py` adapters + tests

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
