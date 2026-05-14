<script setup>
import { ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const keyword = ref('')

function onSearch() {
  if (!keyword.value.trim()) return
  router.push({ path: '/customers', query: { q: keyword.value } })
}
</script>

<template>
  <div class="global-search-input">
    <el-icon class="prefix"><Search /></el-icon>
    <input
      v-model="keyword"
      type="text"
      placeholder="搜索客户 / 项目 / 待办…"
      @keyup.enter="onSearch"
    />
    <span class="kbd">⌘K</span>
  </div>
</template>

<style scoped>
.global-search-input {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  padding: 0 14px;
  background: var(--bg-card-soft);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-pill);
  width: 320px;
  transition: all 0.15s;
}

.global-search-input:focus-within {
  background: white;
  border-color: var(--text-muted);
}

.global-search-input .prefix {
  color: var(--text-muted);
  font-size: 16px;
}

.global-search-input input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  font-size: 13px;
  font-family: var(--font-sans);
  color: var(--text-primary);
}

.global-search-input input::placeholder { color: var(--text-muted); }

.kbd {
  font-size: 11px;
  color: var(--text-muted);
  font-family: 'SF Mono', monospace;
  padding: 2px 6px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: 4px;
}
</style>
