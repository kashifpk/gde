<template>
  <Button
    :icon="themeIcon"
    text
    rounded
    @click="toggleTheme"
    v-tooltip.bottom="themeTooltip"
    class="theme-toggle-btn"
  />
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

const THEME_STORAGE_KEY = 'gde-theme-preference'
const isDark = ref(false)

const toggleTheme = () => {
  isDark.value = !isDark.value
  applyTheme()
  localStorage.setItem(THEME_STORAGE_KEY, isDark.value ? 'dark' : 'light')
}

const applyTheme = () => {
  document.documentElement.classList.toggle('gde-dark', isDark.value)
}

const loadSavedTheme = () => {
  const saved = localStorage.getItem(THEME_STORAGE_KEY)
  isDark.value = saved === 'dark' ||
    (!saved && window.matchMedia('(prefers-color-scheme: dark)').matches)
  applyTheme()
}

const themeIcon = computed(() => {
  return isDark.value ? 'pi pi-sun' : 'pi pi-moon'
})

const themeTooltip = computed(() => {
  return isDark.value ? 'Switch to light mode' : 'Switch to dark mode'
})

// Expose isDark for other components to access theme state
defineExpose({ isDark })

onMounted(() => {
  loadSavedTheme()
})
</script>

<style scoped>
.theme-toggle-btn {
  color: var(--p-text-color);
}
</style>