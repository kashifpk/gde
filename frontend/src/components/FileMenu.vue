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
    <input
      v-if="editingName"
      ref="nameInputRef"
      v-model="editNameValue"
      class="file-name-input text-sm"
      @keydown.enter="commitName"
      @keydown.escape="cancelName"
      @blur="commitName"
    />
    <span
      v-else
      class="file-name text-sm"
      :class="{ 'text-orange-500': store.isDirty }"
      @dblclick="startEditName"
      v-tooltip.bottom="'Double-click to rename'"
    >
      {{ store.fileName }}{{ store.isDirty ? ' *' : '' }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted } from 'vue'
import { useAppStore } from '../stores/app'

const store = useAppStore()

// Inline name editing
const editingName = ref(false)
const editNameValue = ref('')
const nameInputRef = ref<HTMLInputElement | null>(null)

function startEditName() {
  editNameValue.value = store.fileName
  editingName.value = true
  nextTick(() => {
    nameInputRef.value?.select()
  })
}

function commitName() {
  if (!editingName.value) return
  const trimmed = editNameValue.value.trim()
  if (trimmed && trimmed !== store.fileName) {
    store.setFileName(trimmed)
  }
  editingName.value = false
}

function cancelName() {
  editingName.value = false
}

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
  cursor: default;
}

.file-name-input {
  font-family: monospace;
  font-size: inherit;
  max-width: 200px;
  padding: 0.1rem 0.3rem;
  border: 1px solid var(--p-primary-color);
  border-radius: 4px;
  outline: none;
  background: var(--p-content-background);
  color: var(--p-text-color);
}
</style>
