<template>
  <v-btn
    :icon="themeIcon"
    variant="text"
    size="small"
    @click="toggleTheme"
    :title="themeTooltip"
  />
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useTheme } from 'vuetify'
import { mdiWeatherSunny, mdiMoonWaningCrescent } from '@mdi/js'

const theme = useTheme()
const THEME_STORAGE_KEY = 'gde-theme-preference'

const toggleTheme = () => {
  const newTheme = theme.global.name.value === 'light' ? 'dark' : 'light'
  theme.change(newTheme)
  // Save theme preference to localStorage
  localStorage.setItem(THEME_STORAGE_KEY, newTheme)
}

const loadSavedTheme = () => {
  const savedTheme = localStorage.getItem(THEME_STORAGE_KEY)
  if (savedTheme && (savedTheme === 'light' || savedTheme === 'dark')) {
    theme.change(savedTheme)
  }
}

const themeIcon = computed(() => {
  return theme.global.name.value === 'light' ? mdiWeatherSunny : mdiMoonWaningCrescent
})

const themeTooltip = computed(() => {
  return theme.global.name.value === 'light' ? 'Switch to dark mode' : 'Switch to light mode'
})

onMounted(() => {
  loadSavedTheme()
})
</script>