<template>
  <div class="field-manager">
    <!-- Header -->
    <div class="section-header">
      <span class="font-semibold">Field Definitions</span>
      <Button icon="pi pi-plus" text size="small" @click="showNewField = true" v-tooltip="'New field'" />
    </div>

    <!-- Field List -->
    <div v-if="fields.length === 0" class="empty-state">
      <i class="pi pi-list text-3xl mb-3 opacity-40"></i>
      <p class="text-sm opacity-60">No custom fields</p>
      <Button label="Add Field" icon="pi pi-plus" size="small" @click="showNewField = true" />
    </div>

    <div v-else class="field-list">
      <div v-for="field in fields" :key="field.name" class="field-item">
        <div class="field-info">
          <span class="field-name">{{ field.name }}</span>
          <span class="field-type">{{ field.dataType }}</span>
        </div>
        <Button
          icon="pi pi-trash"
          text
          size="small"
          severity="danger"
          class="delete-btn"
          @click="removeField(field.name)"
          v-tooltip="'Delete'"
        />
      </div>
    </div>

    <!-- New Field Dialog -->
    <Dialog v-model:visible="showNewField" header="New Field Definition" modal :style="{ width: '24rem' }">
      <div class="flex flex-column gap-4">
        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Field Name</label>
          <InputText v-model="newField.name" placeholder="e.g. email, phone" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Data Type</label>
          <Select v-model="newField.dataType" :options="dataTypes" optionLabel="label" optionValue="value" class="w-full" />
        </div>

        <div class="flex flex-column gap-2">
          <label class="font-semibold text-sm">Content Type</label>
          <Select v-model="newField.contentType" :options="contentTypes" optionLabel="label" optionValue="value" class="w-full" />
        </div>

        <div class="flex align-items-center gap-2">
          <Checkbox v-model="newField.required" inputId="required" :binary="true" />
          <label for="required" class="text-sm">Required field</label>
        </div>
      </div>

      <template #footer>
        <Button label="Cancel" text @click="showNewField = false" />
        <Button label="Add" icon="pi pi-plus" @click="addField" :disabled="!newField.name" />
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

interface FieldDef {
  name: string
  dataType: string
  contentType: string
  required: boolean
}

const showNewField = ref(false)
const fields = ref<FieldDef[]>([])

const newField = ref({
  name: '',
  dataType: 'text',
  contentType: 'text/plain',
  required: false
})

const dataTypes = [
  { label: 'Text', value: 'text' },
  { label: 'Number', value: 'number' },
  { label: 'Boolean', value: 'boolean' },
  { label: 'Object', value: 'object' },
  { label: 'Array', value: 'array' },
  { label: 'Date', value: 'date' }
]

const contentTypes = [
  { label: 'Plain Text', value: 'text/plain' },
  { label: 'Rich Text', value: 'text/html' },
  { label: 'Email', value: 'text/email' },
  { label: 'URL', value: 'text/url' },
  { label: 'Icon', value: 'image/icon' },
  { label: 'Image', value: 'image/*' },
  { label: 'JSON', value: 'application/json' }
]

function addField() {
  if (!newField.value.name) return

  fields.value.push({ ...newField.value })
  newField.value = { name: '', dataType: 'text', contentType: 'text/plain', required: false }
  showNewField.value = false
}

function removeField(name: string) {
  fields.value = fields.value.filter(f => f.name !== name)
}
</script>

<style scoped>
.field-manager {
  height: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.section-header span:first-child {
  flex: 1;
}

.empty-state {
  text-align: center;
  padding: 2rem 1rem;
}

.field-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.field-item {
  display: flex;
  align-items: center;
  padding: 0.5rem 0.75rem;
  background: var(--p-highlight-background);
  border-radius: 6px;
}

.field-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
}

.field-name {
  font-weight: 500;
}

.field-type {
  font-size: 0.75rem;
  opacity: 0.6;
}

.field-item .delete-btn {
  opacity: 0;
  transition: opacity 0.15s;
}

.field-item:hover .delete-btn {
  opacity: 1;
}

/* Dark mode */
:root.gde-dark .field-item {
  background: #2a2a2a;
}
</style>
