<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, MoreFilled } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const router = useRouter()
const projects = ref([])
const customers = ref([])

// 项目类型颜色（兜底）。具体类型由用户在「设置 → 业务分类」自定义
const projectTypes = ref([])
const fallbackColor = { bg: '#f3f4f6', color: '#6b7280' }

async function load() {
  ;[projects.value, customers.value, projectTypes.value] = await Promise.all([
    api.projectList({ status: 'active' }),
    api.customerList({}),
    api.projectTypeList()
  ])
}

function typeColor(label) {
  if (!label) return fallbackColor
  const t = projectTypes.value.find(x => x.label === label)
  const c = t?.color || '#6b7280'
  return { bg: c + '20', color: c }
}

function typeLabel(label) {
  if (!label) return ''
  const t = projectTypes.value.find(x => x.label === label)
  return t?.label || label
}

const list = computed(() => projects.value.slice(0, 5))

function customerName(id) {
  return customers.value.find(c => c.id === id)?.name || '内部'
}

function go(p) {
  router.push('/projects')
}

function initialOf(name) {
  if (!name) return '?'
  // 取第一个汉字或字母
  return name.slice(0, 1).toUpperCase()
}

onMounted(load)
defineExpose({ refresh: load })
</script>

<template>
  <div class="habits-card">
    <div class="card-head">
      <div class="card-title">进行中项目</div>
      <button class="add-btn" @click="router.push('/projects')">
        添加 <el-icon><Plus /></el-icon>
      </button>
    </div>

    <div v-if="list.length" class="list">
      <div v-for="p in list" :key="p.id" class="item" @click="go(p)">
        <div class="avatar" :style="{ background: typeColor(p.project_type).bg,
          color: typeColor(p.project_type).color }">
          {{ initialOf(customerName(p.customer_id)) }}
        </div>
        <div class="info">
          <div class="name">{{ p.name }}</div>
          <div class="meta">
            <span v-if="p.project_type" class="type-pill"
              :style="{ background: typeColor(p.project_type).bg,
                        color: typeColor(p.project_type).color }">
              {{ typeLabel(p.project_type) }}
            </span>
            <span class="customer">{{ customerName(p.customer_id) }}</span>
          </div>
        </div>
        <div class="progress-section">
          <div class="progress-label">进度</div>
          <div class="bar-stack">
            <span v-for="i in 10" :key="i" class="bar"
              :class="{ filled: (p.progress_percent || 0) / 10 >= i }"></span>
          </div>
          <div class="percent">{{ p.progress_percent || 0 }}%</div>
        </div>
        <button class="more-btn">
          <el-icon><MoreFilled /></el-icon>
        </button>
      </div>
    </div>

    <div v-else class="empty">
      <div class="empty-icon">📂</div>
      <div class="empty-text">还没有进行中的项目</div>
      <div class="empty-hint">点上方"添加"创建第一个项目</div>
    </div>
  </div>
</template>

<style scoped>
.habits-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px 24px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.card-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
}

.add-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 12px;
  height: 28px;
  border-radius: var(--radius-pill);
  background: var(--bg-dark-card);
  color: white;
  border: none;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
}

.add-btn:hover { background: #2a3038; }

.list { display: flex; flex-direction: column; gap: 6px; }

.item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 4px;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
  transition: all 0.15s;
}

.item:last-child { border-bottom: none; }
.item:hover { background: var(--bg-card-soft); padding-left: 8px; padding-right: 8px; }

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 16px;
  flex-shrink: 0;
}

.info { flex: 1; min-width: 0; }

.name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.meta {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-top: 4px;
  font-size: 11px;
}

.type-pill {
  padding: 1px 8px;
  border-radius: var(--radius-pill);
  font-weight: 600;
}

.customer { color: var(--text-muted); }

.progress-section {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.progress-label { font-size: 11px; color: var(--text-muted); white-space: nowrap; }

.bar-stack {
  display: flex;
  gap: 2px;
}

.bar {
  width: 6px;
  height: 16px;
  background: var(--border-light);
  border-radius: 2px;
  transition: background 0.2s;
}

.bar.filled {
  background: linear-gradient(180deg, #fcc40e 0%, #f97316 100%);
}

.percent {
  font-size: 12px;
  font-weight: 700;
  color: var(--text-primary);
  min-width: 36px;
  text-align: right;
}

.more-btn {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-muted);
}
.more-btn:hover { background: var(--bg-card-soft); color: var(--text-primary); }

.empty {
  flex: 1;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}

.empty-icon { font-size: 36px; margin-bottom: 8px; }
.empty-text { font-size: 13px; font-weight: 500; color: var(--text-secondary); }
.empty-hint { font-size: 11px; margin-top: 2px; }
</style>
