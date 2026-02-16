<template>
  <Dialog
    :visible="visible"
    @update:visible="$emit('update:visible', $event)"
    header="Query"
    modal
    :dismissableMask="true"
    :style="{ width: '80vw', maxWidth: '95vw' }"
  >
    <!-- Toolbar row -->
    <div class="query-toolbar">
      <Select
        v-model="selectedConnection"
        :options="connections"
        optionLabel="name"
        optionValue="name"
        placeholder="Select connection..."
        size="small"
        class="w-12rem"
      />
      <Button
        icon="pi pi-play"
        label="Run"
        size="small"
        severity="primary"
        :loading="loading"
        :disabled="!selectedConnection || !queryText.trim()"
        @click="runQuery"
      />
      <span v-if="resultInfo" class="text-sm opacity-70 ml-2">{{ resultInfo }}</span>
      <span v-if="error" class="text-sm text-red-500 ml-2">{{ error }}</span>
    </div>

    <!-- Editor -->
    <div class="query-editor">
      <Codemirror
        v-model="queryText"
        :extensions="editorExtensions"
        :style="{ height: '100%', fontSize: '13px' }"
        @keydown="onEditorKeydown"
      />
    </div>

    <!-- Results -->
    <div v-if="results.length > 0" class="query-results">
      <DataTable
        :value="results"
        scrollable
        scrollHeight="flex"
        size="small"
        stripedRows
        :rowHover="true"
        class="query-results-table"
      >
        <!-- Row action column -->
        <Column header="" style="width: 3rem" frozen alignFrozen="left">
          <template #body="{ data: record }">
            <Button
              :icon="hasGraphObjects(record) ? 'pi pi-share-alt' : 'pi pi-plus-circle'"
              text
              size="small"
              severity="success"
              v-tooltip.right="hasGraphObjects(record) ? 'Add pattern to canvas' : 'Add to canvas'"
              @click="onRowAdd(record)"
            />
          </template>
        </Column>

        <!-- Data columns -->
        <Column
          v-for="col in resultColumns"
          :key="col"
          :field="col"
          :header="col"
          style="min-width: 100px"
        >
          <template #body="{ data }">
            <div class="cell-with-action">
              <span class="cell-value">{{ formatCellValue(data[col]) }}</span>
              <Button
                v-if="isGraphVertex(data[col])"
                icon="pi pi-plus-circle"
                text
                size="small"
                severity="success"
                class="cell-add-btn"
                v-tooltip.top="'Add vertex to canvas'"
                @click="addVertexToCanvas(data[col] as Record<string, unknown>)"
              />
            </div>
          </template>
        </Column>
      </DataTable>
    </div>
  </Dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Codemirror } from 'vue-codemirror'
import { sql } from '@codemirror/lang-sql'
import { json } from '@codemirror/lang-json'
import { oneDark } from '@codemirror/theme-one-dark'
import { adapterApi, type ConnectionInfo } from '../services/adapters'

const props = defineProps<{
  visible: boolean
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  'add-to-canvas': [payload: {
    record: Record<string, unknown>
    connection: string
    table: string
    primaryKey: string | null
    primaryKeyValue: string | null
  }]
  'add-graph-pattern': [payload: {
    connection: string
    vertices: Array<{
      record: Record<string, unknown>
      table: string
      primaryKey: string
      primaryKeyValue: string
    }>
    edges: Array<{
      record: Record<string, unknown>
      label: string
      sourceId: string
      targetId: string
    }>
  }]
}>()

// State
const selectedConnection = ref<string>('')
const queryText = ref('')
const results = ref<Record<string, unknown>[]>([])
const error = ref('')
const loading = ref(false)
const connections = ref<ConnectionInfo[]>([])

// Derived
const resultColumns = computed(() => {
  if (results.value.length === 0) return []
  return Object.keys(results.value[0])
})

const resultInfo = computed(() => {
  if (loading.value) return 'Executing...'
  if (results.value.length > 0) return `${results.value.length} rows`
  return ''
})

// Determine language mode based on connection adapter type
const connectionType = computed(() => {
  const conn = connections.value.find(c => c.name === selectedConnection.value)
  return conn?.adapter || ''
})

const editorExtensions = computed(() => {
  const exts: any[] = []

  // Choose language mode based on adapter type
  const adapter = connectionType.value
  if (adapter === 'arangodb') {
    // AQL has no CodeMirror 6 mode; use JSON as approximate
    exts.push(json())
  } else {
    // SQL mode for postgresql, sqlite, age (Cypher is SQL-ish in AGE)
    exts.push(sql())
  }

  // Dark theme detection
  if (document.documentElement.classList.contains('gde-dark')) {
    exts.push(oneDark)
  }

  return exts
})

// Load connections when dialog opens
watch(() => props.visible, (val) => {
  if (val) loadConnections()
})

// --- Graph object detection ---

/** Vertex: object with _id, no edge endpoint fields */
function isGraphVertex(val: unknown): val is Record<string, unknown> {
  if (!val || typeof val !== 'object' || Array.isArray(val)) return false
  const obj = val as Record<string, unknown>
  return '_id' in obj && !('_start_id' in obj) && !('_end_id' in obj) && !('_from' in obj) && !('_to' in obj)
}

/** Edge: object with AGE (_start_id/_end_id) or ArangoDB (_from/_to) endpoints */
function isGraphEdge(val: unknown): val is Record<string, unknown> {
  if (!val || typeof val !== 'object' || Array.isArray(val)) return false
  const obj = val as Record<string, unknown>
  return ('_start_id' in obj && '_end_id' in obj) || ('_from' in obj && '_to' in obj)
}

/** Row contains at least one graph vertex or edge */
function hasGraphObjects(record: Record<string, unknown>): boolean {
  return Object.values(record).some(v => isGraphVertex(v) || isGraphEdge(v))
}

// --- Methods ---

async function loadConnections() {
  try {
    connections.value = await adapterApi.listConnections()
    if (!selectedConnection.value && connections.value.length > 0) {
      selectedConnection.value = connections.value[0].name
    }
  } catch {
    connections.value = []
  }
}

async function runQuery() {
  if (!selectedConnection.value || !queryText.value.trim()) return

  loading.value = true
  error.value = ''
  results.value = []

  try {
    const data = await adapterApi.executeQuery(selectedConnection.value, queryText.value)
    results.value = data
  } catch (err: any) {
    const detail = err?.response?.data?.detail || err?.message || 'Query failed'
    error.value = String(detail)
  } finally {
    loading.value = false
  }
}

function onEditorKeydown(event: KeyboardEvent) {
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
    event.preventDefault()
    runQuery()
  }
}

function formatCellValue(value: unknown): string {
  if (value === null || value === undefined) return ''
  if (typeof value !== 'object') return String(value)

  const obj = value as Record<string, unknown>

  if (isGraphVertex(obj)) {
    const label = obj._label || ''
    const name = obj.name || obj.title || obj._key || obj._id || ''
    return label ? `${label}: ${name}` : String(name)
  }

  if (isGraphEdge(obj)) {
    const label = obj._label || 'edge'
    const props = Object.entries(obj)
      .filter(([k]) => !k.startsWith('_'))
      .map(([k, v]) => `${k}: ${v}`)
      .join(', ')
    return props ? `${label} {${props}}` : String(label)
  }

  return JSON.stringify(value)
}

/** Row-level add: decompose graph rows into pattern, or add flat row as single node */
function onRowAdd(record: Record<string, unknown>) {
  if (!selectedConnection.value) return

  if (hasGraphObjects(record)) {
    // Extract vertices and edges from the row
    const vertices: Array<{
      record: Record<string, unknown>
      table: string
      primaryKey: string
      primaryKeyValue: string
    }> = []
    const edges: Array<{
      record: Record<string, unknown>
      label: string
      sourceId: string
      targetId: string
    }> = []

    const seenVertexIds = new Set<string>()

    for (const val of Object.values(record)) {
      if (isGraphVertex(val)) {
        const v = val as Record<string, unknown>
        const pk = String(v._id ?? v._key ?? '')
        if (seenVertexIds.has(pk)) continue
        seenVertexIds.add(pk)
        vertices.push({
          record: v,
          table: String(v._label || 'query'),
          primaryKey: '_id' in v ? '_id' : '_key',
          primaryKeyValue: pk,
        })
      } else if (isGraphEdge(val)) {
        const e = val as Record<string, unknown>
        const sourceId = String(e._start_id ?? e._from ?? '')
        const targetId = String(e._end_id ?? e._to ?? '')
        const label = String(e._label || '')
        // Strip internal fields from edge data
        const data: Record<string, unknown> = {}
        for (const [k, v] of Object.entries(e)) {
          if (!k.startsWith('_')) data[k] = v
        }
        edges.push({ record: data, label, sourceId, targetId })
      }
    }

    emit('add-graph-pattern', {
      connection: selectedConnection.value,
      vertices,
      edges,
    })
  } else {
    // Flat row: add as single node (existing behavior)
    addFlatRecordToCanvas(record)
  }
}

/** Add a single vertex cell to canvas */
function addVertexToCanvas(vertex: Record<string, unknown>) {
  if (!selectedConnection.value) return

  emit('add-to-canvas', {
    record: vertex,
    connection: selectedConnection.value,
    table: String(vertex._label || 'query'),
    primaryKey: '_id' in vertex ? '_id' : '_key' in vertex ? '_key' : null,
    primaryKeyValue: vertex._id != null ? String(vertex._id) : vertex._key != null ? String(vertex._key) : null,
  })
}

/** Add a flat (non-graph) row as a single node */
function addFlatRecordToCanvas(record: Record<string, unknown>) {
  if (!selectedConnection.value) return

  const table = (record._label as string) || 'query'

  let primaryKey: string | null = null
  let primaryKeyValue: string | null = null
  for (const key of ['_id', '_key', 'id', 'ID']) {
    if (record[key] != null) {
      primaryKey = key
      primaryKeyValue = String(record[key])
      break
    }
  }
  if (!primaryKey) {
    const firstKey = Object.keys(record)[0]
    if (firstKey) {
      primaryKey = firstKey
      primaryKeyValue = String(record[firstKey])
    }
  }

  emit('add-to-canvas', {
    record,
    connection: selectedConnection.value,
    table,
    primaryKey,
    primaryKeyValue,
  })
}
</script>

<style scoped>
.query-toolbar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.query-editor {
  height: 120px;
  border: 1px solid var(--p-content-border-color);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 0.5rem;
}

.query-editor :deep(.cm-editor) {
  height: 100%;
}

.query-editor :deep(.cm-scroller) {
  overflow: auto;
}

.query-results {
  height: 40vh;
  display: flex;
  flex-direction: column;
}

.query-results-table {
  height: 100%;
}

.query-results-table :deep(.p-datatable-header-cell) {
  padding: 0.4rem 0.6rem;
  font-size: 0.8rem;
}

.query-results-table :deep(.p-datatable-body-cell) {
  padding: 0.3rem 0.6rem;
  font-size: 0.8rem;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cell-with-action {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.cell-value {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cell-add-btn {
  flex-shrink: 0;
  opacity: 0.4;
  transition: opacity 0.15s;
}

.cell-add-btn:hover {
  opacity: 1;
}
</style>
