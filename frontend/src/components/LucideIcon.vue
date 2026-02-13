<script setup lang="ts">
import { computed } from 'vue'
import { icons } from 'lucide-vue-next'

const props = withDefaults(defineProps<{
  name: string
  size?: number
  strokeWidth?: number
  color?: string
}>(), { size: 18, strokeWidth: 2 })

function toPascalCase(str: string): string {
  return str.split('-').map(s => s.charAt(0).toUpperCase() + s.slice(1)).join('')
}

const iconComponent = computed(() => {
  const key = toPascalCase(props.name)
  return (icons as Record<string, any>)[key] || null
})
</script>

<template>
  <component
    v-if="iconComponent"
    :is="iconComponent"
    :size="size"
    :stroke-width="strokeWidth"
    :color="color"
  />
  <i v-else class="pi pi-circle" :style="{ fontSize: size + 'px', color: color }"></i>
</template>
