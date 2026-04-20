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
            icon="pi pi-search"
            text
            size="small"
            severity="secondary"
            class="ml-1 browse-btn"
            @click.stop="openExplorer(conn)"
            v-tooltip="'Browse'"
          />
          <Button
            icon="pi pi-times"
            text
            size="small"
            severity="secondary"
            class="ml-1 disconnect-btn"
            @click.stop="disconnectConnection(conn.name)"
            v-tooltip="'Disconnect'"
          />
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
            <div v-else-if="field.type === 'file'" class="file-upload-field">
              <div v-if="!uploadedFileName" class="file-drop-zone" @click="triggerFileInput(field.key)" @dragover.prevent @drop.prevent="onFileDrop($event, field.key)">
                <i class="pi pi-upload text-2xl mb-2 opacity-40"></i>
                <span class="text-sm opacity-60">Click to browse or drag & drop</span>
                <span class="text-xs opacity-40 mt-1">.db, .sqlite, .sqlite3</span>
              </div>
              <div v-else class="file-selected">
                <i class="pi pi-file text-lg mr-2"></i>
                <div class="flex-1">
                  <div class="font-semibold text-sm">{{ uploadedFileName }}</div>
                  <div class="text-xs opacity-60">{{ uploadedFileSize }}</div>
                </div>
                <Button icon="pi pi-times" text size="small" severity="secondary" @click="clearUploadedFile(field.key)" v-tooltip="'Remove'" />
              </div>
              <div v-if="uploading" class="flex align-items-center gap-2 mt-2">
                <i class="pi pi-spin pi-spinner"></i>
                <span class="text-sm opacity-60">Uploading...</span>
              </div>
            </div>
            <div v-else-if="field.type === 'json-file'" class="file-upload-field">
              <div v-if="!schemaFiles[field.key]" class="file-drop-zone compact" @click="triggerJsonFileInput(field.key)" @dragover.prevent @drop.prevent="onJsonFileDrop($event, field.key)">
                <i class="pi pi-code text-xl mb-2 opacity-40"></i>
                <span class="text-sm opacity-60">Click to load schema file or drag & drop</span>
                <span class="text-xs opacity-40 mt-1">.json</span>
              </div>
              <div v-else class="file-selected">
                <i class="pi pi-check-circle text-lg mr-2 text-green-500"></i>
                <div class="flex-1">
                  <div class="font-semibold text-sm">{{ schemaFiles[field.key].name }}</div>
                  <div class="text-xs opacity-60">
                    graph: {{ schemaFiles[field.key].graphName }}
                    · {{ schemaFiles[field.key].vertexCount }} vertices
                    · {{ schemaFiles[field.key].edgeCount }} edges
                  </div>
                </div>
                <Button icon="pi pi-times" text size="small" severity="secondary" @click="clearJsonFile(field.key)" v-tooltip="'Remove'" />
              </div>
              <div v-if="field.help" class="text-xs opacity-60 mt-1">{{ field.help }}</div>
              <div v-if="schemaErrors[field.key]" class="text-xs text-red-500 mt-1">
                <i class="pi pi-exclamation-triangle mr-1"></i>{{ schemaErrors[field.key] }}
              </div>
            </div>
          </div>
        </template>

        <!-- Hidden file input (outside v-for to avoid array ref) -->
        <input ref="fileInputRef" type="file" accept=".db,.sqlite,.sqlite3" class="hidden-file-input" @change="onFileInputChange" />
        <input ref="jsonFileInputRef" type="file" accept=".json,application/json" class="hidden-file-input" @change="onJsonFileInputChange" />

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

    <!-- Database Explorer Modal -->
    <Dialog
      v-model:visible="showExplorer"
      :header="activeConnection?.name || 'Database Explorer'"
      modal
      maximizable
      :style="{ width: '80vw', maxWidth: '95vw' }"
    >
      <div class="explorer-content">
        <!-- Left sidebar: table list -->
        <div class="explorer-sidebar">
          <div class="p-2">
            <IconField>
              <InputIcon class="pi pi-search" />
              <InputText v-model="entityFilter" placeholder="Filter tables..." class="w-full" size="small" />
            </IconField>
          </div>
          <div class="explorer-table-list">
            <div v-if="loadingEntities" class="text-center p-3">
              <i class="pi pi-spin pi-spinner"></i>
            </div>
            <div v-else-if="filteredEntities.length === 0" class="text-center p-3 text-sm opacity-60">
              No tables found
            </div>
            <template v-else>
              <div
                v-for="entity in filteredEntities"
                :key="entity"
                class="entity-item"
                :class="{ active: selectedEntity === entity }"
                @click="selectEntity(entity)"
              >
                <i class="pi pi-table mr-2 opacity-60"></i>
                <span>{{ entity }}</span>
              </div>
            </template>
          </div>
        </div>

        <!-- Right main area -->
        <div class="explorer-main">
          <template v-if="selectedEntity">
            <!-- Header -->
            <div class="explorer-header">
              <span class="font-semibold text-lg">{{ selectedEntity }}</span>
              <span v-if="previewTotalCount != null" class="text-sm opacity-60">
                {{ previewData.length }} of {{ previewTotalCount }} records
              </span>
            </div>

            <!-- Collapsible structure panel -->
            <Panel
              v-if="entityStructure"
              header="Structure"
              toggleable
              :collapsed="structureCollapsed"
              @update:collapsed="structureCollapsed = $event"
              class="mb-3"
            >
              <div class="field-list">
                <div v-for="field in entityStructure.fields" :key="field.name" class="field-item">
                  <i v-if="isPrimaryKey(field.name)" class="pi pi-key text-yellow-500 mr-2"></i>
                  <span class="field-name">{{ field.name }}</span>
                  <span class="field-type">{{ field.type }}</span>
                </div>
              </div>
            </Panel>

            <!-- Data table -->
            <DataTable
              :value="previewData"
              :loading="loadingPreview"
              scrollable
              scrollHeight="flex"
              size="small"
              stripedRows
              class="explorer-datatable"
            >
              <Column v-for="col in previewColumns" :key="col" :field="col" :header="col" style="min-width: 120px" />
              <Column header="" style="width: 3rem" frozen alignFrozen="right">
                <template #body="{ data: record }">
                  <Button
                    icon="pi pi-plus-circle"
                    text
                    size="small"
                    severity="success"
                    v-tooltip.left="'Add to canvas'"
                    @click="addRecordToCanvas(record)"
                  />
                </template>
              </Column>
            </DataTable>
          </template>

          <div v-else class="empty-state" style="margin: auto;">
            <i class="pi pi-table text-4xl mb-3 opacity-40"></i>
            <p class="text-sm opacity-60">Select a table to browse</p>
          </div>
        </div>
      </div>
    </Dialog>

    <!-- Disconnect Confirm Dialog (for file-based adapters) -->
    <Dialog v-model:visible="showDisconnectConfirm" header="Disconnect" modal :style="{ width: '24rem' }">
      <div class="flex align-items-start gap-3">
        <i class="pi pi-exclamation-triangle text-2xl text-yellow-500 mt-1"></i>
        <div>
          <p class="mb-3">Disconnect from <strong>{{ disconnectTargetName }}</strong>?</p>
          <div class="flex align-items-center gap-2">
            <Checkbox v-model="deleteFileOnDisconnect" :binary="true" inputId="delete-file" />
            <label for="delete-file" class="text-sm">Also delete the uploaded database file from the server</label>
          </div>
        </div>
      </div>
      <template #footer>
        <Button label="Cancel" text @click="showDisconnectConfirm = false" />
        <Button label="Disconnect" severity="danger" icon="pi pi-times" @click="confirmDisconnect" />
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { adapterApi, ADAPTER_CONFIGS, type ConnectionInfo, type EntityStructure } from '../services/adapters'

const emit = defineEmits<{
  'add-to-canvas': [payload: {
    record: Record<string, unknown>
    connection: string
    table: string
    primaryKey: string | null
    primaryKeyValue: string | null
  }]
}>()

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
const showExplorer = ref(false)
const showDisconnectConfirm = ref(false)

// Explorer state
const entityFilter = ref('')
const structureCollapsed = ref(true)

// File upload state
const uploading = ref(false)
const uploadedFileName = ref('')
const uploadedFileSize = ref('')
const fileInputRef = ref<HTMLInputElement | null>(null)
const pendingFileFieldKey = ref('')

// JSON schema file state (per field key, since a config may have multiple)
interface SchemaFileInfo {
  name: string
  graphName: string
  vertexCount: number
  edgeCount: number
}
const schemaFiles = ref<Record<string, SchemaFileInfo>>({})
const schemaErrors = ref<Record<string, string>>({})
const jsonFileInputRef = ref<HTMLInputElement | null>(null)
const pendingJsonFieldKey = ref('')

// Disconnect confirm state
const disconnectTargetName = ref('')
const deleteFileOnDisconnect = ref(false)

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

const filteredEntities = computed(() => {
  const filter = entityFilter.value.toLowerCase().trim()
  if (!filter) return entities.value
  return entities.value.filter(e => e.toLowerCase().includes(filter))
})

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
  // Reset file upload state when switching adapters
  uploadedFileName.value = ''
  uploadedFileSize.value = ''
  schemaFiles.value = {}
  schemaErrors.value = {}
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

function disconnectConnection(name: string) {
  const conn = connections.value.find(c => c.name === name)
  // For file-based adapters (sqlite), show confirm dialog with delete option
  if (conn && conn.adapter === 'sqlite') {
    disconnectTargetName.value = name
    deleteFileOnDisconnect.value = false
    showDisconnectConfirm.value = true
    return
  }
  // For other adapters, disconnect directly
  doDisconnect(name, false)
}

async function confirmDisconnect() {
  showDisconnectConfirm.value = false
  await doDisconnect(disconnectTargetName.value, deleteFileOnDisconnect.value)
}

async function doDisconnect(name: string, deleteFile: boolean) {
  try {
    await adapterApi.closeConnection(name, deleteFile)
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

async function openExplorer(conn: ConnectionInfo) {
  activeConnection.value = conn
  selectedEntity.value = null
  entityStructure.value = null
  entityFilter.value = ''
  structureCollapsed.value = true
  previewData.value = []
  previewColumns.value = []
  previewTotalCount.value = null
  showExplorer.value = true

  loadingEntities.value = true
  try {
    entities.value = await adapterApi.listEntities(conn.name)
    // Auto-select the first entity
    if (entities.value.length > 0) {
      await selectEntity(entities.value[0])
    }
  } catch (error) {
    console.error('Failed to load entities:', error)
  } finally {
    loadingEntities.value = false
  }
}

async function selectEntity(entity: string) {
  selectedEntity.value = entity
  if (!activeConnection.value) return
  try {
    entityStructure.value = await adapterApi.getEntityStructure(activeConnection.value.name, entity)
  } catch (error) {
    console.error('Failed to get entity structure:', error)
  }
  await loadDataPreview()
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

function addRecordToCanvas(record: Record<string, unknown>) {
  if (!activeConnection.value || !selectedEntity.value) return

  // Detect primary key and its value
  let primaryKey: string | null = null
  let primaryKeyValue: string | null = null
  if (entityStructure.value?.primary_key) {
    const pk = entityStructure.value.primary_key
    primaryKey = Array.isArray(pk) ? pk[0] : pk
    if (primaryKey && record[primaryKey] != null) {
      primaryKeyValue = String(record[primaryKey])
    }
  }

  emit('add-to-canvas', {
    record,
    connection: activeConnection.value.name,
    table: selectedEntity.value,
    primaryKey,
    primaryKeyValue,
  })
}

// -- File upload methods --

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function triggerFileInput(fieldKey: string) {
  pendingFileFieldKey.value = fieldKey
  fileInputRef.value?.click()
}

async function handleFileUpload(file: File, fieldKey: string) {
  uploading.value = true
  try {
    const result = await adapterApi.uploadDatabase(file)
    newConnection.value.config[fieldKey] = result.path
    uploadedFileName.value = result.filename
    uploadedFileSize.value = formatFileSize(result.size)

    // Auto-fill connection name if empty
    if (!newConnection.value.name) {
      newConnection.value.name = file.name.replace(/\.(db|sqlite|sqlite3)$/i, '')
    }
  } catch (error) {
    console.error('Failed to upload file:', error)
    connectionError.value = 'Failed to upload database file'
  } finally {
    uploading.value = false
  }
}

function onFileInputChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file && pendingFileFieldKey.value) {
    handleFileUpload(file, pendingFileFieldKey.value)
  }
  // Reset input so the same file can be re-selected
  input.value = ''
}

function onFileDrop(event: DragEvent, fieldKey: string) {
  const file = event.dataTransfer?.files?.[0]
  if (file) handleFileUpload(file, fieldKey)
}

function clearUploadedFile(fieldKey: string) {
  newConnection.value.config[fieldKey] = ''
  uploadedFileName.value = ''
  uploadedFileSize.value = ''
}

// -- JSON schema file methods --

function triggerJsonFileInput(fieldKey: string) {
  pendingJsonFieldKey.value = fieldKey
  jsonFileInputRef.value?.click()
}

function onJsonFileInputChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file && pendingJsonFieldKey.value) {
    handleJsonFile(file, pendingJsonFieldKey.value)
  }
  input.value = ''
}

function onJsonFileDrop(event: DragEvent, fieldKey: string) {
  const file = event.dataTransfer?.files?.[0]
  if (file) handleJsonFile(file, fieldKey)
}

async function handleJsonFile(file: File, fieldKey: string) {
  delete schemaErrors.value[fieldKey]
  try {
    const text = await file.text()
    const parsed = JSON.parse(text)
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('Schema must be a JSON object')
    }
    if (typeof parsed.graphName !== 'string') {
      throw new Error('Schema is missing a string "graphName"')
    }
    const vertices = (parsed.vertices && typeof parsed.vertices === 'object') ? parsed.vertices : {}
    const edges = (parsed.edges && typeof parsed.edges === 'object') ? parsed.edges : {}

    newConnection.value.config[fieldKey] = parsed
    schemaFiles.value[fieldKey] = {
      name: file.name,
      graphName: parsed.graphName,
      vertexCount: Object.keys(vertices).length,
      edgeCount: Object.keys(edges).length,
    }

    // Auto-fill graph_name to match if still blank
    if (!newConnection.value.config.graph_name) {
      newConnection.value.config.graph_name = parsed.graphName
    }
  } catch (e: unknown) {
    delete newConnection.value.config[fieldKey]
    delete schemaFiles.value[fieldKey]
    schemaErrors.value[fieldKey] = (e as Error).message || 'Invalid JSON'
  }
}

function clearJsonFile(fieldKey: string) {
  delete newConnection.value.config[fieldKey]
  delete schemaFiles.value[fieldKey]
  delete schemaErrors.value[fieldKey]
}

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

.connection-list {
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

.connection-item .disconnect-btn,
.connection-item .browse-btn {
  opacity: 0;
  transition: opacity 0.15s;
}

.connection-item:hover .disconnect-btn,
.connection-item:hover .browse-btn {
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

.file-upload-field {
  position: relative;
}

.file-drop-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 1.5rem;
  border: 2px dashed var(--p-content-border-color);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s;
}

.file-drop-zone:hover {
  border-color: var(--p-primary-color);
  background: var(--p-highlight-background);
}

.file-drop-zone.compact {
  padding: 0.75rem;
}

.file-selected {
  display: flex;
  align-items: center;
  padding: 0.75rem;
  border: 1px solid var(--p-primary-color);
  border-radius: 8px;
  background: var(--p-highlight-background);
}

.hidden-file-input {
  display: none;
}

/* Explorer modal layout */
.explorer-content {
  display: flex;
  height: 70vh;
  gap: 0;
}

.explorer-sidebar {
  width: 220px;
  border-right: 1px solid var(--p-content-border-color);
  display: flex;
  flex-direction: column;
}

.explorer-table-list {
  flex: 1;
  overflow-y: auto;
  padding: 0.5rem;
}

.explorer-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0.75rem;
}

.explorer-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.explorer-datatable {
  flex: 1;
  min-height: 0;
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

:root.gde-dark .file-drop-zone {
  border-color: #383838;
}

:root.gde-dark .file-drop-zone:hover {
  border-color: var(--p-primary-color);
  background: #2a2a2a;
}

:root.gde-dark .file-selected {
  background: #2a2a2a;
}

:root.gde-dark .explorer-sidebar {
  border-right-color: #383838;
}
</style>
