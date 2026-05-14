<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ArrowLeftBold, ArrowRightBold } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const emit = defineEmits(['select-day'])

const today = new Date()
const cursorYear = ref(today.getFullYear())
const cursorMonth = ref(today.getMonth() + 1)  // 1-12
const selectedDay = ref(today.toISOString().slice(0, 10))

const calendarData = ref({})  // { 'YYYY-MM-DD': [todos] }

async function load() {
  calendarData.value = await api.todoCalendar(cursorYear.value, cursorMonth.value)
}

watch([cursorYear, cursorMonth], load)
onMounted(load)

const weekdays = ['一', '二', '三', '四', '五', '六', '日']

// 生成月历 6x7 网格
const cells = computed(() => {
  const y = cursorYear.value
  const m = cursorMonth.value
  const firstDay = new Date(y, m - 1, 1)
  // 周一为起始（getDay 周日=0，要转换）
  let firstWeekday = firstDay.getDay() - 1
  if (firstWeekday < 0) firstWeekday = 6  // 周日 → 6
  const daysInMonth = new Date(y, m, 0).getDate()

  const result = []
  // 前导空白
  for (let i = 0; i < firstWeekday; i++) {
    result.push({ empty: true })
  }
  // 实际日期
  for (let d = 1; d <= daysInMonth; d++) {
    const dateStr = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
    const todos = calendarData.value[dateStr] || []
    result.push({
      day: d,
      date: dateStr,
      isToday: dateStr === today.toISOString().slice(0, 10),
      isSelected: dateStr === selectedDay.value,
      hasOverdue: todos.some(t =>
        (t.status === 'pending' || t.status === 'in_progress') &&
        new Date(t.due_date) < new Date()
      ),
      hasTodos: todos.length > 0,
      todoCount: todos.length
    })
  }
  // 补足到 6 行（最多 42 格）
  while (result.length % 7 !== 0) result.push({ empty: true })
  return result
})

const monthLabel = computed(() => `${cursorYear.value} 年 ${cursorMonth.value} 月`)

function prevMonth() {
  if (cursorMonth.value === 1) {
    cursorMonth.value = 12
    cursorYear.value--
  } else {
    cursorMonth.value--
  }
}

function nextMonth() {
  if (cursorMonth.value === 12) {
    cursorMonth.value = 1
    cursorYear.value++
  } else {
    cursorMonth.value++
  }
}

function goToday() {
  cursorYear.value = today.getFullYear()
  cursorMonth.value = today.getMonth() + 1
  selectedDay.value = today.toISOString().slice(0, 10)
  emit('select-day', { date: selectedDay.value, todos: calendarData.value[selectedDay.value] || [] })
}

function selectCell(cell) {
  if (cell.empty) return
  selectedDay.value = cell.date
  emit('select-day', { date: cell.date, todos: calendarData.value[cell.date] || [] })
}

defineExpose({ refresh: load })
</script>

<template>
  <div class="mini-calendar">
    <div class="cal-header">
      <div class="cal-title">{{ monthLabel }}</div>
      <div class="cal-nav">
        <button @click="prevMonth" class="nav-btn">
          <el-icon><ArrowLeftBold /></el-icon>
        </button>
        <button @click="goToday" class="today-btn">今天</button>
        <button @click="nextMonth" class="nav-btn">
          <el-icon><ArrowRightBold /></el-icon>
        </button>
      </div>
    </div>

    <div class="cal-weekdays">
      <span v-for="w in weekdays" :key="w">{{ w }}</span>
    </div>

    <div class="cal-grid">
      <button
        v-for="(cell, i) in cells"
        :key="i"
        class="cal-cell"
        :class="{
          empty: cell.empty,
          today: cell.isToday,
          selected: cell.isSelected,
          'has-todos': cell.hasTodos,
          overdue: cell.hasOverdue
        }"
        :disabled="cell.empty"
        @click="selectCell(cell)"
      >
        <span v-if="!cell.empty" class="cal-day">{{ cell.day }}</span>
        <span v-if="cell.hasTodos && !cell.isSelected && !cell.isToday" class="cal-dot"></span>
      </button>
    </div>

    <div class="cal-legend">
      <span class="legend-item"><span class="legend-dot today"></span>今日</span>
      <span class="legend-item"><span class="legend-dot has-todos"></span>有待办</span>
      <span class="legend-item"><span class="legend-dot overdue"></span>逾期</span>
    </div>
  </div>
</template>

<style scoped>
.mini-calendar {
  background: var(--bg-dark-card);
  color: white;
  border-radius: var(--radius-lg);
  padding: 18px 14px 14px;
  height: 100%;
  display: flex;
  flex-direction: column;
  container-type: inline-size;
}

.cal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.cal-title {
  font-size: 15px;
  font-weight: 700;
  color: white;
}

.cal-nav {
  display: flex;
  gap: 4px;
  align-items: center;
}

.nav-btn, .today-btn {
  background: rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.7);
  border: none;
  cursor: pointer;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-btn { width: 26px; height: 26px; }
.today-btn { padding: 0 10px; height: 26px; font-size: 11px; }

.nav-btn:hover, .today-btn:hover {
  background: rgba(255, 255, 255, 0.15);
  color: white;
}

.cal-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  margin-bottom: 4px;
}

.cal-weekdays span {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.4);
  text-align: center;
  padding: 4px 0;
}

.cal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 1px;
  flex: 1;
}

.cal-cell {
  position: relative;
  aspect-ratio: 1;
  border: none;
  background: transparent;
  color: rgba(255, 255, 255, 0.85);
  border-radius: 50%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11.5px;
  font-weight: 500;
  transition: all 0.15s;
  padding: 0;
  min-width: 0;
}

/* 容器宽时放大字体 */
@container (min-width: 340px) {
  .cal-cell { font-size: 13px; }
  .cal-weekdays span { font-size: 11px; }
}

.cal-cell:hover:not(.empty):not(:disabled) {
  background: rgba(255, 255, 255, 0.08);
}

.cal-cell.empty {
  visibility: hidden;
}

.cal-cell.today {
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  font-weight: 700;
}

.cal-cell.selected:not(.today) {
  background: rgba(255, 255, 255, 0.18);
  color: white;
  font-weight: 700;
}

.cal-cell.overdue:not(.today):not(.selected) {
  color: #fca5a5;
}

.cal-dot {
  position: absolute;
  bottom: 4px;
  left: 50%;
  transform: translateX(-50%);
  width: 4px;
  height: 4px;
  background: var(--accent-yellow);
  border-radius: 50%;
}

.cal-cell.overdue .cal-dot { background: #ef4444; }

.cal-legend {
  display: flex;
  gap: 12px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}
.legend-dot.today { background: var(--accent-yellow); }
.legend-dot.has-todos { background: rgba(255, 255, 255, 0.6); }
.legend-dot.overdue { background: #ef4444; }
</style>
