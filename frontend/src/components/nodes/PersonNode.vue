<template>
  <div
    class="vue-flow__node-person"
    :class="{ selected: selected }"
  >
    <!-- Background circle -->
    <div class="node-circle" :style="circleStyle">
      <!-- Profile image if available -->
      <img
        v-if="data.displayType === 'image' && data.displayValue"
        :src="data.displayValue"
        class="node-image"
        alt="Person photo"
      />
      <!-- Default person icon -->
      <i v-else class="pi pi-user node-icon"></i>
    </div>

    <!-- Person name label -->
    <div class="node-label">{{ data.label }}</div>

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

interface Props extends NodeProps {
  data: {
    gdeNode: any
    label: string
    color: string
    displayType: string
    displayValue: string
  }
}

const props = defineProps<Props>()

const circleStyle = computed(() => ({
  backgroundColor: props.data.color || '#22c55e',
  borderColor: '#16a34a'
}))

// Define connection handles
const handles = [
  { id: 'top', type: 'target', position: Position.Top },
  { id: 'bottom', type: 'source', position: Position.Bottom },
  { id: 'left', type: 'target', position: Position.Left },
  { id: 'right', type: 'source', position: Position.Right }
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
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
  padding: 2px 6px;
  border-radius: 4px;
}

.vue-flow__handle {
  width: 8px;
  height: 8px;
  background: #555;
  border: 1px solid #333;
}

.vue-flow__handle:hover {
  background: #22c55e;
}
</style>
