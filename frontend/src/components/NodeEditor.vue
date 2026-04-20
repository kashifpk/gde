<template>
  <div class="node-editor">
    <!-- Node Type Selector (for new nodes) -->
    <div v-if="props.mode === 'new' && props.nodeType !== 'edge'" class="mb-4">
      <label class="block font-medium mb-2">Node Type</label>
      <Select
        v-model="selectedNodeType"
        :options="availableNodeTypes"
        optionLabel="name"
        optionValue="id"
        placeholder="Select node type"
        class="w-full"
        @change="onNodeTypeChange"
      >
        <template #value="slotProps">
          <div v-if="slotProps.value" class="flex align-items-center gap-2">
            <div class="node-type-icon" :style="{ background: store.getTypeColor(slotProps.value) }">
              <LucideIcon :name="store.getTypeIcon(slotProps.value)" :size="14" color="white" />
            </div>
            <span>{{ getNodeTypeName(slotProps.value) }}</span>
          </div>
          <span v-else>Select node type</span>
        </template>
        <template #option="slotProps">
          <div class="flex align-items-center gap-2">
            <div class="node-type-icon" :style="{ background: slotProps.option.color }">
              <LucideIcon :name="slotProps.option.icon" :size="14" color="white" />
            </div>
            <span>{{ slotProps.option.name }}</span>
          </div>
        </template>
      </Select>
    </div>

    <!-- Header with Edge Type Selector -->
    <div v-if="props.nodeType === 'edge'" class="flex align-items-center justify-content-end mb-3">
      <span class="text-sm mr-2">Edge Type:</span>
      <SelectButton
        v-model="selectedEdgeType"
        :options="edgeTypeOptions"
        optionLabel="label"
        optionValue="value"
        :allowEmpty="false"
      />
    </div>

    <!-- Error Message -->
    <div v-if="errorMessage" class="p-message p-message-error mb-3">
      <span class="p-message-text">{{ errorMessage }}</span>
    </div>

    <!-- Dynamic Fields Based on Node Type -->
    <div class="fields-container mb-3">
      <div v-for="field in currentFields" :key="field.name" class="field-row mb-3">
        <label :for="field.name" class="block font-medium mb-1">
          {{ field.name }}
          <span v-if="field.required" class="text-red-500">*</span>
        </label>
        <!-- Icon field: show picker button -->
        <div v-if="field.name === 'icon' && (field.type === 'string' || !field.type)" class="flex align-items-center gap-2">
          <div class="icon-preview" :style="{ background: store.getTypeColor(selectedNodeType) }">
            <LucideIcon :name="(fieldsData[field.name] as string) || 'star'" :size="18" color="white" />
          </div>
          <Button
            :label="(fieldsData[field.name] as string) || 'Choose icon'"
            icon="pi pi-search"
            size="small"
            severity="secondary"
            outlined
            @click="openIconPicker(field.name)"
          />
        </div>
        <InputText
          v-else-if="field.type === 'string' || !field.type"
          :id="field.name"
          v-model="fieldsData[field.name]"
          class="w-full"
          :placeholder="field.name"
        />
        <Textarea
          v-else-if="field.type === 'text'"
          :id="field.name"
          v-model="fieldsData[field.name]"
          class="w-full"
          rows="3"
          :placeholder="field.name"
        />
        <InputNumber
          v-else-if="field.type === 'number'"
          :id="field.name"
          v-model="fieldsData[field.name]"
          class="w-full"
        />
        <InputText
          v-else
          :id="field.name"
          v-model="fieldsData[field.name]"
          class="w-full"
          :placeholder="field.name"
        />
      </div>
    </div>

    <!-- Extra Data Section (nodes only) -->
    <Panel
      v-if="props.nodeType !== 'edge'"
      :header="`Extra Data (${extraFields.length} field${extraFields.length !== 1 ? 's' : ''})`"
      toggleable
      :collapsed="!extraDataExpanded"
      @update:collapsed="extraDataExpanded = !$event"
      class="mb-3"
    >
      <template #icons>
        <SelectButton
          v-model="extraDataMode"
          :options="extraDataModeOptions"
          optionLabel="label"
          optionValue="value"
          :allowEmpty="false"
          class="extra-data-mode-toggle"
          @change="onModeSwitch"
        />
      </template>

      <!-- DB source info -->
      <div v-if="dbEntityStructure" class="db-source-info mb-2">
        <i class="pi pi-database"></i>
        Field types from: <strong>{{ dbEntityStructure.name }}</strong>
      </div>

      <!-- Structured mode -->
      <div v-if="extraDataMode === 'structured'">
        <div v-for="(field, index) in extraFields" :key="index" class="extra-field-row mb-3">
          <div class="flex align-items-center gap-2 mb-1">
            <div class="flex-grow-1 flex align-items-center gap-1">
              <InputText
                v-model="field.name"
                placeholder="Field name"
                class="flex-grow-1"
                size="small"
              />
              <span
                v-if="field.required"
                class="required-marker"
                v-tooltip.top="'Required by schema'"
              >*</span>
            </div>
            <Select
              v-model="field.type"
              :options="extraFieldTypeOptions"
              optionLabel="label"
              optionValue="value"
              placeholder="Type"
              class="extra-field-type-select"
              size="small"
            />
            <Button
              icon="pi pi-trash"
              severity="danger"
              text
              size="small"
              @click="extraFields.splice(index, 1)"
            />
          </div>
          <!-- Value input based on type + schema hints -->
          <Select
            v-if="field.enumOptions && field.enumOptions.length > 0"
            v-model="field.value"
            :options="field.enumOptions"
            placeholder="Select value"
            class="w-full"
            size="small"
            :showClear="!field.required"
          />
          <Textarea
            v-else-if="field.type === 'text'"
            v-model="field.value"
            class="w-full"
            rows="2"
            placeholder="Value"
            size="small"
          />
          <InputNumber
            v-else-if="field.type === 'number'"
            v-model="field.value"
            class="w-full"
            size="small"
            :min="field.minimum"
            :max="field.maximum"
          />
          <div v-else-if="field.type === 'boolean'" class="flex align-items-center gap-2 mt-1">
            <Checkbox v-model="field.value" :binary="true" />
            <span class="text-sm">{{ field.value ? 'true' : 'false' }}</span>
          </div>
          <InputText
            v-else
            v-model="field.value"
            class="w-full"
            placeholder="Value"
            size="small"
          />
          <div v-if="field.description" class="field-description text-xs opacity-60 mt-1">
            {{ field.description }}
          </div>
        </div>
        <Button
          label="Add Field"
          icon="pi pi-plus"
          severity="secondary"
          text
          size="small"
          @click="extraFields.push({ name: '', type: 'string', value: '' })"
        />
      </div>

      <!-- JSON mode -->
      <div v-else>
        <Codemirror
          v-model="extraJsonText"
          :style="{ height: '150px' }"
          :extensions="codemirrorExtensions"
        />
        <div v-if="jsonError" class="json-error mt-1">
          <i class="pi pi-exclamation-triangle"></i> {{ jsonError }}
        </div>
      </div>
    </Panel>

    <!-- Action Buttons -->
    <div class="flex justify-content-end gap-2 mt-4">
      <Button
        label="Cancel"
        icon="pi pi-times"
        severity="secondary"
        text
        @click="$emit('cancel')"
      />
      <Button
        label="Save"
        icon="pi pi-check"
        @click="save()"
      />
    </div>

    <!-- Icon Picker -->
    <IconPicker
      v-model:visible="showIconPicker"
      :selected="(fieldsData[iconPickerField] as string) || ''"
      @select="onIconSelected"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, computed, watch } from "vue"
import { useAppStore } from '../stores/app'
import type { FieldDefinition } from '../services/fileService'
import LucideIcon from './LucideIcon.vue'
import IconPicker from './IconPicker.vue'
import { Codemirror } from "vue-codemirror"
import { json as jsonLang } from "@codemirror/lang-json"
import { oneDark } from "@codemirror/theme-one-dark"
import { adapterApi } from '../services/adapters'
import type { EntityStructure } from '../services/adapters'

const codemirrorExtensions = [jsonLang(), oneDark]

const showIconPicker = ref(false)
const iconPickerField = ref('')

function openIconPicker(fieldName: string) {
  iconPickerField.value = fieldName
  showIconPicker.value = true
}

function onIconSelected(iconName: string) {
  fieldsData.value[iconPickerField.value] = iconName
}

interface Props {
  modelValue: Record<string, unknown>
  mode: 'new' | 'update'
  nodeType: string
}

const props = defineProps<Props>()
const emit = defineEmits(['update:modelValue', 'cancel', 'save'])

const store = useAppStore()
const errorMessage = ref("")
const fieldsData = ref<Record<string, unknown>>({})
const selectedEdgeType = ref('default')
const selectedNodeType = ref('default')

// Extra data state
interface ExtraField {
  name: string
  type: string
  value: unknown
  // Hints sourced from the connection's EntityStructure (schema-driven):
  enumOptions?: Array<string | number | boolean | null>
  minimum?: number
  maximum?: number
  required?: boolean
  description?: string
}
const extraDataMode = ref<'structured' | 'json'>('structured')
const extraFields = ref<ExtraField[]>([])
const extraJsonText = ref('{}')
const jsonError = ref('')
const extraDataExpanded = ref(false)
const dbEntityStructure = ref<EntityStructure | null>(null)

const VISUAL_FIELDS = new Set([
  'label', 'color', 'icon', 'node_type', 'displayType', 'displayValue',
  'gdeNode', 'source', '_hiddenNeighborCount', 'id'
])

const extraFieldTypeOptions = [
  { label: 'String', value: 'string' },
  { label: 'Number', value: 'number' },
  { label: 'Text', value: 'text' },
  { label: 'Boolean', value: 'boolean' }
]

const extraDataModeOptions = [
  { label: 'Fields', value: 'structured' },
  { label: 'JSON', value: 'json' }
]

// Edge type options for SelectButton
const edgeTypeOptions = [
  { label: 'Bezier', value: 'default' },
  { label: 'Smooth', value: 'smoothstep' },
  { label: 'Straight', value: 'straight' }
]

// Available node types from store
const availableNodeTypes = computed(() => store.nodeTypes)

// Get node type name
const getNodeTypeName = (typeId: string): string => {
  const nodeType = store.nodeTypesMap[typeId]
  return nodeType?.name || typeId
}

// Current fields based on selected node type
const currentFields = computed<FieldDefinition[]>(() => {
  if (props.nodeType === 'edge') {
    return [
      { name: 'label', type: 'string', required: false }
    ]
  }

  const nodeType = store.nodeTypesMap[selectedNodeType.value]
  if (nodeType?.fields) {
    return nodeType.fields
  }

  // Default fields
  return [
    { name: 'label', type: 'string', required: true }
  ]
})

// Handle node type change
const onNodeTypeChange = () => {
  fieldsData.value.node_type = selectedNodeType.value
}

// --- Extra data helpers ---

function getSchemaFieldNames(): Set<string> {
  const names = new Set<string>()
  for (const f of currentFields.value) {
    names.add(f.name)
  }
  return names
}

function inferFieldType(value: unknown): string {
  if (typeof value === 'number') return 'number'
  if (typeof value === 'boolean') return 'boolean'
  if (typeof value === 'string' && value.length > 100) return 'text'
  return 'string'
}

function mapDbType(dbType: string): string {
  const t = dbType.toUpperCase()
  if (t.includes('INT') || t.includes('REAL') || t.includes('FLOAT') || t.includes('DOUBLE') || t.includes('NUMERIC') || t.includes('DECIMAL')) return 'number'
  if (t.includes('BOOL')) return 'boolean'
  if (t.includes('TEXT') || t.includes('CLOB')) return 'text'
  return 'string'
}

function deriveFieldHints(key: string, inferredType: string): Partial<ExtraField> {
  const out: Partial<ExtraField> = { type: inferredType }
  if (!dbEntityStructure.value) return out
  const dbField = dbEntityStructure.value.fields.find(f => f.name === key)
  if (!dbField) return out

  out.type = mapDbType(dbField.type)
  if (dbField.enum && dbField.enum.length > 0) out.enumOptions = dbField.enum
  if (typeof dbField.minimum === 'number') out.minimum = dbField.minimum
  if (typeof dbField.maximum === 'number') out.maximum = dbField.maximum
  if (dbField.nullable === false) out.required = true
  if (dbField.description) out.description = dbField.description
  return out
}

function initExtraFields() {
  const schemaFields = getSchemaFieldNames()
  const extras: ExtraField[] = []

  for (const [key, value] of Object.entries(fieldsData.value)) {
    if (VISUAL_FIELDS.has(key) || schemaFields.has(key)) continue
    const inferred = inferFieldType(value)
    const hints = deriveFieldHints(key, inferred)
    extras.push({
      name: key,
      type: hints.type ?? inferred,
      value: value ?? '',
      enumOptions: hints.enumOptions,
      minimum: hints.minimum,
      maximum: hints.maximum,
      required: hints.required,
      description: hints.description,
    })
  }

  extraFields.value = extras
  if (extras.length > 0) {
    extraDataExpanded.value = true
  }
  syncExtraFieldsToJson()
}

function syncExtraFieldsToJson() {
  const obj: Record<string, unknown> = {}
  for (const f of extraFields.value) {
    if (f.name) obj[f.name] = f.value
  }
  extraJsonText.value = JSON.stringify(obj, null, 2)
  jsonError.value = ''
}

function syncJsonToExtraFields(): boolean {
  try {
    const obj = JSON.parse(extraJsonText.value)
    if (typeof obj !== 'object' || obj === null || Array.isArray(obj)) {
      jsonError.value = 'Must be a JSON object'
      return false
    }
    const newFields: ExtraField[] = []
    for (const [key, value] of Object.entries(obj)) {
      const existing = extraFields.value.find(f => f.name === key)
      const inferred = existing?.type || inferFieldType(value)
      const hints = deriveFieldHints(key, inferred)
      newFields.push({
        name: key,
        type: hints.type ?? inferred,
        value: value ?? '',
        enumOptions: hints.enumOptions,
        minimum: hints.minimum,
        maximum: hints.maximum,
        required: hints.required,
        description: hints.description,
      })
    }
    extraFields.value = newFields
    jsonError.value = ''
    return true
  } catch (e: unknown) {
    jsonError.value = (e as Error).message
    return false
  }
}

function onModeSwitch() {
  if (extraDataMode.value === 'json') {
    // Switching to JSON — serialize structured fields
    syncExtraFieldsToJson()
  } else {
    // Switching to structured — parse JSON
    if (!syncJsonToExtraFields()) {
      // Revert mode switch on parse error
      extraDataMode.value = 'json'
    }
  }
}

async function fetchDbStructure() {
  const source = props.modelValue.source as { connection?: string; table?: string } | undefined
  if (!source?.connection || !source?.table) return
  try {
    dbEntityStructure.value = await adapterApi.getEntityStructure(source.connection, source.table)
  } catch {
    // Backend unavailable — silently degrade
  }
}

onMounted(async () => {
  // Initialize from model value
  fieldsData.value = { ...props.modelValue }

  if (props.nodeType !== 'edge') {
    selectedNodeType.value = (props.modelValue.node_type as string) || props.nodeType || 'default'
    fieldsData.value.node_type = selectedNodeType.value
  }

  if (props.nodeType === 'edge') {
    selectedEdgeType.value = (props.modelValue.type as string) || 'default'
  }

  // For nodes, init extra fields (after schema is resolved)
  if (props.nodeType !== 'edge') {
    // Fetch DB structure first if node is DB-sourced (enriches field types)
    await fetchDbStructure()
    initExtraFields()
  }
})

// Watch for node type changes to update fields and re-classify extra fields
watch(selectedNodeType, (newType) => {
  fieldsData.value.node_type = newType
  if (props.nodeType !== 'edge') {
    // Merge current extra fields back into fieldsData before re-init
    for (const f of extraFields.value) {
      if (f.name) fieldsData.value[f.name] = f.value
    }
    initExtraFields()
  }
})

const save = () => {
  // Validate required fields
  for (const field of currentFields.value) {
    if (field.required && !fieldsData.value[field.name]) {
      errorMessage.value = `${field.name} is required`
      return
    }
  }

  const nodeData: Record<string, unknown> = {
    ...fieldsData.value,
    id: props.modelValue.id
  }

  // Add edge type for edges
  if (props.nodeType === 'edge') {
    nodeData.type = selectedEdgeType.value
  } else {
    nodeData.node_type = selectedNodeType.value

    // Merge extra fields
    if (extraDataMode.value === 'json') {
      if (!syncJsonToExtraFields()) {
        errorMessage.value = 'Fix JSON errors before saving'
        return
      }
    }

    // Remove old extra keys (keys not in schema or visual fields)
    const schemaFields = getSchemaFieldNames()
    for (const key of Object.keys(nodeData)) {
      if (!VISUAL_FIELDS.has(key) && !schemaFields.has(key)) {
        delete nodeData[key]
      }
    }

    // Validate and add current extra fields
    const extraNames = new Set<string>()
    for (const field of extraFields.value) {
      if (!field.name) continue
      if (extraNames.has(field.name)) {
        errorMessage.value = `Duplicate extra field: "${field.name}"`
        return
      }
      if (schemaFields.has(field.name) || VISUAL_FIELDS.has(field.name)) {
        errorMessage.value = `"${field.name}" conflicts with an existing field`
        return
      }
      extraNames.add(field.name)

      // Type coercion
      let value = field.value
      if (field.type === 'number') {
        value = Number(value) || 0
      } else if (field.type === 'boolean') {
        value = Boolean(value)
      } else {
        value = value != null ? String(value) : ''
      }
      nodeData[field.name] = value
    }
  }

  emit('update:modelValue', nodeData)
  emit('save')
}
</script>

<style scoped>
.node-editor {
  padding: 0.5rem;
}

.node-type-icon {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 12px;
}

.icon-preview {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.p-message-error {
  background-color: var(--p-red-50);
  border: 1px solid var(--p-red-200);
  border-radius: var(--p-border-radius);
  padding: 0.75rem 1rem;
  color: var(--p-red-700);
}

:root.gde-dark .p-message-error {
  background-color: color-mix(in srgb, var(--p-red-500) 20%, transparent);
  border-color: var(--p-red-400);
  color: var(--p-red-300);
}

.extra-data-mode-toggle {
  transform: scale(0.85);
}

.extra-field-type-select {
  width: 110px;
  flex-shrink: 0;
}

.extra-field-row {
  padding: 0.5rem;
  border: 1px solid var(--p-surface-200);
  border-radius: var(--p-border-radius);
  background: var(--p-surface-50);
}

:root.gde-dark .extra-field-row {
  border-color: var(--p-surface-600);
  background: var(--p-surface-800);
}

.db-source-info {
  font-size: 0.85rem;
  color: var(--p-primary-color);
  padding: 0.25rem 0.5rem;
  background: color-mix(in srgb, var(--p-primary-color) 10%, transparent);
  border-radius: var(--p-border-radius);
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.json-error {
  font-size: 0.85rem;
  color: var(--p-red-500);
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.required-marker {
  color: var(--p-red-500);
  font-weight: bold;
  font-size: 1rem;
  line-height: 1;
  padding: 0 0.25rem;
  cursor: help;
}

.field-description {
  font-style: italic;
}
</style>
