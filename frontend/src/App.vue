<template>
  <div class="gde-app">
    <router-view />
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useAppStore } from './stores/app'

const appStore = useAppStore()

onMounted(() => {
  // Initialize app
})
</script>

<style>
/* Override PrimeVue font */
:root {
  --p-font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
}

/* Base application styles */
.gde-app {
  min-height: 100vh;
  background-color: var(--p-content-background);
  color: var(--p-text-color);
}

/* Global scrollbar styling */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: var(--p-content-background);
}

::-webkit-scrollbar-thumb {
  background: var(--p-text-muted-color);
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--p-text-color);
}

/* Global typography */
body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  margin: 0;
  padding: 0;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Utility for text truncation */
.text-truncate {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Dark mode overrides */
:root.gde-dark body,
:root.gde-dark .gde-app {
  background-color: #1f1f1f;
  color: rgba(255, 255, 255, 0.87);
}

:root.gde-dark ::-webkit-scrollbar-track {
  background: #1f1f1f;
}

:root.gde-dark ::-webkit-scrollbar-thumb {
  background: #555;
}

:root.gde-dark ::-webkit-scrollbar-thumb:hover {
  background: #777;
}
</style>