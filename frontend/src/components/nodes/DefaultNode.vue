<template>
  <div 
    class="vue-flow__node-default"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Background circle -->
    <div class="node-circle" :style="circleStyle">
      <div class="node-text">
        {{ data.label?.charAt(0)?.toUpperCase() || '?' }}
      </div>
    </div>
    
    <!-- Node label -->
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

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#ff6b6b' : '#555',
  borderWidth: props.selected ? '2px' : '1px'
}))

const circleStyle = computed(() => ({
  backgroundColor: props.data.color || '#1b1b1b',
  borderColor: '#cccccc'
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
.vue-flow__node-default {
  position: relative;
  border-radius: 50%;
  border: 1px solid var(--gde-node-border);
  background: transparent;
  padding: 0;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  transition: all 0.1s linear;
}

.vue-flow__node-default.selected {
  border-color: #ff6b6b;
  border-width: 2px;
}

.node-circle {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: 1px solid var(--gde-node-border);
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #1b1b1b;
  position: relative;
  overflow: hidden;
}

.node-icon {
  font-family: 'Material Icons';
  font-size: 22px;
  color: #fff;
  user-select: none;
}

.node-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}

.node-text {
  font-size: 18px;
  font-weight: bold;
  color: #fff;
  user-select: none;
}

.node-label {
  position: absolute;
  bottom: -25px;
  left: 50%;
  transform: translateX(-50%);
  color: var(--gde-label-color);
  font-size: 12px;
  white-space: nowrap;
  max-width: 120px;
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
  background: #888;
}
</style>