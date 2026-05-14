<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Check, ArrowRight, MagicStick } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import api from '@/api/bridge'

const props = defineProps({
  selectedDate: { type: String, default: null }
})

const router = useRouter()
const upcomingData = ref({ overdue: [], no_date: [] })
const dayTodos = ref([])  // 用户在日历选某天时

async function load() {
  upcomingData.value = await api.todoUpcoming(7)
}

async function complete(todo) {
  await api.todoComplete(todo.id)
  ElMessage.success('已完成')
  load()
}

const groupedDays = computed(() => {
  const today = new Date().toISOString().slice(0, 10)
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10)

  const result = []
  // 逾期
  if (upcomingData.value.overdue?.length) {
    result.push({ key: 'overdue', label: '逾期', highlight: 'danger', items: upcomingData.value.overdue })
  }

  // 按日期
  const dates = Object.keys(upcomingData.value)
    .filter(k => k !== 'overdue' && k !== 'no_date')
    .sort()
  for (const d of dates) {
    let label = d
    if (d === today) label = '今天'
    else if (d === tomorrow) label = '明天'
    else {
      const dt = new Date(d)
      label = `${dt.getMonth() + 1}/${dt.getDate()} · 星期${'日一二三四五六'[dt.getDay()]}`
    }
    result.push({ key: d, label, highlight: d === today ? 'today' : null, items: upcomingData.value[d] })
  }

  // 无日期
  if (upcomingData.value.no_date?.length) {
    result.push({ key: 'no_date', label: '未设日期', items: upcomingData.value.no_date.slice(0, 5) })
  }

  return result
})

const sourceLabels = {
  manual: '手动',
  voice: '语音',
  customer_followup: '客户跟进',
  auto_from_project: '项目自动',
  auto_from_retro: '复盘自动'
}

const sourceColors = {
  voice: { bg: '#dbeafe', color: '#1e40af' },
  customer_followup: { bg: '#fef4cc', color: '#92400e' },
  auto_from_project: { bg: '#d1fae5', color: '#065f46' }
}

const priorityColors = {
  urgent: '#ef4444', high: '#f97316',
  medium: '#fcc40e', low: '#10b981'
}

function go(path) { router.push(path) }

defineExpose({ refresh: load })

onMounted(load)
</script>

<template>
  <div class="upcoming-panel">
    <div class="panel-head">
      <div>
        <div class="head-title">未来 7 日待办</div>
        <div class="head-sub">含 AI 自动提取</div>
      </div>
      <button class="head-action" @click="go('/todos')">
        全部 <el-icon><ArrowRight /></el-icon>
      </button>
    </div>

    <div class="day-list">
      <div v-for="g in groupedDays" :key="g.key" class="day-group">
        <div class="day-header" :class="g.highlight">
          <span class="day-label">{{ g.label }}</span>
          <span class="day-count">{{ g.items.length }}</span>
        </div>
        <div class="todo-items">
          <div v-for="t in g.items" :key="t.id" class="todo-card">
            <button class="todo-check" @click="complete(t)">
              <el-icon :size="12"><Check /></el-icon>
            </button>
            <div class="todo-main">
              <div class="todo-title">
                <span class="dot" :style="{ background: priorityColors[t.priority] }"></span>
                {{ t.title }}
              </div>
              <div class="todo-meta">
                <span v-if="t.due_date && g.key !== 'overdue' && g.key !== 'no_date'" class="meta-time">
                  ⏰ {{ t.due_date.slice(11, 16) }}
                </span>
                <span
                  v-if="t.source !== 'manual'"
                  class="meta-source"
                  :style="sourceColors[t.source] || { bg: '#f3f4f6', color: '#6b7280' }"
                >
                  <el-icon v-if="t.source === 'voice'" :size="10"><MagicStick /></el-icon>
                  {{ sourceLabels[t.source] || t.source }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="!groupedDays.length" class="empty">
        <div class="empty-icon">✨</div>
        <div class="empty-text">未来 7 天没有待办</div>
        <div class="empty-hint">点击下方右下角 + 添加，或语音录入</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.upcoming-panel {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 18px 18px 8px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.head-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
}

.head-sub {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.head-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: var(--bg-card-soft);
  border: none;
  padding: 5px 10px;
  border-radius: var(--radius-pill);
  font-size: 11px;
  color: var(--text-secondary);
  cursor: pointer;
}

.day-list {
  flex: 1;
  overflow-y: auto;
}

.day-group {
  margin-bottom: 10px;
}

.day-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 4px;
  margin-bottom: 4px;
}

.day-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.day-header.today .day-label { color: var(--accent-orange); }
.day-header.danger .day-label { color: #ef4444; }

.day-count {
  font-size: 11px;
  color: var(--text-muted);
  background: var(--bg-card-soft);
  padding: 1px 8px;
  border-radius: var(--radius-pill);
}

.todo-items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.todo-card {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 10px;
  background: var(--bg-card-soft);
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  transition: all 0.15s;
}

.todo-card:hover {
  background: white;
  border-color: var(--border-light);
}

.todo-check {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1.5px solid var(--text-muted);
  background: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: transparent;
  transition: all 0.15s;
  flex-shrink: 0;
  margin-top: 1px;
}

.todo-check:hover {
  background: var(--accent-green);
  border-color: var(--accent-green);
  color: white;
}

.todo-main { flex: 1; min-width: 0; }

.todo-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-primary);
  font-weight: 500;
  line-height: 1.4;
}

.todo-title .dot {
  width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0;
}

.todo-meta {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-top: 4px;
  font-size: 11px;
  color: var(--text-muted);
}

.meta-source {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 8px;
  border-radius: var(--radius-pill);
  font-size: 10px;
  font-weight: 600;
}

.empty {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-muted);
}
.empty-icon { font-size: 32px; margin-bottom: 8px; }
.empty-text { font-size: 13px; font-weight: 500; color: var(--text-secondary); }
.empty-hint { font-size: 11px; margin-top: 4px; }
</style>
