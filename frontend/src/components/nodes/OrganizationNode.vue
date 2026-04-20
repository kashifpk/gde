<template>
  <div 
    class="vue-flow__node-organization"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Organization icon -->
    <div class="org-header">
      <div class="org-icon">🏢</div>
      <div class="org-name">{{ data.label }}</div>
    </div>
    
    <!-- Frontier badge -->
    <FrontierBadge :count="data._hiddenNeighborCount || 0" />

    <!-- Organization details -->
    <div class="org-details">
      <div v-if="orgData.type" class="org-type">
        {{ orgData.type }}
      </div>
      <div v-if="orgData.industry" class="org-industry">
        {{ orgData.industry }}
      </div>
    </div>
    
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
    organization_type?: string
    industry?: string
    sector?: string
    location?: string
    address?: string
  }
}

const props = defineProps<Props>()

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#ff9800' : '#9c27b0',
  borderWidth: props.selected ? '2px' : '1px',
  backgroundColor: props.selected ? 'rgba(255, 152, 0, 0.1)' : 'rgba(156, 39, 176, 0.1)'
}))

const orgData = computed(() => {
  const d = props.data || {}
  return {
    type: d.organization_type || '',
    industry: d.industry || d.sector || '',
    location: d.location || d.address || ''
  }
})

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
.vue-flow__node-organization {
  position: relative;
  border-radius: 6px;
  border: 1px solid #9c27b0;
  background: color-mix(in srgb, var(--gde-node-bg) 85%, #9c27b0);
  padding: 10px;
  min-width: 120px;
  min-height: 80px;
  display: flex;
  flex-direction: column;
  transition: all 0.1s linear;
}

.vue-flow__node-organization.selected {
  border-color: #ff9800;
  border-width: 2px;
  background: rgba(255, 152, 0, 0.1);
}

.org-header {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
}

.org-icon {
  font-size: 18px;
  margin-right: 6px;
  user-select: none;
}

.org-name {
  color: #9c27b0;
  font-size: 13px;
  font-weight: bold;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.org-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.org-type,
.org-industry {
  color: var(--gde-node-text-muted);
  font-size: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.org-type {
  font-weight: 500;
}

.org-industry {
  font-style: italic;
}

.vue-flow__handle {
  width: 8px;
  height: 8px;
  background: var(--gde-handle-bg);
  border: 1px solid var(--gde-handle-border);
}

.vue-flow__handle:hover {
  background: #ff9800;
}

.vue-flow__node-organization.selected .vue-flow__handle {
  background: #ff9800;
}
</style>