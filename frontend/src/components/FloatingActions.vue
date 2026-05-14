<script setup>
import { ref } from 'vue'
import { Money, Microphone, Plus, Close } from '@element-plus/icons-vue'

const emit = defineEmits(['add-transaction', 'voice', 'quick-add'])
const expanded = ref(false)

const actions = [
  { key: 'tx', label: '记一笔', icon: Money, bg: '#fcc40e', fg: '#1d2229', event: 'add-transaction' },
  { key: 'voice', label: '语音录入', icon: Microphone, bg: '#1d2229', fg: '#ffffff', event: 'voice' },
  { key: 'quick', label: '快添加', icon: Plus, bg: '#ffffff', fg: '#1d2229', event: 'quick-add' },
]

function trigger(action) {
  expanded.value = false
  emit(action.event)
}
</script>

<template>
  <div class="fab-root">
    <transition-group name="fab" tag="div" class="fab-actions">
      <button
        v-for="(a, i) in (expanded ? actions : [])"
        :key="a.key"
        class="fab-item"
        :style="{ background: a.bg, color: a.fg, transitionDelay: (i * 30) + 'ms' }"
        @click="trigger(a)"
      >
        <el-icon :size="16"><component :is="a.icon" /></el-icon>
        <span class="fab-label">{{ a.label }}</span>
      </button>
    </transition-group>

    <button class="fab-main" :class="{ open: expanded }" @click="expanded = !expanded">
      <el-icon :size="22"><Money v-if="!expanded" /><Close v-else /></el-icon>
    </button>
  </div>
</template>

<style scoped>
.fab-root {
  position: fixed;
  right: 32px;
  bottom: 32px;
  z-index: 1500;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.fab-main {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  border: none;
  cursor: pointer;
  box-shadow: 0 8px 24px rgba(252, 196, 14, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.fab-main:hover { transform: scale(1.06); }
.fab-main.open {
  background: var(--bg-dark-card);
  color: white;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
}

.fab-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: flex-end;
}

.fab-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 18px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-light);
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  box-shadow: var(--shadow-floating);
  white-space: nowrap;
  transition: all 0.15s;
  font-family: var(--font-sans);
}

.fab-item:hover { transform: translateX(-4px); }

.fab-enter-active, .fab-leave-active { transition: all 0.2s ease; }
.fab-enter-from { opacity: 0; transform: translateY(16px) scale(0.9); }
.fab-leave-to { opacity: 0; transform: translateY(16px) scale(0.9); }
</style>
