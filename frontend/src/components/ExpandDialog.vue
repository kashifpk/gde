<template>
  <Dialog
    :visible="visible"
    @update:visible="$emit('update:visible', $event)"
    :header="`Expand from ${parentNodeLabel}`"
    modal
    :style="{ width: '28rem', maxWidth: '90vw' }"
    :dismissableMask="true"
  >
    <div class="expand-dialog">
      <div class="select-all-row">
        <Checkbox v-model="allSelected" :binary="true" inputId="select-all" @change="toggleAll" />
        <label for="select-all" class="ml-2 font-semibold">Select All ({{ candidates.length }})</label>
      </div>
      <Divider />
      <div class="candidate-list">
        <div v-for="c in candidates" :key="c.id" class="candidate-row">
          <Checkbox v-model="selected" :value="c.id" :inputId="c.id" />
          <label :for="c.id" class="ml-2 candidate-label">
            <span class="candidate-color" :style="{ background: c.typeColor }"></span>
            <span>{{ c.label }}</span>
            <span class="opacity-50 text-sm ml-1">({{ c.type }})</span>
          </label>
        </div>
      </div>
    </div>

    <template #footer>
      <Button label="Cancel" severity="secondary" text @click="$emit('update:visible', false)" />
      <Button
        :label="`Expand ${selected.length} node${selected.length !== 1 ? 's' : ''}`"
        icon="pi pi-plus-circle"
        :disabled="selected.length === 0"
        @click="onExpand"
      />
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'

interface Candidate {
  id: string
  label: string
  type: string
  typeColor: string
}

const props = defineProps<{
  visible: boolean
  parentNodeLabel: string
  candidates: Candidate[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  'expand': [selectedIds: string[]]
}>()

const selected = ref<string[]>([])

const allSelected = computed({
  get: () => selected.value.length === props.candidates.length && props.candidates.length > 0,
  set: () => {} // handled by toggleAll
})

function toggleAll() {
  if (selected.value.length === props.candidates.length) {
    selected.value = []
  } else {
    selected.value = props.candidates.map(c => c.id)
  }
}

function onExpand() {
  emit('expand', [...selected.value])
  emit('update:visible', false)
}

// Reset selection when dialog opens
watch(() => props.visible, (v) => {
  if (v) selected.value = props.candidates.map(c => c.id)
})
</script>

<style scoped>
.expand-dialog {
  max-height: 400px;
  overflow-y: auto;
}

.select-all-row {
  display: flex;
  align-items: center;
  padding: 0.25rem 0;
}

.candidate-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.candidate-row {
  display: flex;
  align-items: center;
}

.candidate-label {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  cursor: pointer;
}

.candidate-color {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 3px;
  flex-shrink: 0;
}
</style>
