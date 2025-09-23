<template>
  <div 
    class="vue-flow__node-person"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Person icon background circle -->
    <div class="person-circle" :style="circleStyle">
      
      <!-- Profile image if available -->
      <img 
        v-if="data.displayType === 'image' && data.displayValue" 
        :src="data.displayValue"
        class="person-image"
        alt="Person photo"
      />
      
      <!-- Default person icon -->
      <div v-else class="person-icon">
        👤
      </div>
    </div>
    
    <!-- Person name label -->
    <div class="person-label">{{ data.label }}</div>
    
    <!-- Additional info -->
    <div v-if="personData.title" class="person-title">
      {{ personData.title }}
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

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#4caf50' : '#2196f3',
  borderWidth: props.selected ? '2px' : '1px'
}))

const circleStyle = computed(() => ({
  backgroundColor: props.data.color || '#2196f3',
  borderColor: '#1976d2'
}))

const personData = computed(() => {
  const gdeNode = props.data.gdeNode
  return {
    title: gdeNode.title || gdeNode.job_title || gdeNode.position || '',
    organization: gdeNode.organization || gdeNode.company || ''
  }
})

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
  border-radius: 8px;
  border: 1px solid #2196f3;
  background: rgba(33, 150, 243, 0.1);
  padding: 8px;
  min-width: 80px;
  min-height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  transition: all 0.1s linear;
}

.vue-flow__node-person.selected {
  border-color: #4caf50;
  border-width: 2px;
  background: rgba(76, 175, 80, 0.1);
}

.person-circle {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: 2px solid #1976d2;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #2196f3;
  overflow: hidden;
  margin-bottom: 4px;
}

.person-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}

.person-icon {
  font-size: 24px;
  color: white;
  user-select: none;
}

.person-label {
  color: #2196f3;
  font-size: 12px;
  font-weight: bold;
  text-align: center;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-bottom: 2px;
}

.person-title {
  color: #666;
  font-size: 10px;
  text-align: center;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-style: italic;
}

.vue-flow__handle {
  width: 8px;
  height: 8px;
  background: #2196f3;
  border: 1px solid #1976d2;
}

.vue-flow__handle:hover {
  background: #4caf50;
}
</style>