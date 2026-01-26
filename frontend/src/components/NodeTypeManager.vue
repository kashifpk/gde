<template>
  <div class="node-type-manager">
    <!-- Header -->
    <div class="section-header">
      <span class="font-semibold">Node Types</span>
      <Button icon="pi pi-plus" text size="small" @click="showNewType = true" v-tooltip="'New type'" />
    </div>

    <p class="text-sm opacity-60 mb-3">Drag a node type onto the canvas to create a node, or double-click on the canvas.</p>

    <!-- Node Type List -->
    <div class="node-type-list">
      <div
        v-for="nodeType in nodeTypes"
        :key="nodeType.type"
        class="node-type-item"
        draggable="true"
        @dragstart="onDragStart($event, nodeType)"
      >
        <div class="node-type-icon" :style="{ background: nodeType.color }">
          <i :class="nodeType.icon"></i>
        </div>
        <div class="node-type-info">
          <span class="node-type-name">{{ nodeType.label }}</span>
          <span class="node-type-desc">{{ nodeType.description }}</span>
        </div>
      </div>
    </div>

    <!-- New Node Type Dialog -->
    <Dialog v-model:visible="showNewType" header="New Node Type" modal :style="{ width: '24rem' }">
      <div class="flex flex-column gap-4">
        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Type Name</label>
          <InputText v-model="newType.type" placeholder="e.g. server, document" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Display Label</label>
          <InputText v-model="newType.label" placeholder="e.g. Server, Document" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Icon (PrimeIcons class)</label>
          <InputText v-model="newType.icon" placeholder="e.g. pi pi-server" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Color</label>
          <div class="flex gap-2">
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
      </div>

      <template #footer>
        <Button label="Cancel" text @click="showNewType = false" />
        <Button label="Add" icon="pi pi-plus" @click="addNodeType" :disabled="!newType.type || !newType.label" />
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

interface NodeType {
  type: string
  label: string
  icon: string
  color: string
  description: string
}

const emit = defineEmits<{
  (e: 'drag-start', data: { type: string; label: string }): void
}>()

const showNewType = ref(false)

const nodeTypes = ref<NodeType[]>([
  { type: 'default', label: 'Default', icon: 'pi pi-circle', color: '#6366f1', description: 'Basic node' },
  { type: 'person', label: 'Person', icon: 'pi pi-user', color: '#22c55e', description: 'Person or contact' },
  { type: 'organization', label: 'Organization', icon: 'pi pi-building', color: '#f59e0b', description: 'Company or group' },
  { type: 'icon', label: 'Icon', icon: 'pi pi-star', color: '#ec4899', description: 'Icon-based node' },
  { type: 'titled', label: 'Titled', icon: 'pi pi-bookmark', color: '#8b5cf6', description: 'Node with title bar' },
])

const newType = ref({
  type: '',
  label: '',
  icon: 'pi pi-circle',
  color: '#6366f1'
})

const colorOptions = [
  '#6366f1', '#8b5cf6', '#ec4899', '#ef4444',
  '#f59e0b', '#22c55e', '#14b8a6', '#3b82f6'
]

function onDragStart(event: DragEvent, nodeType: NodeType) {
  if (event.dataTransfer) {
    event.dataTransfer.setData('application/gde-node-type', JSON.stringify({
      type: nodeType.type,
      label: nodeType.label
    }))
    event.dataTransfer.effectAllowed = 'move'
  }
}

function addNodeType() {
  if (!newType.value.type || !newType.value.label) return

  nodeTypes.value.push({
    type: newType.value.type,
    label: newType.value.label,
    icon: newType.value.icon || 'pi pi-circle',
    color: newType.value.color,
    description: 'Custom node type'
  })

  newType.value = { type: '', label: '', icon: 'pi pi-circle', color: '#6366f1' }
  showNewType.value = false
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
  gap: 0.5rem;
}

.node-type-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.625rem 0.75rem;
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

.node-type-icon {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 0.875rem;
}

.node-type-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
}

.node-type-name {
  font-weight: 500;
  font-size: 0.875rem;
}

.node-type-desc {
  font-size: 0.75rem;
  opacity: 0.6;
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
