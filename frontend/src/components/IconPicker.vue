<script setup lang="ts">
import { ref, computed } from 'vue'
import { icons } from 'lucide-vue-next'

const props = defineProps<{
  visible: boolean
  selected?: string
}>()

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void
  (e: 'select', iconName: string): void
}>()

function toKebabCase(str: string): string {
  return str.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase()
}

// Build sorted icon name list once
const allIconNames = Object.keys(icons)
  .map(toKebabCase)
  .sort()

const searchQuery = ref('')

const filteredIcons = computed(() => {
  const query = searchQuery.value.toLowerCase().trim()
  return query
    ? allIconNames.filter(name => name.includes(query))
    : allIconNames
})

function toPascalCase(str: string): string {
  return str.split('-').map(s => s.charAt(0).toUpperCase() + s.slice(1)).join('')
}

function getIconComponent(name: string) {
  return (icons as Record<string, any>)[toPascalCase(name)] || null
}

function selectIcon(name: string) {
  emit('select', name)
  emit('update:visible', false)
}

function onHide() {
  emit('update:visible', false)
  searchQuery.value = ''
}
</script>

<template>
  <Dialog
    :visible="visible"
    @update:visible="onHide"
    header="Choose Icon"
    modal
    :style="{ width: '36rem', maxWidth: '95vw' }"
    :contentStyle="{ padding: 0 }"
  >
    <div class="icon-picker">
      <div class="search-bar">
        <IconField class="w-full">
          <InputIcon class="pi pi-search" />
          <InputText
            v-model="searchQuery"
            placeholder="Search icons..."
            class="w-full"
            autofocus
          />
        </IconField>
        <span class="result-count">{{ filteredIcons.length }} of {{ allIconNames.length }}</span>
      </div>

      <div class="icon-grid">
        <div
          v-for="name in filteredIcons"
          :key="name"
          class="icon-cell"
          :class="{ selected: name === selected }"
          @click="selectIcon(name)"
          :title="name"
        >
          <component :is="getIconComponent(name)" :size="22" />
          <span class="icon-name">{{ name }}</span>
        </div>
      </div>

      <div v-if="filteredIcons.length === 0" class="no-results">
        No icons match "{{ searchQuery }}"
      </div>
    </div>
  </Dialog>
</template>

<style scoped>
.icon-picker {
  display: flex;
  flex-direction: column;
}

.search-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--p-content-border-color);
}

.result-count {
  font-size: 0.75rem;
  opacity: 0.6;
  white-space: nowrap;
}

.icon-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
  gap: 2px;
  padding: 0.5rem;
  max-height: 400px;
  overflow-y: auto;
}

.icon-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 0.5rem 0.25rem;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.icon-cell:hover {
  background: var(--p-highlight-background);
}

.icon-cell.selected {
  background: var(--p-primary-color);
  color: white;
}

.icon-name {
  font-size: 0.6rem;
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
  opacity: 0.7;
}

.icon-cell.selected .icon-name {
  opacity: 1;
}

.no-results {
  padding: 2rem;
  text-align: center;
  opacity: 0.6;
}
</style>
