<template>
  <div v-if="count > 0" class="frontier-badge">+{{ count }}</div>
</template>

<script setup lang="ts">
defineProps<{ count: number }>()
</script>

<style scoped>
.frontier-badge {
  position: absolute;
  top: -8px;
  right: -8px;
  min-width: 20px;
  height: 20px;
  padding: 0 5px;
  border-radius: 10px;
  background: #ef4444;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  line-height: 20px;
  text-align: center;
  pointer-events: none;
  z-index: 10;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}
</style>
