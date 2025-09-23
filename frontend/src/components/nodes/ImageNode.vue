<template>
  <div 
    class="vue-flow__node-image"
    :class="{ selected: selected }"
    :style="nodeStyle"
  >
    <!-- Image container -->
    <div class="image-container" :style="containerStyle">
      <img 
        :src="data.displayValue"
        :alt="data.label"
        class="node-image"
        @error="onImageError"
        @load="onImageLoad"
      />
      
      <!-- Fallback when image fails to load -->
      <div v-if="imageError" class="image-fallback">
        🖼️
      </div>
    </div>
    
    <!-- Image label -->
    <div class="image-label">{{ data.label }}</div>
    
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
import { computed, ref } from 'vue'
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
const imageError = ref(false)

const nodeStyle = computed(() => ({
  borderColor: props.selected ? '#ff5722' : '#795548',
  borderWidth: props.selected ? '2px' : '1px'
}))

const containerStyle = computed(() => ({
  borderColor: props.selected ? '#ff5722' : '#5d4037'
}))

const onImageError = () => {
  imageError.value = true
}

const onImageLoad = () => {
  imageError.value = false
}

// Define connection handles
const handles = [
  { id: 'top', type: 'target', position: Position.Top },
  { id: 'bottom', type: 'source', position: Position.Bottom },
  { id: 'left', type: 'target', position: Position.Left },
  { id: 'right', type: 'source', position: Position.Right }
]
</script>

<style scoped>
.vue-flow__node-image {
  position: relative;
  border-radius: 8px;
  border: 1px solid #795548;
  background: rgba(121, 85, 72, 0.1);
  padding: 4px;
  width: 80px;
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  transition: all 0.1s linear;
}

.vue-flow__node-image.selected {
  border-color: #ff5722;
  border-width: 2px;
  background: rgba(255, 87, 34, 0.1);
}

.image-container {
  width: 64px;
  height: 48px;
  border-radius: 6px;
  border: 1px solid #5d4037;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #3e2723;
  margin-bottom: 4px;
}

.node-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 4px;
}

.image-fallback {
  font-size: 24px;
  color: #795548;
  user-select: none;
}

.image-label {
  color: #795548;
  font-size: 10px;
  font-weight: 500;
  text-align: center;
  max-width: 76px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.2;
}

.vue-flow__handle {
  width: 8px;
  height: 8px;
  background: #795548;
  border: 1px solid #5d4037;
}

.vue-flow__handle:hover {
  background: #ff5722;
}

.vue-flow__node-image.selected .vue-flow__handle {
  background: #ff5722;
}
</style>