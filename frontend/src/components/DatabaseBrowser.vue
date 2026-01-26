<template>
  <div class="database-browser">
    <!-- Connection Section -->
    <div class="section">
      <div class="section-header">
        <span class="font-semibold">Connections</span>
        <Button icon="pi pi-plus" text size="small" @click="showNewConnection = true" v-tooltip="'New connection'" />
        <Button icon="pi pi-refresh" text size="small" @click="refreshConnections" :loading="loading" v-tooltip="'Refresh'" />
      </div>

      <div v-if="connections.length === 0 && !loading" class="empty-state">
        <i class="pi pi-database text-4xl mb-3 opacity-40"></i>
        <p class="text-sm opacity-60">No connections</p>
        <Button label="Connect" icon="pi pi-plus" size="small" @click="showNewConnection = true" />
      </div>

      <div v-else class="connection-list">
        <div
          v-for="conn in connections"
          :key="conn.name"
          class="connection-item"
          :class="{ active: activeConnection?.name === conn.name }"
          @click="selectConnection(conn)"
        >
          <i :class="getAdapterIcon(conn.adapter)" class="mr-2"></i>
          <span class="flex-1">{{ conn.name }}</span>
          <i class="pi pi-circle-fill text-xs" :class="conn.healthy ? 'text-green-500' : 'text-red-500'"></i>
          <Button
            icon="pi pi-times"
            text
            size="small"
            severity="secondary"
            class="ml-2 disconnect-btn"
            @click.stop="disconnectConnection(conn.name)"
            v-tooltip="'Disconnect'"
          />
        </div>
      </div>
    </div>

    <!-- Entities Section -->
    <div v-if="activeConnection" class="section mt-4">
      <div class="section-header">
        <span class="font-semibold">Tables</span>
        <Button icon="pi pi-refresh" text size="small" @click="refreshEntities" :loading="loadingEntities" />
      </div>

      <div v-if="entities.length === 0 && !loadingEntities" class="empty-state small">
        <p class="text-sm opacity-60">No tables found</p>
      </div>

      <div v-else class="entity-list">
        <div
          v-for="entity in entities"
          :key="entity"
          class="entity-item"
          :class="{ active: selectedEntity === entity }"
          @click="selectEntity(entity)"
        >
          <i class="pi pi-table mr-2 opacity-60"></i>
          <span>{{ entity }}</span>
        </div>
      </div>
    </div>

    <!-- Entity Structure Section -->
    <div v-if="selectedEntity && entityStructure" class="section mt-4">
      <div class="section-header">
        <span class="font-semibold">{{ selectedEntity }}</span>
        <Button icon="pi pi-table" text size="small" @click="showDataPreview = true" v-tooltip="'View data'" />
      </div>

      <div class="field-list">
        <div v-for="field in entityStructure.fields" :key="field.name" class="field-item">
          <i v-if="isPrimaryKey(field.name)" class="pi pi-key text-yellow-500 mr-2"></i>
          <span class="field-name">{{ field.name }}</span>
          <span class="field-type">{{ field.type }}</span>
        </div>
      </div>
    </div>

    <!-- New Connection Dialog -->
    <Dialog v-model:visible="showNewConnection" header="New Connection" modal :style="{ width: '28rem' }">
      <div class="flex flex-column gap-4">
        <!-- Adapter Selection -->
        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Database Type</label>
          <div class="flex gap-2">
            <div
              v-for="adapter in availableAdapters"
              :key="adapter"
              class="adapter-option flex-1"
              :class="{ selected: newConnection.adapter === adapter }"
              @click="selectAdapter(adapter)"
            >
              <i :class="getAdapterIcon(adapter)" class="text-xl"></i>
              <span class="text-xs mt-1">{{ getAdapterLabel(adapter) }}</span>
            </div>
          </div>
        </div>

        <!-- Connection Name -->
        <div class="flex flex-column gap-2">
          <label for="conn-name" class="font-semibold text-sm">Connection Name</label>
          <InputText id="conn-name" v-model="newConnection.name" placeholder="my-database" class="w-full" />
        </div>

        <!-- Dynamic Fields -->
        <template v-if="currentAdapterConfig">
          <div v-for="field in currentAdapterConfig.fields" :key="field.key" class="flex flex-column gap-2">
            <label :for="'field-' + field.key" class="font-semibold text-sm">{{ field.label }}</label>
            <InputText
              v-if="field.type === 'text'"
              :id="'field-' + field.key"
              v-model="newConnection.config[field.key]"
              :placeholder="String(field.default || '')"
              class="w-full"
            />
            <InputNumber
              v-else-if="field.type === 'number'"
              :id="'field-' + field.key"
              v-model="newConnection.config[field.key]"
              :placeholder="String(field.default || '')"
              class="w-full"
              :useGrouping="false"
            />
            <Password
              v-else-if="field.type === 'password'"
              :id="'field-' + field.key"
              v-model="newConnection.config[field.key]"
              :feedback="false"
              toggleMask
              class="w-full"
            />
          </div>
        </template>

        <!-- Error -->
        <div v-if="connectionError" class="p-3 border-round bg-red-50 text-red-500 text-sm">
          <i class="pi pi-exclamation-triangle mr-2"></i>{{ connectionError }}
        </div>
      </div>

      <template #footer>
        <Button label="Cancel" text @click="showNewConnection = false" />
        <Button label="Connect" icon="pi pi-link" @click="createConnection" :loading="connecting" />
      </template>
    </Dialog>

    <!-- Data Preview Dialog -->
    <Dialog v-model:visible="showDataPreview" :header="selectedEntity || 'Data'" modal :style="{ width: '50rem', maxWidth: '90vw' }">
      <DataTable :value="previewData" :loading="loadingPreview" scrollable scrollHeight="400px" size="small" stripedRows>
        <Column v-for="col in previewColumns" :key="col" :field="col" :header="col" style="min-width: 120px" />
      </DataTable>
      <template #footer>
        <div class="flex justify-content-between align-items-center w-full">
          <span class="text-sm opacity-60">{{ previewData.length }} of {{ previewTotalCount ?? '?' }} records</span>
          <Button label="Close" @click="showDataPreview = false" />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { adapterApi, ADAPTER_CONFIGS, type ConnectionInfo, type EntityStructure } from '../services/adapters'

// State
const loading = ref(false)
const loadingEntities = ref(false)
const loadingPreview = ref(false)
const connecting = ref(false)
const connectionError = ref('')

const connections = ref<ConnectionInfo[]>([])
const availableAdapters = ref<string[]>([])
const activeConnection = ref<ConnectionInfo | null>(null)
const entities = ref<string[]>([])
const selectedEntity = ref<string | null>(null)
const entityStructure = ref<EntityStructure | null>(null)

const showNewConnection = ref(false)
const showDataPreview = ref(false)

const newConnection = ref({
  name: '',
  adapter: 'postgresql',
  config: {} as Record<string, unknown>
})

const previewData = ref<Record<string, unknown>[]>([])
const previewColumns = ref<string[]>([])
const previewTotalCount = ref<number | null>(null)

// Computed
const currentAdapterConfig = computed(() => ADAPTER_CONFIGS[newConnection.value.adapter])

// Methods
function getAdapterIcon(adapter: string): string {
  return ADAPTER_CONFIGS[adapter]?.icon || 'pi pi-database'
}

function getAdapterLabel(adapter: string): string {
  return ADAPTER_CONFIGS[adapter]?.label || adapter
}

function isPrimaryKey(fieldName: string): boolean {
  if (!entityStructure.value?.primary_key) return false
  const pk = entityStructure.value.primary_key
  return Array.isArray(pk) ? pk.includes(fieldName) : pk === fieldName
}

function selectAdapter(adapter: string) {
  newConnection.value.adapter = adapter
  const config: Record<string, unknown> = {}
  const adapterConfig = ADAPTER_CONFIGS[adapter]
  if (adapterConfig) {
    for (const field of adapterConfig.fields) {
      if (field.default !== undefined) config[field.key] = field.default
    }
  }
  newConnection.value.config = config
}

async function refreshConnections() {
  loading.value = true
  try {
    connections.value = await adapterApi.listConnections()
    if (activeConnection.value) {
      const updated = connections.value.find(c => c.name === activeConnection.value?.name)
      if (updated) activeConnection.value = updated
      else {
        activeConnection.value = null
        entities.value = []
        selectedEntity.value = null
      }
    }
  } catch (error) {
    console.error('Failed to refresh connections:', error)
  } finally {
    loading.value = false
  }
}

async function refreshEntities() {
  if (!activeConnection.value) return
  loadingEntities.value = true
  try {
    entities.value = await adapterApi.listEntities(activeConnection.value.name)
  } catch (error) {
    console.error('Failed to refresh entities:', error)
  } finally {
    loadingEntities.value = false
  }
}

async function createConnection() {
  connectionError.value = ''
  connecting.value = true

  const config: Record<string, unknown> = {}
  for (const [key, value] of Object.entries(newConnection.value.config)) {
    if (value !== '' && value !== null && value !== undefined) config[key] = value
  }

  try {
    await adapterApi.createConnection({
      name: newConnection.value.name,
      adapter: newConnection.value.adapter,
      config
    })
    showNewConnection.value = false
    await refreshConnections()
    const newConn = connections.value.find(c => c.name === newConnection.value.name)
    if (newConn) selectConnection(newConn)
    newConnection.value = { name: '', adapter: 'postgresql', config: {} }
    selectAdapter('postgresql')
  } catch (error: unknown) {
    const axiosError = error as { response?: { data?: { detail?: string } } }
    connectionError.value = axiosError.response?.data?.detail || 'Connection failed'
  } finally {
    connecting.value = false
  }
}

async function disconnectConnection(name: string) {
  try {
    await adapterApi.closeConnection(name)
    await refreshConnections()
    if (activeConnection.value?.name === name) {
      activeConnection.value = null
      entities.value = []
      selectedEntity.value = null
      entityStructure.value = null
    }
  } catch (error) {
    console.error('Failed to disconnect:', error)
  }
}

function selectConnection(conn: ConnectionInfo) {
  activeConnection.value = conn
  selectedEntity.value = null
  entityStructure.value = null
  refreshEntities()
}

async function selectEntity(entity: string) {
  selectedEntity.value = entity
  if (!activeConnection.value) return
  try {
    entityStructure.value = await adapterApi.getEntityStructure(activeConnection.value.name, entity)
  } catch (error) {
    console.error('Failed to get entity structure:', error)
  }
}

async function loadDataPreview() {
  if (!activeConnection.value || !selectedEntity.value) return
  loadingPreview.value = true
  try {
    const data = await adapterApi.getEntityData(activeConnection.value.name, selectedEntity.value, 50, 0)
    previewData.value = data.records
    previewTotalCount.value = data.total_count
    previewColumns.value = data.records.length > 0
      ? Object.keys(data.records[0])
      : entityStructure.value?.fields.map(f => f.name) || []
  } catch (error) {
    console.error('Failed to load data preview:', error)
  } finally {
    loadingPreview.value = false
  }
}

watch(showDataPreview, (visible) => { if (visible) loadDataPreview() })

onMounted(async () => {
  try {
    availableAdapters.value = await adapterApi.listAdapters()
    await refreshConnections()
    selectAdapter('postgresql')
  } catch (error) {
    console.error('Failed to initialize:', error)
  }
})
</script>

<style scoped>
.database-browser {
  height: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.section-header span:first-child {
  flex: 1;
}

.empty-state {
  text-align: center;
  padding: 2rem 1rem;
}

.empty-state.small {
  padding: 1rem;
}

.connection-list, .entity-list {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.connection-item, .entity-item {
  display: flex;
  align-items: center;
  padding: 0.5rem 0.75rem;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.connection-item:hover, .entity-item:hover {
  background: var(--p-highlight-background);
}

.connection-item.active, .entity-item.active {
  background: var(--p-primary-color);
  color: var(--p-primary-color-contrast);
}

.connection-item .disconnect-btn {
  opacity: 0;
  transition: opacity 0.15s;
}

.connection-item:hover .disconnect-btn {
  opacity: 1;
}

.field-list {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.field-item {
  display: flex;
  align-items: center;
  padding: 0.375rem 0.5rem;
  background: var(--p-highlight-background);
  border-radius: 4px;
  font-size: 0.875rem;
}

.field-name {
  flex: 1;
  font-weight: 500;
}

.field-type {
  font-size: 0.75rem;
  opacity: 0.6;
}

.adapter-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.75rem;
  border: 2px solid var(--p-content-border-color);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s;
}

.adapter-option:hover {
  border-color: var(--p-primary-color);
}

.adapter-option.selected {
  border-color: var(--p-primary-color);
  background: var(--p-highlight-background);
}

:deep(.p-password) {
  width: 100%;
}

:deep(.p-password-input) {
  width: 100%;
}

/* Dark mode overrides */
:root.gde-dark .database-browser {
  background: #1f1f1f;
}

:root.gde-dark .connection-item:hover,
:root.gde-dark .entity-item:hover {
  background: #2a2a2a;
}

:root.gde-dark .field-item {
  background: #2a2a2a;
}

:root.gde-dark .adapter-option {
  border-color: #383838;
}

:root.gde-dark .adapter-option.selected {
  background: rgba(16, 185, 129, 0.1);
}
</style>
