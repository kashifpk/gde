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

onMounted(() => {
  // Initialize from model value
  fieldsData.value = { ...props.modelValue }

  if (props.nodeType !== 'edge') {
    selectedNodeType.value = (props.modelValue.node_type as string) || props.nodeType || 'default'
    fieldsData.value.node_type = selectedNodeType.value
  }

  if (props.nodeType === 'edge') {
    selectedEdgeType.value = (props.modelValue.type as string) || 'default'
  }
})

// Watch for node type changes to update fields
watch(selectedNodeType, (newType) => {
  fieldsData.value.node_type = newType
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
</style>
