<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoPlay, VideoPause } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const activeTimer = ref(null)
const todayKpi = ref({
  total_hours: '0.00', total_minutes: 0,
  income: '0.00', expense: '0.00', profit: '0.00', hourly_rate: '0'
})
const projects = ref([])

const startForm = reactive({
  task_type: 'client_work',
  project_id: null,
  notes: ''
})

const elapsedSec = ref(0)
let tickInterval = null

const taskTypes = [
  { value: 'client_work', label: '客户工作' },
  { value: 'internal', label: '内部建设' },
  { value: 'learning', label: '学习成长' },
  { value: 'sales', label: '销售获客' },
  { value: 'admin', label: '行政事务' }
]

async function loadAll() {
  ;[activeTimer.value, todayKpi.value, projects.value] = await Promise.all([
    api.timeGetActive(),
    api.analyticsToday(),
    api.projectList({})
  ])
  if (activeTimer.value) startTick()
}

function startTick() {
  stopTick()
  const update = () => {
    if (!activeTimer.value) return
    elapsedSec.value = Math.floor((Date.now() - new Date(activeTimer.value.start_at)) / 1000)
  }
  update()
  tickInterval = setInterval(update, 1000)
}

function stopTick() {
  if (tickInterval) { clearInterval(tickInterval); tickInterval = null }
  elapsedSec.value = 0
}

async function startTimer() {
  await api.timeStart({ ...startForm })
  ElMessage.success('已开始打卡')
  await loadAll()
}

async function stopTimer() {
  if (!activeTimer.value) return
  await api.timeStop(activeTimer.value.id)
  ElMessage.success('已结束打卡')
  stopTick()
  activeTimer.value = null
  await loadAll()
}

function fmt(sec) {
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  const s = sec % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

// blob 大小（按相对值缩放，最大 280px）
const blobSizes = computed(() => {
  const hours = Number(todayKpi.value.total_hours) || 0
  const income = Number(todayKpi.value.income) || 0
  const expense = Number(todayKpi.value.expense) || 0

  const maxVal = Math.max(hours * 200, income, expense, 1)  // 工时按 200/h 等价
  return {
    hours: 90 + (hours * 200 / maxVal) * 70,   // 90-160
    income: 90 + (income / maxVal) * 130,      // 90-220
    expense: 90 + (expense / maxVal) * 100     // 90-190
  }
})

defineExpose({ refresh: loadAll })
onMounted(loadAll)
onUnmounted(stopTick)
</script>

<template>
  <div class="today-card">
    <div class="card-header">
      <div>
        <div class="card-title">今日打卡</div>
        <div class="card-sub">Let's keep tracking your time</div>
      </div>
    </div>

    <!-- Blob 视觉区 -->
    <div class="blob-stage">
      <!-- 工时（深色） -->
      <div class="blob blob-dark"
        :style="{ width: blobSizes.hours + 'px', height: blobSizes.hours + 'px' }">
        <div class="blob-text">
          <div class="blob-value">{{ todayKpi.total_hours }}</div>
          <div class="blob-unit">小时</div>
        </div>
      </div>

      <!-- 收入（黄） -->
      <div class="blob blob-yellow"
        :style="{ width: blobSizes.income + 'px', height: blobSizes.income + 'px' }">
        <div class="blob-text">
          <div class="blob-value">¥{{ todayKpi.income }}</div>
          <div class="blob-unit">收入</div>
        </div>
      </div>

      <!-- 支出（红） -->
      <div class="blob blob-red"
        :style="{ width: blobSizes.expense + 'px', height: blobSizes.expense + 'px' }">
        <div class="blob-text">
          <div class="blob-value">¥{{ todayKpi.expense }}</div>
          <div class="blob-unit">支出</div>
        </div>
      </div>
    </div>

    <!-- 图例 -->
    <div class="legend">
      <div class="legend-item">
        <span class="legend-line" style="background: #1d2229;"></span>
        <span class="legend-label">工时</span>
      </div>
      <div class="legend-item">
        <span class="legend-line" style="background: #fcc40e;"></span>
        <span class="legend-label">收入</span>
      </div>
      <div class="legend-item">
        <span class="legend-line" style="background: #ef4444;"></span>
        <span class="legend-label">支出</span>
      </div>
      <div class="legend-item" style="margin-left: auto;">
        <span class="legend-label" style="color: #1d2229; font-weight: 700;">
          时薪 ¥{{ todayKpi.hourly_rate }}/h
        </span>
      </div>
    </div>

    <!-- 打卡控件 -->
    <div v-if="!activeTimer" class="timer-controls">
      <el-select v-model="startForm.task_type" size="default" style="width: 130px;">
        <el-option v-for="t in taskTypes" :key="t.value" :label="t.label" :value="t.value" />
      </el-select>
      <el-select v-model="startForm.project_id" placeholder="选项目（可选）" clearable filterable
        size="default" style="flex: 1;">
        <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
      </el-select>
      <button class="start-btn" @click="startTimer">
        <el-icon :size="16"><VideoPlay /></el-icon>
        <span>开始打卡</span>
      </button>
    </div>

    <div v-else class="timer-running">
      <div class="running-time">{{ fmt(elapsedSec) }}</div>
      <div class="running-info">
        <span class="dot"></span>
        进行中：{{ taskTypes.find(t => t.value === activeTimer.task_type)?.label }}
        <span v-if="activeTimer.project_id" style="margin-left: 8px;">
          · {{ projects.find(p => p.id === activeTimer.project_id)?.name }}
        </span>
      </div>
      <button class="stop-btn" @click="stopTimer">
        <el-icon :size="16"><VideoPause /></el-icon>
        <span>结束打卡</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.today-card {
  position: relative;
  background: #d8d2c4;
  border-radius: var(--radius-xl);
  padding: 24px 28px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  height: 100%;
  min-height: 460px;
}

.card-header { margin-bottom: 12px; z-index: 2; }

.card-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}

.card-sub {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

/* Blob 视觉 */
.blob-stage {
  flex: 1;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 180px;
  z-index: 1;
}

.blob {
  position: absolute;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.5s ease;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}

.blob-dark {
  background: radial-gradient(circle at 30% 30%, #2a3038, #1d2229);
  color: white;
  left: 30%;
  top: 50%;
  transform: translate(-50%, -50%);
  z-index: 3;
}

.blob-yellow {
  background: radial-gradient(circle at 30% 30%, #ffe066, #fcc40e);
  filter: blur(0.5px);
  right: 15%;
  top: 30%;
  z-index: 2;
}

.blob-red {
  background: radial-gradient(circle at 30% 30%, #fb923c, #ef4444);
  filter: blur(0.5px);
  left: 45%;
  bottom: 10%;
  z-index: 2;
  opacity: 0.85;
}

.blob-text {
  text-align: center;
  z-index: 4;
}

.blob-value {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.3px;
}

.blob-dark .blob-value { color: white; }
.blob-yellow .blob-value { color: #1d2229; }
.blob-red .blob-value { color: white; }

.blob-unit {
  font-size: 10px;
  opacity: 0.8;
  margin-top: 2px;
}

/* Legend */
.legend {
  display: flex;
  gap: 16px;
  align-items: center;
  margin: 16px 0;
  font-size: 12px;
  color: var(--text-secondary);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend-line {
  display: inline-block;
  width: 18px;
  height: 4px;
  border-radius: 2px;
}

/* Timer controls */
.timer-controls {
  display: flex;
  gap: 8px;
  align-items: center;
  z-index: 2;
}

.start-btn, .stop-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 18px;
  height: 36px;
  border: none;
  border-radius: var(--radius-pill);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
}

.start-btn {
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  box-shadow: 0 4px 12px rgba(252, 196, 14, 0.35);
}

.start-btn:hover {
  background: #ffd633;
  transform: translateY(-1px);
}

.stop-btn {
  background: var(--bg-dark-card);
  color: white;
  margin-left: auto;
}

.stop-btn:hover { background: #2a3038; }

/* Running state */
.timer-running {
  display: flex;
  align-items: center;
  gap: 16px;
  z-index: 2;
}

.running-time {
  font-family: 'SF Mono', Menlo, monospace;
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 1px;
}

.running-info {
  flex: 1;
  font-size: 12px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.running-info .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent-green);
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
</style>
