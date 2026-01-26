<template>
  <div class="file-menu flex align-items-center gap-2">
    <Button
      icon="pi pi-file"
      text
      size="small"
      v-tooltip.bottom="'New (Ctrl+N)'"
      @click="handleNew"
    />
    <Button
      icon="pi pi-folder-open"
      text
      size="small"
      v-tooltip.bottom="'Open (Ctrl+O)'"
      @click="handleOpen"
    />
    <Button
      icon="pi pi-save"
      text
      size="small"
      :disabled="!store.isDirty"
      v-tooltip.bottom="'Save (Ctrl+S)'"
      @click="handleSave"
    />
    <Button
      icon="pi pi-download"
      text
      size="small"
      v-tooltip.bottom="'Save As (Ctrl+Shift+S)'"
      @click="handleSaveAs"
    />
    <Divider layout="vertical" />
    <span class="file-name text-sm" :class="{ 'text-orange-500': store.isDirty }">
      {{ store.fileName }}{{ store.isDirty ? ' *' : '' }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useAppStore } from '../stores/app'

const store = useAppStore()

const emit = defineEmits<{
  (e: 'fileOpened'): void
  (e: 'newFile'): void
  (e: 'beforeSave'): void
}>()

async function handleNew() {
  if (store.isDirty) {
    if (!confirm('You have unsaved changes. Create a new file anyway?')) {
      return
    }
  }
  store.newFile()
  emit('newFile')
}

async function handleOpen() {
  if (store.isDirty) {
    if (!confirm('You have unsaved changes. Open a different file anyway?')) {
      return
    }
  }
  const file = await store.openFile()
  if (file) {
    emit('fileOpened')
  }
}

async function handleSave() {
  emit('beforeSave')
  await store.saveFile()
}

async function handleSaveAs() {
  emit('beforeSave')
  await store.saveFileAs()
}

// Keyboard shortcuts
function handleKeyDown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
    e.preventDefault()
    handleNew()
  } else if ((e.ctrlKey || e.metaKey) && e.key === 'o') {
    e.preventDefault()
    handleOpen()
  } else if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 's') {
    e.preventDefault()
    handleSaveAs()
  } else if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault()
    handleSave()
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleKeyDown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown)
})
</script>

<style scoped>
.file-name {
  font-family: monospace;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
