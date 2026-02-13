<template>
  <div class="detail-panel">
    <!-- Empty state -->
    <div v-if="!selectedNode && !selectedEdge" class="empty-state">
      <i class="pi pi-info-circle text-4xl mb-3 opacity-40"></i>
      <p class="opacity-60">Click a node or edge to see details</p>
    </div>

    <!-- Node details -->
    <div v-else-if="selectedNode" class="node-details">
      <!-- Type header -->
      <div class="detail-header">
        <div class="type-badge" :style="{ background: selectedNode.data?.color || '#6366f1' }">
          <LucideIcon :name="nodeTypeDef?.icon || 'circle'" :size="16" color="white" />
        </div>
        <div class="header-info">
          <div class="type-name">{{ nodeTypeDef?.name || selectedNode.type || 'Node' }}</div>
          <div class="item-id opacity-60 text-sm">{{ selectedNode.id }}</div>
        </div>
        <Button
          v-if="selectedNode.data?.source"
          icon="pi pi-expand"
          size="small"
          severity="info"
          text
          v-tooltip.bottom="'Expand linked records'"
          @click="$emit('expand-links')"
        />
        <Button
          icon="pi pi-pencil"
          size="small"
          severity="secondary"
          text
          v-tooltip.bottom="'Edit'"
          @click="$emit('edit')"
        />
      </div>

      <!-- Source indicator -->
      <div v-if="selectedNode.data?.source" class="source-indicator">
        <i class="pi pi-database mr-2"></i>
        <span class="source-text">
          {{ selectedNode.data.source.connection }} / {{ selectedNode.data.source.table }}
          <span class="opacity-60"> #{{ selectedNode.data.source.key }}</span>
        </span>
      </div>

      <!-- Data fields -->
      <DataTable :value="nodeFields" size="small" class="detail-table" stripedRows>
        <Column field="field" header="Field" style="width: 40%">
          <template #body="{ data }">
            <span class="field-name" :class="{ 'font-semibold': data.isSchema }">{{ data.field }}</span>
          </template>
        </Column>
        <Column field="value" header="Value">
          <template #body="{ data }">
            <span class="field-value" :title="data.value">{{ data.value }}</span>
          </template>
        </Column>
      </DataTable>
    </div>

    <!-- Edge details -->
    <div v-else-if="selectedEdge" class="edge-details">
      <!-- Type header -->
      <div class="detail-header">
        <div class="type-badge" :style="{ background: edgeTypeDef?.color || '#94a3b8' }">
          <i class="pi pi-arrow-right"></i>
        </div>
        <div class="header-info">
          <div class="type-name">{{ edgeTypeDef?.name || 'Edge' }}</div>
          <div class="item-id opacity-60 text-sm">{{ selectedEdge.id }}</div>
        </div>
        <Button
          icon="pi pi-pencil"
          size="small"
          severity="secondary"
          text
          v-tooltip.bottom="'Edit'"
          @click="$emit('edit')"
        />
      </div>

      <!-- Source / Target -->
      <div class="edge-endpoints">
        <div class="endpoint">
          <span class="endpoint-label opacity-60">Source</span>
          <span class="endpoint-value">{{ sourceLabel }}</span>
        </div>
        <i class="pi pi-arrow-right opacity-40"></i>
        <div class="endpoint">
          <span class="endpoint-label opacity-60">Target</span>
          <span class="endpoint-value">{{ targetLabel }}</span>
        </div>
      </div>

      <!-- Edge data fields -->
      <DataTable v-if="edgeFields.length > 0" :value="edgeFields" size="small" class="detail-table" stripedRows>
        <Column field="field" header="Field" style="width: 40%" />
        <Column field="value" header="Value">
          <template #body="{ data }">
            <span class="field-value" :title="data.value">{{ data.value }}</span>
          </template>
        </Column>
      </DataTable>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { NodeTypeDefinition, EdgeTypeDefinition } from '../services/fileService'
import LucideIcon from './LucideIcon.vue'

// Visual-only fields injected by loadNodesFromStore() -- not user data
const VISUAL_FIELDS = new Set(['label', 'color', 'icon', 'node_type', 'displayType', 'displayValue', 'gdeNode', 'source', '_hiddenNeighborCount'])

interface Props {
  selectedNode: any | null
  selectedEdge: any | null
  nodeTypeDef: NodeTypeDefinition | null
  edgeTypeDef: EdgeTypeDefinition | null
  nodes: any[]
}

const props = defineProps<Props>()
defineEmits(['edit', 'expand-links'])

function formatValue(val: unknown): string {
  if (val === null || val === undefined) return ''
  if (typeof val === 'object') return JSON.stringify(val)
  return String(val)
}

/**
 * Build ordered field rows for a node.
 * Schema fields come first (in definition order), then any extra data keys.
 */
const nodeFields = computed(() => {
  if (!props.selectedNode?.data) return []

  const data = props.selectedNode.data
  const rows: { field: string; value: string; isSchema: boolean }[] = []
  const seen = new Set<string>()

  // Schema-defined fields first
  if (props.nodeTypeDef?.fields) {
    for (const f of props.nodeTypeDef.fields) {
      seen.add(f.name)
      if (VISUAL_FIELDS.has(f.name)) continue
      rows.push({ field: f.name, value: formatValue(data[f.name]), isSchema: true })
    }
  }

  // Extra data keys not in schema and not visual-only
  for (const key of Object.keys(data)) {
    if (seen.has(key) || VISUAL_FIELDS.has(key)) continue
    rows.push({ field: key, value: formatValue(data[key]), isSchema: false })
  }

  return rows
})

const edgeFields = computed(() => {
  if (!props.selectedEdge?.data) return []

  const data = props.selectedEdge.data
  return Object.entries(data)
    .filter(([key]) => !VISUAL_FIELDS.has(key))
    .map(([key, val]) => ({ field: key, value: formatValue(val) }))
})

function getNodeLabel(nodeId: string): string {
  const node = props.nodes.find(n => n.id === nodeId)
  return node?.data?.label || node?.id || nodeId
}

const sourceLabel = computed(() =>
  props.selectedEdge ? getNodeLabel(props.selectedEdge.source) : ''
)

const targetLabel = computed(() =>
  props.selectedEdge ? getNodeLabel(props.selectedEdge.target) : ''
)
</script>

<style scoped>
.detail-panel {
  height: 100%;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3rem 1rem;
  text-align: center;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--p-content-border-color);
}

.type-badge {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 16px;
  flex-shrink: 0;
}

.header-info {
  flex: 1;
  min-width: 0;
}

.type-name {
  font-weight: 600;
  font-size: 1rem;
}

.item-id {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.edge-endpoints {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  margin-bottom: 1rem;
  background: var(--p-content-hover-background);
  border-radius: 8px;
}

.endpoint {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  flex: 1;
  min-width: 0;
}

.endpoint-label {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.endpoint-value {
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.detail-table :deep(.p-datatable-thead > tr > th) {
  padding: 0.5rem 0.75rem;
  font-size: 0.8rem;
}

.detail-table :deep(.p-datatable-tbody > tr > td) {
  padding: 0.4rem 0.75rem;
  font-size: 0.85rem;
}

.field-name {
  color: var(--p-text-color);
}

.field-value {
  word-break: break-word;
  max-width: 200px;
  display: inline-block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-indicator {
  display: flex;
  align-items: center;
  padding: 0.5rem 0.75rem;
  margin-bottom: 1rem;
  border-left: 3px solid var(--p-primary-color);
  background: var(--p-highlight-background);
  border-radius: 0 6px 6px 0;
  font-size: 0.85rem;
}

.source-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
