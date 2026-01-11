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

### 3.1 Adapter Interface

```python
# backend/gde/adapters/base.py
from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel

class VertexResult(BaseModel):
    id: str
    collection: str
    data: dict[str, Any]

class EdgeResult(BaseModel):
    id: str
    collection: str
    source: str
    target: str
    data: dict[str, Any]

class TraversalResult(BaseModel):
    vertices: list[VertexResult]
    edges: list[EdgeResult]

class GraphDatabaseAdapter(ABC):
    """Abstract base class for graph database adapters."""

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the database."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close database connection."""
        pass

    @abstractmethod
    async def list_graphs(self) -> list[str]:
        """List available graphs/graph names."""
        pass

    @abstractmethod
    async def list_vertex_collections(self, graph: str) -> list[str]:
        """List vertex/node collections in a graph."""
        pass

    @abstractmethod
    async def list_edge_collections(self, graph: str) -> list[str]:
        """List edge collections in a graph."""
        pass

    @abstractmethod
    async def get_vertex(self, collection: str, key: str) -> VertexResult:
        """Fetch a single vertex by key."""
        pass

    @abstractmethod
    async def get_vertices(
        self,
        collection: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None
    ) -> list[VertexResult]:
        """Fetch vertices from a collection."""
        pass

    @abstractmethod
    async def get_edge(self, collection: str, key: str) -> EdgeResult:
        """Fetch a single edge by key."""
        pass

    @abstractmethod
    async def get_edges(
        self,
        collection: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None
    ) -> list[EdgeResult]:
        """Fetch edges from a collection."""
        pass

    @abstractmethod
    async def traverse(
        self,
        start_vertex: str,
        direction: str = "outbound",  # outbound, inbound, any
        depth: int = 1,
        edge_collections: list[str] | None = None
    ) -> TraversalResult:
        """Traverse graph from a starting vertex."""
        pass

    @abstractmethod
    async def execute_query(self, query: str, bind_vars: dict | None = None) -> list[dict]:
        """Execute a native query (AQL for Arango, Cypher for AGE)."""
        pass

    @abstractmethod
    async def create_vertex(self, collection: str, data: dict) -> VertexResult:
        """Create a new vertex."""
        pass

    @abstractmethod
    async def update_vertex(self, collection: str, key: str, data: dict) -> VertexResult:
        """Update an existing vertex."""
        pass

    @abstractmethod
    async def delete_vertex(self, collection: str, key: str) -> bool:
        """Delete a vertex."""
        pass

    @abstractmethod
    async def create_edge(
        self,
        collection: str,
        source: str,
        target: str,
        data: dict | None = None
    ) -> EdgeResult:
        """Create a new edge."""
        pass

    @abstractmethod
    async def update_edge(self, collection: str, key: str, data: dict) -> EdgeResult:
        """Update an existing edge."""
        pass

    @abstractmethod
    async def delete_edge(self, collection: str, key: str) -> bool:
        """Delete an edge."""
        pass
```

### 3.2 ArangoDB Adapter

```python
# backend/gde/adapters/arangodb.py
from arango import ArangoClient
from arango_orm import Database
from .base import GraphDatabaseAdapter, VertexResult, EdgeResult, TraversalResult

class ArangoDBAdapter(GraphDatabaseAdapter):
    """ArangoDB adapter using arango-orm."""

    def __init__(
        self,
        hosts: str = "http://localhost:8529",
        database: str = "gde",
        username: str = "root",
        password: str = ""
    ):
        self.hosts = hosts
        self.database_name = database
        self.username = username
        self.password = password
        self._client: ArangoClient | None = None
        self._db: Database | None = None

    async def connect(self) -> None:
        self._client = ArangoClient(hosts=self.hosts)
        sys_db = self._client.db("_system", username=self.username, password=self.password)

        # Ensure database exists
        if self.database_name not in sys_db.databases():
            sys_db.create_database(self.database_name)

        self._db = Database(
            self._client.db(self.database_name, username=self.username, password=self.password)
        )

    async def disconnect(self) -> None:
        if self._client:
            self._client.close()

    async def list_graphs(self) -> list[str]:
        return [g["name"] for g in self._db._db.graphs()]

    async def list_vertex_collections(self, graph: str) -> list[str]:
        g = self._db._db.graph(graph)
        return list(g.vertex_collections())

    async def list_edge_collections(self, graph: str) -> list[str]:
        g = self._db._db.graph(graph)
        return [ed["edge_collection"] for ed in g.edge_definitions()]

    async def get_vertex(self, collection: str, key: str) -> VertexResult:
        doc = self._db._db.collection(collection).get(key)
        return VertexResult(
            id=doc["_id"],
            collection=collection,
            data={k: v for k, v in doc.items() if not k.startswith("_")}
        )

    async def traverse(
        self,
        start_vertex: str,
        direction: str = "outbound",
        depth: int = 1,
        edge_collections: list[str] | None = None
    ) -> TraversalResult:
        query = f"""
        FOR v, e, p IN 1..{depth} {direction.upper()} @start
        GRAPH @graph
        RETURN {{vertex: v, edge: e}}
        """
        # ... implementation
        pass

    async def execute_query(self, query: str, bind_vars: dict | None = None) -> list[dict]:
        cursor = self._db._db.aql.execute(query, bind_vars=bind_vars or {})
        return list(cursor)

    # ... remaining methods
```

### 3.3 Apache AGE Adapter

```python
# backend/gde/adapters/age.py
import asyncpg
from .base import GraphDatabaseAdapter, VertexResult, EdgeResult, TraversalResult

class AGEAdapter(GraphDatabaseAdapter):
    """Apache AGE adapter using asyncpg."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        database: str = "agedb",
        user: str = "ageuser",
        password: str = "",
        graph_name: str = "my_graph"
    ):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.graph_name = graph_name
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

        # Initialize AGE extension
        async with self._pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS age")
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()

    async def list_graphs(self) -> list[str]:
        async with self._pool.acquire() as conn:
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")
            rows = await conn.fetch("SELECT name FROM ag_catalog.ag_graph")
            return [row["name"] for row in rows]

    async def list_vertex_collections(self, graph: str) -> list[str]:
        async with self._pool.acquire() as conn:
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")
            # Get vertex labels from AGE
            query = f"""
            SELECT * FROM cypher('{graph}', $$
                MATCH (n) RETURN DISTINCT labels(n) as label
            $$) as (label agtype)
            """
            rows = await conn.fetch(query)
            return list(set(row["label"] for row in rows))

    async def get_vertex(self, collection: str, key: str) -> VertexResult:
        async with self._pool.acquire() as conn:
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")
            query = f"""
            SELECT * FROM cypher('{self.graph_name}', $$
                MATCH (n:{collection} {{_key: '{key}'}}) RETURN n
            $$) as (n agtype)
            """
            row = await conn.fetchrow(query)
            # Parse agtype and convert to VertexResult
            # ... implementation
            pass

    async def traverse(
        self,
        start_vertex: str,
        direction: str = "outbound",
        depth: int = 1,
        edge_collections: list[str] | None = None
    ) -> TraversalResult:
        async with self._pool.acquire() as conn:
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")

            # Build Cypher traversal query
            dir_pattern = "-[*1..{depth}]->" if direction == "outbound" else \
                         "<-[*1..{depth}]-" if direction == "inbound" else \
                         "-[*1..{depth}]-"

            query = f"""
            SELECT * FROM cypher('{self.graph_name}', $$
                MATCH path = (start){dir_pattern.format(depth=depth)}(end)
                WHERE id(start) = {start_vertex}
                RETURN nodes(path) as vertices, relationships(path) as edges
            $$) as (vertices agtype, edges agtype)
            """
            rows = await conn.fetch(query)
            # ... parse and return TraversalResult
            pass

    async def execute_query(self, query: str, bind_vars: dict | None = None) -> list[dict]:
        async with self._pool.acquire() as conn:
            await conn.execute("LOAD 'age'")
            await conn.execute("SET search_path = ag_catalog, '$user', public")
            rows = await conn.fetch(query)
            return [dict(row) for row in rows]

    # ... remaining methods
```

### 3.4 Adapter Factory and Configuration

```python
# backend/gde/adapters/__init__.py
from enum import Enum
from pydantic import BaseModel
from .base import GraphDatabaseAdapter
from .arangodb import ArangoDBAdapter
from .age import AGEAdapter

class DatabaseType(str, Enum):
    ARANGODB = "arangodb"
    AGE = "age"

class DatabaseConfig(BaseModel):
    type: DatabaseType
    name: str  # Display name
    host: str
    port: int
    database: str
    username: str
    password: str
    # AGE-specific
    graph_name: str | None = None

def create_adapter(config: DatabaseConfig) -> GraphDatabaseAdapter:
    """Factory function to create appropriate adapter."""
    match config.type:
        case DatabaseType.ARANGODB:
            return ArangoDBAdapter(
                hosts=f"http://{config.host}:{config.port}",
                database=config.database,
                username=config.username,
                password=config.password
            )
        case DatabaseType.AGE:
            return AGEAdapter(
                host=config.host,
                port=config.port,
                database=config.database,
                user=config.username,
                password=config.password,
                graph_name=config.graph_name or "default_graph"
            )
        case _:
            raise ValueError(f"Unsupported database type: {config.type}")
```

### 3.5 API Updates

```python
# backend/gde/api.py
from fastapi import APIRouter, Depends, HTTPException
from .adapters import DatabaseConfig, create_adapter, GraphDatabaseAdapter

router = APIRouter()

# Store active connections (in production, use proper session management)
_adapters: dict[str, GraphDatabaseAdapter] = {}

async def get_adapter(db_name: str = "default") -> GraphDatabaseAdapter:
    if db_name not in _adapters:
        raise HTTPException(status_code=404, detail=f"Database '{db_name}' not connected")
    return _adapters[db_name]

@router.post("/databases/connect")
async def connect_database(config: DatabaseConfig):
    """Connect to a graph database."""
    adapter = create_adapter(config)
    await adapter.connect()
    _adapters[config.name] = adapter
    return {"status": "connected", "name": config.name}

@router.get("/databases")
async def list_connected_databases():
    """List all connected databases."""
    return list(_adapters.keys())

@router.get("/databases/{db_name}/graphs")
async def list_graphs(adapter: GraphDatabaseAdapter = Depends(get_adapter)):
    """List graphs in the connected database."""
    return await adapter.list_graphs()

@router.get("/databases/{db_name}/graphs/{graph}/vertices/{collection}")
async def get_vertices(
    graph: str,
    collection: str,
    limit: int = 100,
    offset: int = 0,
    adapter: GraphDatabaseAdapter = Depends(get_adapter)
):
    """Fetch vertices from a collection."""
    return await adapter.get_vertices(collection, limit=limit, offset=offset)

@router.post("/databases/{db_name}/query")
async def execute_query(
    query: str,
    bind_vars: dict | None = None,
    adapter: GraphDatabaseAdapter = Depends(get_adapter)
):
    """Execute a native query."""
    return await adapter.execute_query(query, bind_vars)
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
- [ ] Implement GraphDatabaseAdapter base class
- [ ] Implement ArangoDBAdapter
- [ ] Implement AGEAdapter
- [ ] Update API endpoints for multi-database
- [ ] Add database connection management

### Week 9-10: Integration & Testing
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

## Success Criteria

- [ ] All Vuetify components replaced with PrimeVue equivalents
- [ ] Dark/light theme toggle working
- [ ] Single-page layout with resizable panels
- [ ] Both ArangoDB and AGE connections working
- [ ] Query execution for both Cypher and AQL
- [ ] No visual regressions from 1.x
- [ ] All existing features preserved

---

## References

- [PrimeVue 4 Documentation](https://primevue.org/)
- [PrimeVue Theming - Styled Mode](https://primevue.org/theming/styled/)
- [Vue Flow Documentation](https://vueflow.dev/)
- [PrimeFlex CSS Utilities](https://primeflex.org/)
- [Apache AGE Documentation](https://age.apache.org/)
