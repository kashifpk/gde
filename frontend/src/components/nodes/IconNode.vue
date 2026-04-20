<template>
  <div 
    class="vue-flow__node-icon"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Icon circle -->
    <div class="icon-circle" :style="circleStyle">
      <LucideIcon :name="data.icon || 'star'" :size="26" color="#ffffff" />
    </div>
    
    <!-- Icon label -->
    <div class="icon-label">{{ data.label }}</div>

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
import LucideIcon from '../LucideIcon.vue'

interface Props extends NodeProps {
  data: {
    label: string
    color: string
    icon?: string
  }
}

const props = defineProps<Props>()

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#f44336' : '#607d8b',
  borderWidth: props.selected ? '2px' : '1px'
}))

const circleStyle = computed(() => ({
  backgroundColor: props.data.color || '#607d8b',
  borderColor: '#455a64'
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
.vue-flow__node-icon {
  position: relative;
  border-radius: 50%;
  border: 1px solid var(--gde-node-border);
  background: transparent;
  padding: 0;
  width: 70px;
  height: 70px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  transition: all 0.1s linear;
}

.vue-flow__node-icon.selected {
  border-color: #f44336;
  border-width: 2px;
}

.icon-circle {
  width: 66px;
  height: 66px;
  border-radius: 50%;
  border: 2px solid var(--gde-node-border);
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #607d8b;
  overflow: hidden;
}

.icon-display {
  font-size: 26px;
  color: #ffffff;
  user-select: none;
}

.icon-label {
  position: absolute;
  bottom: -25px;
  left: 50%;
  transform: translateX(-50%);
  color: var(--gde-label-color);
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  pointer-events: none;
  background: var(--gde-label-bg);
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
  background: #f44336;
}

.vue-flow__node-icon.selected .vue-flow__handle {
  background: #f44336;
}
</style>