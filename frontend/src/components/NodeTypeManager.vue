<template>
  <div class="node-type-manager">
    <!-- Header -->
    <div class="section-header">
      <span class="font-semibold">Node Types</span>
      <Button icon="pi pi-plus" text size="small" @click="openNewTypeDialog" v-tooltip="'New type'" />
    </div>

    <p class="text-sm opacity-60 mb-3">Drag a node type onto the canvas to create a node, or double-click on the canvas.</p>

    <!-- Grouped Node Type List -->
    <div class="node-type-list">
      <div v-for="group in groupedTypes" :key="group.name" class="type-group">
        <div class="group-header" @click="toggleGroup(group.name)">
          <i :class="collapsedGroups.has(group.name) ? 'pi pi-chevron-right' : 'pi pi-chevron-down'" class="text-xs"></i>
          <span>{{ group.name }}</span>
          <span class="group-count">{{ group.types.length }}</span>
        </div>
        <div v-if="!collapsedGroups.has(group.name)" class="group-items">
          <div
            v-for="nodeType in group.types"
            :key="nodeType.id"
            class="node-type-item"
            draggable="true"
            @dragstart="onDragStart($event, nodeType)"
            @contextmenu.prevent="onTypeContextMenu($event, nodeType)"
          >
            <div class="node-type-icon" :style="{ background: nodeType.color }">
              <LucideIcon :name="nodeType.icon" :size="16" color="white" />
            </div>
            <div class="node-type-info">
              <span class="node-type-name">{{ nodeType.name }}</span>
              <span class="node-type-scope">{{ getTypeScope(nodeType.id) }}</span>
            </div>
            <Button
              v-if="getTypeScope(nodeType.id) !== 'built-in'"
              icon="pi pi-trash"
              text
              size="small"
              severity="danger"
              class="delete-btn"
              @click.stop="deleteType(nodeType.id)"
              v-tooltip="'Delete type'"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- New Node Type Dialog -->
    <Dialog v-model:visible="showNewType" header="New Node Type" modal :style="{ width: '26rem' }">
      <div class="flex flex-column gap-4">
        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Type ID</label>
          <InputText v-model="newType.id" placeholder="e.g. server, vehicle" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Display Name</label>
          <InputText v-model="newType.name" placeholder="e.g. Server, Vehicle" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Icon</label>
          <div class="flex align-items-center gap-2">
            <div class="icon-preview" :style="{ background: newType.color }">
              <LucideIcon :name="newType.icon" :size="18" color="white" />
            </div>
            <Button
              :label="newType.icon || 'Choose icon'"
              icon="pi pi-search"
              size="small"
              severity="secondary"
              outlined
              @click="showIconPicker = true"
            />
          </div>
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Group</label>
          <InputText v-model="newType.group" placeholder="e.g. Infrastructure, People" class="w-full" list="group-suggestions" />
          <datalist id="group-suggestions">
            <option v-for="g in existingGroups" :key="g" :value="g" />
          </datalist>
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Color</label>
          <div class="flex gap-2 flex-wrap">
            <div
              v-for="color in colorOptions"
              :key="color"
              class="color-option"
              :style="{ background: color }"
              :class="{ selected: newType.color === color }"
              @click="newType.color = color"
            ></div>
          </div>
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Title Field</label>
          <InputText v-model="newType.titleField" placeholder="e.g. name, label, title" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Save to</label>
          <SelectButton
            v-model="newTypeScope"
            :options="scopeOptions"
            optionLabel="label"
            optionValue="value"
            :allowEmpty="false"
          />
        </div>
      </div>

      <template #footer>
        <Button label="Cancel" text @click="showNewType = false" />
        <Button label="Add" icon="pi pi-plus" @click="addNewType" :disabled="!newType.id || !newType.name" />
      </template>
    </Dialog>

    <!-- Icon Picker -->
    <IconPicker
      v-model:visible="showIconPicker"
      :selected="newType.icon"
      @select="onIconSelected"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useAppStore } from '../stores/app'
import { defaultNodeTypes } from '../defaultTypes'
import type { NodeTypeDefinition } from '../services/fileService'
import LucideIcon from './LucideIcon.vue'
import IconPicker from './IconPicker.vue'

const appStore = useAppStore()

const showNewType = ref(false)
const showIconPicker = ref(false)
const collapsedGroups = ref(new Set<string>())
const newTypeScope = ref<'file' | 'global'>('file')

const defaultTypeIds = new Set(defaultNodeTypes.map(t => t.id))

const newType = ref({
  id: '',
  name: '',
  icon: 'circle',
  color: '#6366f1',
  group: 'Custom',
  titleField: 'label',
})

const colorOptions = [
  '#6366f1', '#8b5cf6', '#ec4899', '#ef4444',
  '#f59e0b', '#22c55e', '#14b8a6', '#3b82f6',
  '#64748b', '#06b6d4', '#84cc16', '#d946ef'
]

const scopeOptions = [
  { label: 'This Graph', value: 'file' },
  { label: 'Global Library', value: 'global' }
]

// Determine scope of a type
function getTypeScope(typeId: string): 'built-in' | 'global' | 'file' {
  if (defaultTypeIds.has(typeId)) {
    // Check if overridden by file or global
    const inFile = appStore.currentFile?.nodeTypes?.some(t => t.id === typeId)
    if (inFile) return 'file'
    const inGlobal = appStore.globalNodeTypes.some(t => t.id === typeId)
    if (inGlobal) return 'global'
    return 'built-in'
  }
  const inFile = appStore.currentFile?.nodeTypes?.some(t => t.id === typeId)
  if (inFile) return 'file'
  const inGlobal = appStore.globalNodeTypes.some(t => t.id === typeId)
  if (inGlobal) return 'global'
  return 'built-in'
}

// Get existing group names for autocomplete
const existingGroups = computed(() => {
  const groups = new Set<string>()
  for (const t of appStore.nodeTypes) {
    if (t.group) groups.add(t.group)
  }
  return Array.from(groups).sort()
})

// Group types by group field
const groupedTypes = computed(() => {
  const groups = new Map<string, NodeTypeDefinition[]>()

  for (const nodeType of appStore.nodeTypes) {
    const groupName = nodeType.group || 'Ungrouped'
    if (!groups.has(groupName)) {
      groups.set(groupName, [])
    }
    groups.get(groupName)!.push(nodeType)
  }

  return Array.from(groups.entries())
    .map(([name, types]) => ({ name, types }))
    .sort((a, b) => a.name.localeCompare(b.name))
})

function toggleGroup(name: string) {
  if (collapsedGroups.value.has(name)) {
    collapsedGroups.value.delete(name)
  } else {
    collapsedGroups.value.add(name)
  }
}

function onDragStart(event: DragEvent, nodeType: NodeTypeDefinition) {
  if (event.dataTransfer) {
    event.dataTransfer.setData('application/gde-node-type', JSON.stringify({
      type: nodeType.id,
      label: nodeType.name
    }))
    event.dataTransfer.effectAllowed = 'move'
  }
}

function onTypeContextMenu(_event: MouseEvent, _nodeType: NodeTypeDefinition) {
  // Reserved for future right-click menu
}

function openNewTypeDialog() {
  newType.value = {
    id: '',
    name: '',
    icon: 'circle',
    color: '#6366f1',
    group: 'Custom',
    titleField: 'label',
  }
  newTypeScope.value = 'file'
  showNewType.value = true
}

function onIconSelected(iconName: string) {
  newType.value.icon = iconName
}

function addNewType() {
  if (!newType.value.id || !newType.value.name) return

  const typeDef: NodeTypeDefinition = {
    id: newType.value.id,
    name: newType.value.name,
    icon: newType.value.icon || 'circle',
    color: newType.value.color,
    titleField: newType.value.titleField || 'label',
    group: newType.value.group || 'Custom',
    fields: [
      { name: newType.value.titleField || 'label', type: 'string', required: true }
    ]
  }

  if (newTypeScope.value === 'global') {
    appStore.addGlobalNodeType(typeDef)
  } else {
    appStore.addNodeType(typeDef)
  }

  showNewType.value = false
}

function deleteType(typeId: string) {
  const scope = getTypeScope(typeId)
  if (scope === 'file') {
    appStore.removeNodeType(typeId)
  } else if (scope === 'global') {
    appStore.removeGlobalNodeType(typeId)
  }
}
</script>

<style scoped>
.node-type-manager {
  height: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.section-header span:first-child {
  flex: 1;
}

.node-type-list {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.type-group {
  margin-bottom: 0.25rem;
}

.group-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.375rem 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  opacity: 0.7;
  cursor: pointer;
  user-select: none;
  border-radius: 4px;
}

.group-header:hover {
  opacity: 1;
  background: var(--p-highlight-background);
}

.group-count {
  margin-left: auto;
  font-size: 0.7rem;
  opacity: 0.5;
  font-weight: 400;
}

.group-items {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding-left: 0.25rem;
}

.node-type-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0.75rem;
  background: var(--p-highlight-background);
  border-radius: 8px;
  cursor: grab;
  transition: all 0.15s;
}

.node-type-item:hover {
  transform: translateX(2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.node-type-item:active {
  cursor: grabbing;
}

.node-type-item .delete-btn {
  opacity: 0;
  transition: opacity 0.15s;
}

.node-type-item:hover .delete-btn {
  opacity: 1;
}

.node-type-icon {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.node-type-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
  min-width: 0;
}

.node-type-name {
  font-weight: 500;
  font-size: 0.875rem;
}

.node-type-scope {
  font-size: 0.7rem;
  opacity: 0.5;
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

.color-option {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  cursor: pointer;
  border: 2px solid transparent;
  transition: all 0.15s;
}

.color-option:hover {
  transform: scale(1.1);
}

.color-option.selected {
  border-color: var(--p-text-color);
}

/* Dark mode */
:root.gde-dark .node-type-item {
  background: #2a2a2a;
}

:root.gde-dark .node-type-item:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}
</style>
