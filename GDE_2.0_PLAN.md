# GDE 2.0 - Complete Overhaul Plan

## Executive Summary

GDE 2.0 represents a major evolution of Graph Data Explorer, transforming it from an ArangoDB-specific tool to a **universal graph exploration platform** supporting multiple databases.

### Key Changes in 2.0

| Area | GDE 1.x | GDE 2.0 |
|------|---------|---------|
| **Database** | ArangoDB only | Multi-database (ArangoDB, Apache AGE, extensible) |
| **UI Library** | Vuetify 3 | PrimeVue 4 |
| **Layout** | Multi-window | Single-page with panels |
| **Vue Flow** | 1.46.4 | 1.48.x (latest) |
| **Backend** | Direct arango-orm | Adapter pattern |

---

## Phase 1: Vuetify 3 to PrimeVue 4 Migration

### 1.1 Component Mapping

| Vuetify 3 | PrimeVue 4 | Notes |
|-----------|------------|-------|
| `v-app` | N/A | Not needed, use CSS |
| `v-app-bar` | `Menubar` or `Toolbar` | Toolbar is simpler |
| `v-main` | N/A | Standard div |
| `v-btn` | `Button` | Similar API |
| `v-btn-toggle` | `SelectButton` | For edge type selection |
| `v-text-field` | `InputText` / `IconField` | IconField for search |
| `v-select` | `Select` | Similar API |
| `v-switch` | `ToggleSwitch` | For link mode |
| `v-dialog` | `Dialog` | Similar API |
| `v-card` | `Card` | Similar structure |
| `v-card-title` | Card with `header` slot | Slot-based |
| `v-card-text` | Card with default slot | Slot-based |
| `v-table` | `DataTable` | Much more powerful |
| `v-icon` | PrimeIcons or custom | Different icon system |
| `v-container/row/col` | PrimeFlex CSS | Utility classes |
| `v-spacer` | PrimeFlex `flex-grow-1` | CSS utility |
| `v-divider` | `Divider` | Similar |

### 1.2 Theme System Migration

**Vuetify (Current):**
```javascript
// plugins/vuetify.js
createVuetify({
  theme: {
    defaultTheme: 'dark',
    themes: {
      light: { colors: { primary: '#1976D2', ... } },
      dark: { colors: { primary: '#2196F3', ... } }
    }
  }
})
```

**PrimeVue 4 (Target):**
```javascript
// main.js
import PrimeVue from 'primevue/config';
import Aura from '@primeuix/themes/aura';

app.use(PrimeVue, {
  theme: {
    preset: Aura,
    options: {
      prefix: 'p',
      darkModeSelector: '.gde-dark',
      cssLayer: false
    }
  }
});
```

**Theme Toggle Implementation:**
```vue
<!-- components/ThemeToggle.vue -->
<script setup>
import { ref, onMounted } from 'vue';

const isDark = ref(false);

onMounted(() => {
  const saved = localStorage.getItem('gde-theme-preference');
  isDark.value = saved === 'dark' ||
    (!saved && window.matchMedia('(prefers-color-scheme: dark)').matches);
  applyTheme();
});

function toggleTheme() {
  isDark.value = !isDark.value;
  applyTheme();
  localStorage.setItem('gde-theme-preference', isDark.value ? 'dark' : 'light');
}

function applyTheme() {
  document.documentElement.classList.toggle('gde-dark', isDark.value);
}
</script>

<template>
  <Button
    :icon="isDark ? 'pi pi-sun' : 'pi pi-moon'"
    @click="toggleTheme"
    text
    rounded
  />
</template>
```

### 1.3 CSS Variable Migration

**Vuetify CSS Variables → PrimeVue Design Tokens:**

| Vuetify | PrimeVue |
|---------|----------|
| `--v-theme-surface` | `--p-surface-0` to `--p-surface-900` |
| `--v-theme-on-surface` | `--p-text-color` |
| `--v-theme-primary` | `--p-primary-color` |
| `--v-theme-secondary` | `--p-surface-500` |
| `--v-theme-background` | `--p-surface-ground` |
| `--v-border-color` | `--p-surface-border` |

**Migration Script for Styles:**
```bash
# Find all Vuetify CSS variable usages
grep -r "var(--v-theme" frontend/src/ --include="*.vue" --include="*.css"
```

### 1.4 File-by-File Migration

#### `frontend/src/main.js`
```javascript
// BEFORE
import { createVuetify } from 'vuetify'
import 'vuetify/styles'

// AFTER
import PrimeVue from 'primevue/config'
import Aura from '@primeuix/themes/aura'
import 'primeicons/primeicons.css'

// PrimeFlex for layout utilities
import 'primeflex/primeflex.css'
```

#### `frontend/src/App.vue`
```vue
<!-- BEFORE -->
<template>
  <v-app>
    <router-view />
  </v-app>
</template>

<!-- AFTER -->
<template>
  <div class="gde-app">
    <router-view />
  </div>
</template>
```

#### `frontend/src/GDEMainVueFlow.vue` (Primary Migration)

**Toolbar Section:**
```vue
<!-- BEFORE: Vuetify -->
<v-app-bar density="compact" flat>
  <template v-slot:prepend>
    <v-app-bar-nav-icon :icon="mdiGraph" />
  </template>
  <v-btn :icon="mdiFilePlus" @click="newGraph" />
  <v-btn :icon="mdiBookOpenBlankVariantOutline" @click="loadGraph" />
  <v-btn :icon="mdiContentSave" @click="saveGraph" />
  <v-spacer />
  <v-text-field v-model="graphName" label="Graph Name" />
  <v-spacer />
  <v-text-field v-model="searchQuery" :prepend-inner-icon="mdiMagnify" />
  <v-switch v-model="linkMode" label="Link Mode" color="orange" />
  <ThemeToggle />
</v-app-bar>

<!-- AFTER: PrimeVue -->
<Toolbar class="gde-toolbar">
  <template #start>
    <i class="pi pi-sitemap gde-logo"></i>
    <Button icon="pi pi-file-plus" @click="newGraph" text />
    <Button icon="pi pi-folder-open" @click="loadGraph" text />
    <Button icon="pi pi-save" @click="saveGraph" text />
    <Divider layout="vertical" />
    <InputText v-model="graphName" placeholder="Graph Name" class="w-12rem" />
  </template>
  <template #center>
    <IconField>
      <InputIcon class="pi pi-search" />
      <InputText v-model="searchQuery" placeholder="Search nodes..." />
    </IconField>
  </template>
  <template #end>
    <ToggleSwitch v-model="linkMode" />
    <label class="ml-2 mr-4">Link Mode</label>
    <ThemeToggle />
  </template>
</Toolbar>
```

**Dialog Section:**
```vue
<!-- BEFORE: Vuetify -->
<v-dialog v-model="showNodeEditor" width="auto" scrollable>
  <v-card min-width="400">
    <v-card-title>Edit Node</v-card-title>
    <v-card-text>
      <!-- content -->
    </v-card-text>
    <v-card-actions>
      <v-spacer />
      <v-btn @click="cancel">Cancel</v-btn>
      <v-btn @click="save" color="primary">Save</v-btn>
    </v-card-actions>
  </v-card>
</v-dialog>

<!-- AFTER: PrimeVue -->
<Dialog v-model:visible="showNodeEditor" header="Edit Node" modal :style="{ width: '30rem' }">
  <!-- content -->
  <template #footer>
    <Button label="Cancel" @click="cancel" text />
    <Button label="Save" @click="save" />
  </template>
</Dialog>
```

### 1.5 Package.json Changes

```json
{
  "dependencies": {
    // REMOVE
    "vuetify": "^3.10.2",

    // ADD
    "primevue": "^4.3.0",
    "@primeuix/themes": "^1.0.0",
    "primeicons": "^7.0.0",
    "primeflex": "^4.0.0"
  },
  "devDependencies": {
    // REMOVE
    "vite-plugin-vuetify": "^2.1.2"
  }
}
```

### 1.6 Migration Checklist

#### Core Setup
- [ ] Install PrimeVue 4 and dependencies
- [ ] Configure PrimeVue in main.js with Aura theme
- [ ] Set up dark mode selector (`.gde-dark`)
- [ ] Add PrimeFlex for layout utilities
- [ ] Remove Vuetify plugin and configuration

#### Component Migration (by file)
- [ ] `App.vue` - Remove v-app wrapper
- [ ] `GDEMainVueFlow.vue` - Main UI (toolbar, dialogs)
- [ ] `ThemeToggle.vue` - Use PrimeVue Button + class toggle
- [ ] `NodeEditor.vue` - Forms, buttons, dialogs
- [ ] `DataEditor.vue` - Layout with PrimeFlex
- [ ] `Field.vue` - InputText, Select components
- [ ] `ConfigurationPanel.vue` - Card, buttons, tabs
- [ ] `NodeInfoDisplay.vue` - DataTable (enhanced!)

#### Style Migration
- [ ] Replace `--v-theme-*` CSS variables with PrimeVue tokens
- [ ] Convert Vuetify utility classes to PrimeFlex
- [ ] Update custom component styles

#### Testing
- [ ] Visual regression testing
- [ ] Interaction testing (dialogs, forms)
- [ ] Theme toggle functionality
- [ ] Responsive layout

---

## Phase 2: Single-Page Layout Conversion

### 2.1 Current Multi-Window Architecture

```
┌─────────────────────────────┐    ┌─────────────────────────────┐
│   Main Window               │    │   Detail Window             │
│   GDEMainVueFlow.vue        │───▶│   GDEDetail.vue             │
│   - Graph canvas            │    │   - Node properties         │
│   - Toolbar                 │    │   - Linked data             │
│                             │    │                             │
│   window.open() ────────────│───▶│   window.postMessage()      │
└─────────────────────────────┘    └─────────────────────────────┘
```

### 2.2 New Single-Page Layout

```
┌─────────────────────────────────────────────────────────────────────┐
│ Toolbar: [DB] [Graph] [New] [Load] [Save] | [Search] | [Link] [Theme] │
├───────────────────────────────────────────┬─────────────────────────┤
│                                           │                         │
│                                           │   Splitter Panel        │
│   Graph Canvas                            │   ┌───────────────────┐ │
│   (Vue Flow)                              │   │ Node Properties   │ │
│                                           │   │ - Key: value      │ │
│                                           │   │ - Key: value      │ │
│   [Minimap]                               │   ├───────────────────┤ │
│                                           │   │ Linked Nodes      │ │
│                                           │   │ - Node A (expand) │ │
│                                           │   │ - Node B (expand) │ │
│                                           │   └───────────────────┘ │
├───────────────────────────────────────────┴─────────────────────────┤
│ Query Panel (collapsible)                                    [▲/▼]  │
│ ┌─────────────────────────────────────────────────────────────────┐ │
│ │ SELECT * FROM cypher('graph', $$ MATCH (n) RETURN n $$)         │ │
│ └─────────────────────────────────────────────────────────────────┘ │
│ [Run Query]                                        Results: 42 rows │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.3 PrimeVue Components for Layout

```vue
<template>
  <div class="gde-app flex flex-column h-screen">
    <!-- Toolbar -->
    <Toolbar class="gde-toolbar flex-shrink-0">
      <!-- ... toolbar content ... -->
    </Toolbar>

    <!-- Main Content with Splitter -->
    <Splitter class="flex-grow-1" style="border: none">
      <SplitterPanel :size="75" :minSize="50">
        <!-- Vue Flow Graph Canvas -->
        <VueFlow v-model="elements" class="h-full">
          <Background />
          <MiniMap />
          <Controls />
        </VueFlow>
      </SplitterPanel>

      <SplitterPanel :size="25" :minSize="15">
        <!-- Detail Panel -->
        <div class="detail-panel h-full overflow-auto p-3">
          <Card v-if="selectedNode">
            <template #title>{{ selectedNode.data.label }}</template>
            <template #content>
              <DataTable :value="nodeProperties" size="small">
                <Column field="key" header="Property" />
                <Column field="value" header="Value" />
              </DataTable>
            </template>
          </Card>

          <Card v-if="linkedNodes.length" class="mt-3">
            <template #title>Linked Nodes</template>
            <template #content>
              <TreeTable :value="linkedNodes" :expandedKeys="expandedKeys">
                <Column field="label" header="Node" expander />
                <Column field="relationship" header="Relationship" />
              </TreeTable>
            </template>
          </Card>
        </div>
      </SplitterPanel>
    </Splitter>

    <!-- Query Panel (collapsible) -->
    <Panel
      header="Query Editor"
      toggleable
      :collapsed="queryPanelCollapsed"
      @toggle="queryPanelCollapsed = $event.value"
      class="flex-shrink-0"
    >
      <div class="flex gap-2">
        <div class="flex-grow-1">
          <Codemirror v-model="queryText" :extensions="[cypher()]" />
        </div>
        <Button label="Run" icon="pi pi-play" @click="runQuery" />
      </div>
      <div v-if="queryResults" class="mt-2">
        <DataTable :value="queryResults" size="small" scrollable scrollHeight="200px">
          <Column v-for="col in resultColumns" :key="col" :field="col" :header="col" />
        </DataTable>
      </div>
    </Panel>
  </div>
</template>
```

### 2.4 Files to Modify/Create

| File | Action | Description |
|------|--------|-------------|
| `GDEMainVueFlow.vue` | Modify | Remove multi-window, add Splitter layout |
| `GDEDetail.vue` | Delete | Merge into detail panel component |
| `DetailPanel.vue` | Create | Extracted detail view component |
| `QueryPanel.vue` | Create | New query editor component |
| `LinkedNodesTree.vue` | Create | TreeTable for linked nodes |

### 2.5 State Management Updates

```typescript
// stores/app.ts - Add detail panel state
export const useAppStore = defineStore('app', () => {
  // Existing state
  const nodeTypes = ref<NodeType[]>([]);
  const collections = ref<CollectionConfig[]>([]);

  // New state for single-page layout
  const selectedNode = ref<Node | null>(null);
  const selectedEdge = ref<Edge | null>(null);
  const detailPanelVisible = ref(true);
  const queryPanelCollapsed = ref(true);
  const linkedNodes = ref<LinkedNode[]>([]);

  // Actions
  async function selectNode(nodeId: string) {
    selectedNode.value = await fetchNodeDetails(nodeId);
    linkedNodes.value = await fetchLinkedNodes(nodeId);
  }

  return {
    nodeTypes, collections,
    selectedNode, selectedEdge,
    detailPanelVisible, queryPanelCollapsed,
    linkedNodes,
    selectNode
  };
});
```

---

## Phase 3: Database Adapter Architecture

### 3.0 Design Philosophy

The adapter architecture is intentionally **simple and flexible**:

- **Native query languages** - Each database uses its own query language (SQL, AQL, Cypher). No query abstraction layer.
- **Three core operations** - Structure, Data, and Links. Start minimal, evolve based on usage patterns.
- **CRUD is optional** - Adapters can be read-only; write operations raise `NotImplementedError` by default.

### 3.1 Adapter Interface

```python
# backend/gde/adapters/base.py
from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel

class EntityStructure(BaseModel):
    """Schema/structure of an entity (table, collection, vertex label, etc.)"""
    name: str
    entity_type: str  # "table", "vertex", "edge", "collection", etc.
    fields: list[dict[str, Any]]  # [{name, type, nullable, default, ...}]
    primary_key: str | list[str] | None = None
    # For edges/relationships
    source_entity: str | None = None
    target_entity: str | None = None

class EntityData(BaseModel):
    """Data from an entity with pagination info."""
    entity_name: str
    records: list[dict[str, Any]]
    total_count: int | None = None  # None if unknown/expensive to compute
    offset: int = 0
    limit: int = 100

class LinkedData(BaseModel):
    """Linked/related data for a specific record."""
    source_id: str
    links: list[dict[str, Any]]  # [{entity, relationship, direction, records}]

class DatabaseAdapter(ABC):
    """
    Abstract base class for database adapters.

    Each adapter uses its native query language (SQL, AQL, Cypher, etc.)
    and exposes a minimal interface for structure, data, and links.
    """

    # -- Connection lifecycle --

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the database."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close database connection."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if connection is healthy."""
        pass

    # -- Discovery --

    @abstractmethod
    async def list_entities(self) -> list[str]:
        """List all entities (tables, collections, vertex labels, etc.)."""
        pass

    # -- Structure --

    @abstractmethod
    async def get_structure(self, entity_name: str) -> EntityStructure:
        """Get the structure/schema of an entity."""
        pass

    # -- Data --

    @abstractmethod
    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None
    ) -> EntityData:
        """Get data from an entity with optional filtering."""
        pass

    @abstractmethod
    async def get_record(self, entity_name: str, record_id: str) -> dict[str, Any] | None:
        """Get a single record by its ID/key."""
        pass

    # -- Links --

    @abstractmethod
    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,  # Filter to specific related entity
        direction: str = "both"  # "outbound", "inbound", "both"
    ) -> LinkedData:
        """Get linked/related data for a record (edges, foreign keys, etc.)."""
        pass

    # -- Native queries --

    @abstractmethod
    async def execute_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict]:
        """Execute a native query (SQL, AQL, Cypher, etc.)."""
        pass

    # -- CRUD (optional, default raises NotImplementedError) --

    async def create_record(self, entity_name: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create a new record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")

    async def update_record(self, entity_name: str, record_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update a record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        """Delete a record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")
```

### 3.2 PostgreSQL Adapter (First Implementation)

PostgreSQL is the first adapter because:
- Most widely used relational database
- Foreign keys provide natural "link" relationships
- Well-understood schema introspection via `information_schema`
- `asyncpg` provides excellent async support

```python
# backend/gde/adapters/postgresql.py
import asyncpg
from .base import DatabaseAdapter, EntityStructure, EntityData, LinkedData

class PostgreSQLAdapter(DatabaseAdapter):
    """PostgreSQL adapter using asyncpg."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        database: str = "postgres",
        user: str = "postgres",
        password: str = "",
        schema: str = "public"
    ):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.schema = schema
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password,
            min_size=2,
            max_size=10
        )

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()

    async def health_check(self) -> bool:
        if not self._pool:
            return False
        try:
            async with self._pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            return True
        except Exception:
            return False

    async def list_entities(self) -> list[str]:
        """List all tables in the schema."""
        async with self._pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = $1
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """, self.schema)
            return [row["table_name"] for row in rows]

    async def get_structure(self, entity_name: str) -> EntityStructure:
        """Get table structure including columns and primary key."""
        async with self._pool.acquire() as conn:
            # Get columns
            columns = await conn.fetch("""
                SELECT
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length
                FROM information_schema.columns
                WHERE table_schema = $1 AND table_name = $2
                ORDER BY ordinal_position
            """, self.schema, entity_name)

            # Get primary key
            pk_rows = await conn.fetch("""
                SELECT a.attname
                FROM pg_index i
                JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
                WHERE i.indrelid = $1::regclass AND i.indisprimary
            """, f"{self.schema}.{entity_name}")

            pk = [row["attname"] for row in pk_rows]

            return EntityStructure(
                name=entity_name,
                entity_type="table",
                fields=[
                    {
                        "name": col["column_name"],
                        "type": col["data_type"],
                        "nullable": col["is_nullable"] == "YES",
                        "default": col["column_default"],
                        "max_length": col["character_maximum_length"]
                    }
                    for col in columns
                ],
                primary_key=pk[0] if len(pk) == 1 else pk if pk else None
            )

    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None
    ) -> EntityData:
        """Get rows from a table."""
        async with self._pool.acquire() as conn:
            # Build query with optional filters
            query = f'SELECT * FROM "{self.schema}"."{entity_name}"'
            params = []

            if filters:
                conditions = []
                for i, (key, value) in enumerate(filters.items(), 1):
                    conditions.append(f'"{key}" = ${i}')
                    params.append(value)
                query += " WHERE " + " AND ".join(conditions)

            # Add pagination
            param_offset = len(params) + 1
            query += f" LIMIT ${param_offset} OFFSET ${param_offset + 1}"
            params.extend([limit, offset])

            rows = await conn.fetch(query, *params)

            # Get total count (can be expensive for large tables)
            count_query = f'SELECT COUNT(*) FROM "{self.schema}"."{entity_name}"'
            if filters:
                count_params = list(filters.values())
                conditions = [f'"{k}" = ${i}' for i, k in enumerate(filters.keys(), 1)]
                count_query += " WHERE " + " AND ".join(conditions)
                total = await conn.fetchval(count_query, *count_params)
            else:
                total = await conn.fetchval(count_query)

            return EntityData(
                entity_name=entity_name,
                records=[dict(row) for row in rows],
                total_count=total,
                offset=offset,
                limit=limit
            )

    async def get_record(self, entity_name: str, record_id: str) -> dict[str, Any] | None:
        """Get a single record by primary key."""
        structure = await self.get_structure(entity_name)
        pk = structure.primary_key

        if not pk:
            raise ValueError(f"Table {entity_name} has no primary key")

        pk_col = pk if isinstance(pk, str) else pk[0]

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f'SELECT * FROM "{self.schema}"."{entity_name}" WHERE "{pk_col}" = $1',
                record_id
            )
            return dict(row) if row else None

    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,
        direction: str = "both"
    ) -> LinkedData:
        """Get related records via foreign keys."""
        links = []

        async with self._pool.acquire() as conn:
            # Outbound: this table references other tables
            if direction in ("outbound", "both"):
                outbound_fks = await conn.fetch("""
                    SELECT
                        kcu.column_name,
                        ccu.table_name AS foreign_table,
                        ccu.column_name AS foreign_column
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage ccu
                        ON ccu.constraint_name = tc.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = $1
                    AND tc.table_name = $2
                """, self.schema, entity_name)

                for fk in outbound_fks:
                    if link_entity and fk["foreign_table"] != link_entity:
                        continue

                    # Get the FK value from our record
                    record = await self.get_record(entity_name, record_id)
                    if record and record.get(fk["column_name"]):
                        fk_value = record[fk["column_name"]]
                        related = await conn.fetch(
                            f'SELECT * FROM "{self.schema}"."{fk["foreign_table"]}" WHERE "{fk["foreign_column"]}" = $1',
                            fk_value
                        )
                        links.append({
                            "entity": fk["foreign_table"],
                            "relationship": f"{entity_name}.{fk['column_name']} -> {fk['foreign_table']}.{fk['foreign_column']}",
                            "direction": "outbound",
                            "records": [dict(r) for r in related]
                        })

            # Inbound: other tables reference this table
            if direction in ("inbound", "both"):
                inbound_fks = await conn.fetch("""
                    SELECT
                        tc.table_name AS referencing_table,
                        kcu.column_name AS referencing_column,
                        ccu.column_name AS referenced_column
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage ccu
                        ON ccu.constraint_name = tc.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = $1
                    AND ccu.table_name = $2
                """, self.schema, entity_name)

                for fk in inbound_fks:
                    if link_entity and fk["referencing_table"] != link_entity:
                        continue

                    related = await conn.fetch(
                        f'SELECT * FROM "{self.schema}"."{fk["referencing_table"]}" WHERE "{fk["referencing_column"]}" = $1',
                        record_id
                    )
                    links.append({
                        "entity": fk["referencing_table"],
                        "relationship": f"{fk['referencing_table']}.{fk['referencing_column']} -> {entity_name}.{fk['referenced_column']}",
                        "direction": "inbound",
                        "records": [dict(r) for r in related]
                    })

        return LinkedData(source_id=record_id, links=links)

    async def execute_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict]:
        """Execute raw SQL query."""
        async with self._pool.acquire() as conn:
            # Convert named params to positional if needed
            if params:
                # Simple named parameter replacement: :name -> $1
                import re
                param_list = []
                def replace_param(match):
                    name = match.group(1)
                    param_list.append(params[name])
                    return f"${len(param_list)}"
                query = re.sub(r":(\w+)", replace_param, query)
                rows = await conn.fetch(query, *param_list)
            else:
                rows = await conn.fetch(query)
            return [dict(row) for row in rows]

    # -- CRUD operations --

    async def create_record(self, entity_name: str, data: dict[str, Any]) -> dict[str, Any]:
        """Insert a new record."""
        columns = list(data.keys())
        placeholders = [f"${i}" for i in range(1, len(columns) + 1)]

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(f'''
                INSERT INTO "{self.schema}"."{entity_name}" ({", ".join(f'"{c}"' for c in columns)})
                VALUES ({", ".join(placeholders)})
                RETURNING *
            ''', *data.values())
            return dict(row)

    async def update_record(self, entity_name: str, record_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update an existing record."""
        structure = await self.get_structure(entity_name)
        pk = structure.primary_key
        pk_col = pk if isinstance(pk, str) else pk[0]

        set_clauses = [f'"{k}" = ${i}' for i, k in enumerate(data.keys(), 1)]
        pk_param = len(data) + 1

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(f'''
                UPDATE "{self.schema}"."{entity_name}"
                SET {", ".join(set_clauses)}
                WHERE "{pk_col}" = ${pk_param}
                RETURNING *
            ''', *data.values(), record_id)
            return dict(row) if row else None

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        """Delete a record."""
        structure = await self.get_structure(entity_name)
        pk = structure.primary_key
        pk_col = pk if isinstance(pk, str) else pk[0]

        async with self._pool.acquire() as conn:
            result = await conn.execute(f'''
                DELETE FROM "{self.schema}"."{entity_name}"
                WHERE "{pk_col}" = $1
            ''', record_id)
            return result == "DELETE 1"
```

### 3.3 Future Adapters

| Adapter | Query Language | Links Via | Priority |
|---------|---------------|-----------|----------|
| PostgreSQL | SQL | Foreign keys | ✅ First |
| ArangoDB | AQL | Edge collections | Next |
| Apache AGE | Cypher (via SQL) | Graph edges | Next |
| Neo4j | Cypher | Relationships | Future |
| SQLite | SQL | Foreign keys | Future |

### 3.4 Adapter Registry

```python
# backend/gde/adapters/__init__.py
from typing import Type
from .base import DatabaseAdapter
from .postgresql import PostgreSQLAdapter

# Registry of available adapters
ADAPTERS: dict[str, Type[DatabaseAdapter]] = {
    "postgresql": PostgreSQLAdapter,
    # "arangodb": ArangoDBAdapter,  # TODO
    # "age": AGEAdapter,  # TODO
}

def get_adapter_class(adapter_type: str) -> Type[DatabaseAdapter]:
    """Get an adapter class by type name."""
    if adapter_type not in ADAPTERS:
        raise ValueError(f"Unknown adapter: {adapter_type}. Available: {list(ADAPTERS.keys())}")
    return ADAPTERS[adapter_type]

def list_available_adapters() -> list[str]:
    """List all registered adapter types."""
    return list(ADAPTERS.keys())
```

### 3.5 API Endpoints

```python
# backend/gde/api.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from .adapters import get_adapter_class, list_available_adapters, DatabaseAdapter

router = APIRouter(prefix="/api/v2")

# Active connections
_connections: dict[str, DatabaseAdapter] = {}

class ConnectionConfig(BaseModel):
    name: str  # Connection display name
    adapter: str  # "postgresql", "arangodb", etc.
    config: dict  # Adapter-specific configuration

@router.get("/adapters")
async def get_adapters():
    """List available adapter types."""
    return list_available_adapters()

@router.post("/connections")
async def create_connection(conn_config: ConnectionConfig):
    """Create a new database connection."""
    adapter_class = get_adapter_class(conn_config.adapter)
    adapter = adapter_class(**conn_config.config)
    await adapter.connect()

    if not await adapter.health_check():
        raise HTTPException(500, "Connection health check failed")

    _connections[conn_config.name] = adapter
    return {"status": "connected", "name": conn_config.name}

@router.get("/connections")
async def list_connections():
    """List active connections."""
    return list(_connections.keys())

@router.delete("/connections/{name}")
async def close_connection(name: str):
    """Close a connection."""
    if name not in _connections:
        raise HTTPException(404, f"Connection '{name}' not found")
    await _connections[name].disconnect()
    del _connections[name]
    return {"status": "disconnected"}

@router.get("/connections/{name}/entities")
async def get_entities(name: str):
    """List entities in a connection."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    return await adapter.list_entities()

@router.get("/connections/{name}/entities/{entity}/structure")
async def get_entity_structure(name: str, entity: str):
    """Get entity structure."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    return await adapter.get_structure(entity)

@router.get("/connections/{name}/entities/{entity}/data")
async def get_entity_data(name: str, entity: str, limit: int = 100, offset: int = 0):
    """Get entity data."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    return await adapter.get_data(entity, limit=limit, offset=offset)

@router.get("/connections/{name}/entities/{entity}/records/{record_id}")
async def get_record(name: str, entity: str, record_id: str):
    """Get a single record."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    record = await adapter.get_record(entity, record_id)
    if not record:
        raise HTTPException(404, "Record not found")
    return record

@router.get("/connections/{name}/entities/{entity}/records/{record_id}/links")
async def get_record_links(name: str, entity: str, record_id: str, direction: str = "both"):
    """Get linked data for a record."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    return await adapter.get_linked_data(entity, record_id, direction=direction)

@router.post("/connections/{name}/query")
async def execute_query(name: str, query: str, params: dict | None = None):
    """Execute a native query."""
    adapter = _connections.get(name)
    if not adapter:
        raise HTTPException(404, f"Connection '{name}' not found")
    return await adapter.execute_query(query, params)
```

---

## Phase 4: Vue Flow Update

### 4.1 Update to Latest Version

```bash
cd frontend
bun update @vue-flow/core @vue-flow/background @vue-flow/controls @vue-flow/minimap @vue-flow/node-toolbar
```

### 4.2 New Features to Leverage

| Feature | Version | Usage in GDE |
|---------|---------|--------------|
| `padding` option for `fitView` | 1.47.0 | Better graph centering with panel layout |
| Separate import/export types | 1.48.0 | Cleaner save/load TypeScript |
| `isMacOs` utility | 1.46.0 | Platform-specific keyboard hints |

---

## Implementation Timeline

### Week 1-2: Foundation
- [ ] Install PrimeVue 4 and configure theme
- [ ] Migrate core components (App.vue, main.js)
- [ ] Set up dark mode toggle with `.gde-dark` class
- [ ] Update Vue Flow to 1.48.x

### Week 3-4: UI Migration
- [ ] Migrate GDEMainVueFlow.vue (toolbar, dialogs)
- [ ] Migrate NodeEditor, DataEditor, Field components
- [ ] Migrate ConfigurationPanel and NodeInfoDisplay
- [ ] Convert all CSS variables to PrimeVue tokens

### Week 5-6: Layout Conversion
- [ ] Implement single-page Splitter layout
- [ ] Create DetailPanel component
- [ ] Create QueryPanel component
- [ ] Migrate multi-window logic to panel state
- [ ] Delete GDEDetail.vue

### Week 7-8: Backend Adapters
- [ ] Implement DatabaseAdapter base class
- [ ] Implement PostgreSQLAdapter (first adapter)
- [ ] Update API endpoints for multi-database
- [ ] Add database connection management
- [ ] Write tests for PostgreSQL adapter

### Week 9-10: Additional Adapters
- [ ] Implement ArangoDBAdapter
- [ ] Implement AGEAdapter (Cypher via PostgreSQL)

### Week 11-12: Integration & Testing
- [ ] End-to-end testing
- [ ] Performance optimization
- [ ] Documentation updates
- [ ] Bug fixes and polish

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| PrimeVue learning curve | Start with simple components, follow official docs |
| Theme inconsistency | Create design tokens file, use consistently |
| Breaking changes in adapters | Comprehensive unit tests for both adapters |
| Performance regression | Benchmark before/after, optimize queries |

---

## Current Status (as of Feb 2026)

### Completed
- [x] PrimeVue 4 migration (Vuetify fully removed)
- [x] Dark/light theme toggle with `.gde-dark` class
- [x] Single-page Splitter layout with right panel tabs
- [x] File-based storage (`.gde.json` via File System Access API, no backend needed)
- [x] Node type system (10 default types with fields, titleField, icons, colors)
- [x] Edge type system (6 default types)
- [x] Detail panel (node/edge properties on click, edit button, data table)
- [x] Node/edge selection with Delete/Backspace support
- [x] Search with fitView centering
- [x] Edge label display and style (bezier/smooth/straight) editing
- [x] CSS custom properties (`--gde-*`) for theme-aware node components
- [x] All 7 node components modernized (removed GDE 1.0 `gdeNode`/`displayType`/`displayValue` artifacts)
- [x] Database adapter base class + PostgreSQL adapter + API endpoints

### Remaining GDE Work
- [ ] Database Browser tab (connect to live databases via adapters)
- [ ] Query panel (native SQL/AQL/Cypher execution)
- [ ] ArangoDB adapter
- [ ] Apache AGE adapter
- [ ] Drag-and-drop from Database Browser to canvas (import records as nodes)
- [ ] Linked nodes view in detail panel (show connected nodes)
- [ ] Undo/redo
- [ ] Export (PNG, SVG, JSON)

---

## Phase 5: GDE MCP App

### Overview

A simplified, standalone version of GDE packaged as an MCP App for displaying LLM-generated graphs inside conversations. Shares components with GDE 2.0 but runs without Pinia, Vue Router, or a backend.

### Location

`/MyWork/Projects/agentic-forge/mcp-servers/mcp-gde/apps/graph-explorer/`

### Architecture

- **Single HTML file** built with `vite-plugin-singlefile` (Vue 3 + PrimeVue + Vue Flow bundled)
- **No Pinia/Router** — uses a local `useGraphState()` composable for reactive state
- **Host communication** via `useAppBridge()` composable (extends the pattern from location-picker MCP app)
- **No MCP server needed** until the app is tested and working standalone

### Components to Reuse from GDE

| GDE Component | MCP App Usage |
|---|---|
| `DetailPanel.vue` | As-is (node/edge detail view) |
| `defaultTypes.ts` | Copy (default node/edge type definitions) |
| `fileService.ts` types | Copy interfaces (`NodeData`, `EdgeData`, `GDEFile`, etc.) |
| `components/nodes/*` | Copy all 7 node components |
| `NodeEditor.vue` | Simplified version (edit in panel, no modal) |
| CSS variables (`--gde-*`) | Reuse for theme support |

### App Bridge Protocol

```typescript
// App calls on mount — host responds with GDE JSON or null
getInitialData(): Promise<GDEFile | null>

// Host can push data to app (e.g. after LLM generates a graph)
onSetInitialData(callback: (data: GDEFile) => void): void

// App pushes current graph JSON back to conversation context
updateModelContext(data: GDEFile): void
```

### Save Paths

1. **Download** — blob download as `.gde.json` (works offline)
2. **Push to conversation** — via `updateModelContext()` so the LLM can see/modify the graph

### Development & Testing

- `dev-host.html` — mock host page with sample graph data, bridge response simulator, debug panel
- Test with sample `.gde.json` files from `data/` directory
- Verify theme toggle, node/edge CRUD, detail panel, save/load

### Implementation Steps (Future)

1. Scaffold Vite project with `vite-plugin-singlefile`
2. Create `useGraphState()` composable (replaces Pinia store)
3. Create `useAppBridge()` composable (host communication)
4. Copy and adapt GDE components (nodes, DetailPanel, types)
5. Build single HTML, test with `dev-host.html`
6. Wire into MCP server once standalone app is working

---

## References

- [PrimeVue 4 Documentation](https://primevue.org/)
- [PrimeVue Theming - Styled Mode](https://primevue.org/theming/styled/)
- [Vue Flow Documentation](https://vueflow.dev/)
- [PrimeFlex CSS Utilities](https://primeflex.org/)
- [Apache AGE Documentation](https://age.apache.org/)
