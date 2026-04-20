<template>
  <div
    class="vue-flow__node-person"
    :class="{ selected: selected }"
  >
    <!-- Background circle -->
    <div class="node-circle" :style="circleStyle">
      <i class="pi pi-user node-icon"></i>
    </div>

    <!-- Person name label -->
    <div class="node-label">{{ data.label }}</div>

    <!-- Frontier badge -->
    <FrontierBadge :count="data._hiddenNeighborCount || 0" />

    <!-- Handles for connections -->
    <Handle
      v-for="handle in handles"
      :key="handle.id"
      :type="handle.type"
      :position="handle.position"
      :id="handle.id"
      class="vue-flow__handle"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import FrontierBadge from './FrontierBadge.vue'

interface Props extends NodeProps {
  data: {
    label: string
    color: string
  }
}

const props = defineProps<Props>()

const circleStyle = computed(() => ({
  backgroundColor: props.data.color || '#22c55e',
  borderColor: '#16a34a'
}))

// Define connection handles
const handles = [
  { id: 'top-target', type: 'target', position: Position.Top },
  { id: 'top-source', type: 'source', position: Position.Top },
  { id: 'bottom-target', type: 'target', position: Position.Bottom },
  { id: 'bottom-source', type: 'source', position: Position.Bottom },
  { id: 'left-target', type: 'target', position: Position.Left },
  { id: 'left-source', type: 'source', position: Position.Left },
  { id: 'right-target', type: 'target', position: Position.Right },
  { id: 'right-source', type: 'source', position: Position.Right },
]
</script>

<style scoped>
.vue-flow__node-person {
  position: relative;
  background: transparent;
  padding: 0;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}

.node-circle {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: 2px solid #16a34a;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #22c55e;
  position: relative;
  overflow: hidden;
  transition: all 0.15s;
}

.vue-flow__node-person.selected .node-circle {
  border-color: #ff6b6b;
  border-width: 3px;
  box-shadow: 0 0 10px rgba(255, 107, 107, 0.5);
}

.node-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}

.node-icon {
  font-size: 24px;
  color: white;
  user-select: none;
}

.node-label {
  position: absolute;
  bottom: -25px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 12px;
  white-space: nowrap;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  pointer-events: none;
  background: var(--gde-label-bg);
  color: var(--gde-label-color);
  padding: 2px 6px;
  border-radius: 4px;
}

.vue-flow__handle {
  width: 8px;
  height: 8px;
  background: var(--gde-handle-bg);
  border: 1px solid var(--gde-handle-border);
}

.vue-flow__handle:hover {
  background: #22c55e;
}
</style>
