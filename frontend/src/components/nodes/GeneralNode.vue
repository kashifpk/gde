<template>
  <div 
    class="vue-flow__node-general"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Content area -->
    <div class="node-content" v-html="data.content"></div>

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
    content?: string
    color?: string
  }
}

const props = defineProps<Props>()

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#ff6b6b' : undefined,
  borderWidth: props.selected ? '2px' : '1px',
  backgroundColor: props.data.color || undefined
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
.vue-flow__node-general {
  position: relative;
  border-radius: 8px;
  border: 1px solid var(--gde-node-border);
  background: var(--gde-node-bg);
  padding: 12px;
  min-width: 120px;
  min-height: 60px;
  max-width: 300px;
  transition: all 0.1s linear;
}

.vue-flow__node-general.selected {
  border-color: #ff6b6b;
  border-width: 2px;
}

.node-content {
  color: var(--gde-node-text);
  font-size: 14px;
  line-height: 1.4;
  word-wrap: break-word;
  overflow-wrap: break-word;
  max-height: 200px;
  overflow-y: auto;
}

.node-content :deep(h1),
.node-content :deep(h2),
.node-content :deep(h3),
.node-content :deep(h4),
.node-content :deep(h5),
.node-content :deep(h6) {
  margin: 0.5em 0;
  font-weight: 600;
}

.node-content :deep(p) {
  margin: 0.5em 0;
}

.node-content :deep(strong) {
  font-weight: 600;
}

.node-content :deep(em) {
  color: var(--gde-node-text-muted);
}

.node-content :deep(a) {
  color: #4fc3f7;
  text-decoration: underline;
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