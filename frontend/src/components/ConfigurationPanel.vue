<style scoped>
.floating-tabs {
  position: fixed;
  right: 10px;
  top: 13em;
  transform: translateY(-50%);
  z-index: 1001;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tab-button {
  writing-mode: vertical-rl;
  text-orientation: mixed;
  min-width: 40px !important;
  width: 40px !important;
  height: 150px !important;
  border-radius: 14px 0 0 14px !important;
  font-size: 11px !important;
  line-height: 1.0 !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
}

.tab-button :deep(.v-btn__content) {
  height: 100% !important;
  width: 100% !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  box-sizing: border-box !important;
}

.slide-panel {
  position: fixed;
  right: 0;
  top: 64px; /* App bar height */
  bottom: 32px; /* Status bar height */
  width: 400px;
  z-index: 1000;
  transform: translateX(100%);
  transition: transform 0.3s ease;
}

.slide-panel.open {
  transform: translateX(0);
}

.panel-content {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.panel-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}
</style>

<template>
  <!-- Floating tab buttons on right edge -->
  <div class="floating-tabs">
    <v-btn
      class="tab-button"
      :color="isPanelOpen && activePanel === 'Field Manager' ? 'primary' : 'surface'"
      :variant="isPanelOpen && activePanel === 'Field Manager' ? 'flat' : 'elevated'"
      @click="togglePanel('Field Manager')"
      elevation="2"
    >
      Field Manager
    </v-btn>
    <v-btn
      class="tab-button"
      :color="isPanelOpen && activePanel === 'Node Manager' ? 'primary' : 'surface'"
      :variant="isPanelOpen && activePanel === 'Node Manager' ? 'flat' : 'elevated'"
      @click="togglePanel('Node Manager')"
      elevation="2"
    >
      Node Manager
    </v-btn>
  </div>

  <!-- Slide-out panel -->
  <v-card
    v-if="isPanelOpen"
    class="slide-panel"
    :class="{ open: isPanelOpen }"
    elevation="8"
  >
    <div class="panel-content">
      <v-card-title class="d-flex align-center pa-4">
        <span>{{ activePanel }}</span>
        <v-spacer />
      </v-card-title>

      <v-divider />

      <div class="panel-body">
        <NodeTypeManager v-if="activePanel === 'Node Manager'" />
        <FieldManager v-if="activePanel === 'Field Manager'" />
      </div>
    </div>
  </v-card>
</template>

<script setup>

import { onMounted, computed, ref, reactive, watch, nextTick} from "vue"
import {mdiClose} from "@mdi/js"
import NodeTypeManager from "./NodeTypeManager.vue"
import FieldManager from "./FieldManager.vue"

// const props = defineProps({
//   modelValue: {
//     type: Object
//   },
//   mode: {
//     type: String,
//     required: true,
//   },
//   nodeType: {
//     type: String,
//     required: true
//   }
// })

// const emit = defineEmits(['update:modelValue', 'cancel', 'save'])

const isPanelOpen = ref(false)
const activePanel = ref("")

onMounted(async () => {
  // if(props.mode == 'new') {
  //   await nextTick()
  //   // console.log(nodeKeyTextBox.value)
  //   nodeKeyTextBox.value.inputRef.focus()
  // }

  // extraInfo.value = JSON.stringify(props.modelValue.extraInfo, null, 2)
})

const togglePanel = (panelName) => {
  if (isPanelOpen.value && activePanel.value === panelName) {
    // If same panel is already open, close it
    isPanelOpen.value = false
  } else {
    // Open the new panel or switch to it
    isPanelOpen.value = true
    activePanel.value = panelName
  }
}

const collapsePanel = () => {
  isPanelOpen.value = false
}

const save = () => {
  // console.log(extraInfo.value)
  // if (extraInfo.value) {
  //   props.modelValue.extraInfo = JSON.parse(extraInfo.value)
  // }
  // emit('update:modelValue', props.modelValue)
  // emit('save')
}


</script>



