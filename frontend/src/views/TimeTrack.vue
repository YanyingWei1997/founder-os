<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VideoPlay, VideoPause, Plus, Edit, Delete } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const activeTimer = ref(null)
const entries = ref([])
const projects = ref([])
const customers = ref([])
const todaySummary = ref({ total_minutes: 0, ongoing_count: 0 })
const byTaskSummary = ref([])

const tickInterval = ref(null)
const currentElapsed = ref(0)

const taskTypes = [
  { value: 'client_work', label: '客户工作', color: '#67c23a' },
  { value: 'internal', label: '内部建设', color: '#409eff' },
  { value: 'learning', label: '学习成长', color: '#e6a23c' },
  { value: 'sales', label: '销售获客', color: '#f56c6c' },
  { value: 'admin', label: '行政事务', color: '#909399' },
  { value: 'break', label: '休息', color: '#c0c4cc' }
]

const startForm = reactive({
  task_type: 'client_work',
  project_id: null,
  customer_id: null,
  notes: ''
})

const manualDialog = ref(false)
const manualForm = reactive({
  id: null,
  start_at: null,
  end_at: null,
  task_type: 'client_work',
  project_id: null,
  customer_id: null,
  notes: ''
})
const isEditEntry = ref(false)

async function loadAll() {
  ;[activeTimer.value, entries.value, todaySummary.value, byTaskSummary.value, projects.value, customers.value] =
    await Promise.all([
      api.timeGetActive(),
      api.timeList({ limit: 100 }),
      api.timeSummaryToday(),
      api.timeSummaryByTask(),
      api.projectList({}),
      api.customerList({})
    ])
}

function startTick() {
  if (tickInterval.value) clearInterval(tickInterval.value)
  if (!activeTimer.value) return
  const update = () => {
    const start = new Date(activeTimer.value.start_at)
    currentElapsed.value = Math.floor((Date.now() - start.getTime()) / 1000)
  }
  update()
  tickInterval.value = setInterval(update, 1000)
}

function stopTick() {
  if (tickInterval.value) {
    clearInterval(tickInterval.value)
    tickInterval.value = null
  }
}

async function startTimer() {
  await api.timeStart({ ...startForm })
  ElMessage.success('已开始打卡')
  startForm.notes = ''
  await loadAll()
  startTick()
}

async function stopTimer() {
  if (!activeTimer.value) return
  await api.timeStop(activeTimer.value.id)
  ElMessage.success('已结束打卡')
  stopTick()
  currentElapsed.value = 0
  await loadAll()
}

function openManualAdd() {
  isEditEntry.value = false
  Object.assign(manualForm, {
    id: null,
    start_at: new Date().toISOString().slice(0, 16),
    end_at: new Date().toISOString().slice(0, 16),
    task_type: 'client_work',
    project_id: null,
    customer_id: null,
    notes: ''
  })
  manualDialog.value = true
}

function openEditEntry(row) {
  isEditEntry.value = true
  Object.assign(manualForm, {
    id: row.id,
    start_at: row.start_at?.slice(0, 16),
    end_at: row.end_at?.slice(0, 16) || null,
    task_type: row.task_type,
    project_id: row.project_id,
    customer_id: row.customer_id,
    notes: row.notes
  })
  manualDialog.value = true
}

async function saveManual() {
  if (!manualForm.start_at) {
    ElMessage.warning('请填写开始时间')
    return
  }
  const payload = { ...manualForm }
  delete payload.id
  if (isEditEntry.value) {
    await api.timeUpdate(manualForm.id, payload)
    ElMessage.success('已更新')
  } else {
    await api.timeManualAdd(payload)
    ElMessage.success('已补录')
  }
  manualDialog.value = false
  loadAll()
}

async function deleteEntry(row) {
  await ElMessageBox.confirm('确认删除该条工时？', '提示', { type: 'warning' })
  await api.timeDelete(row.id)
  ElMessage.success('已删除')
  loadAll()
}

// === 视图辅助 ===

function formatElapsed(seconds) {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function formatMinutes(minutes) {
  if (!minutes || minutes === 0) return '0 分'
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return `${m} 分`
  if (m === 0) return `${h} 小时`
  return `${h} 小时 ${m} 分`
}

function taskLabel(value) { return taskTypes.find(t => t.value === value)?.label || value }
function taskColor(value) { return taskTypes.find(t => t.value === value)?.color || '#909399' }
function projectName(id) { return projects.value.find(p => p.id === id)?.name || '-' }
function customerName(id) { return customers.value.find(c => c.id === id)?.name || '-' }

const entriesByDay = computed(() => {
  const groups = {}
  for (const e of entries.value) {
    const day = (e.start_at || '').slice(0, 10)
    if (!groups[day]) groups[day] = []
    groups[day].push(e)
  }
  return Object.entries(groups).sort((a, b) => b[0].localeCompare(a[0]))
})

function dayTotal(items) {
  return items.reduce((sum, e) => sum + (e.duration_minutes || 0), 0)
}

onMounted(async () => {
  await loadAll()
  if (activeTimer.value) startTick()
})
onUnmounted(stopTick)
</script>

<template>
  <div>
    <!-- 大型计时器卡片 -->
    <el-card shadow="never" class="timer-card">
      <div v-if="!activeTimer" class="timer-idle">
        <div class="timer-time">00:00:00</div>
        <div class="timer-form">
          <el-select v-model="startForm.task_type" placeholder="任务类型" style="width: 140px;">
            <el-option v-for="t in taskTypes" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
          <el-select v-model="startForm.project_id" placeholder="项目（可选）" clearable filterable style="width: 200px;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
          <el-input v-model="startForm.notes" placeholder="备注（可选）" style="width: 220px;" />
          <el-button type="success" size="large" :icon="VideoPlay" @click="startTimer">开始打卡</el-button>
        </div>
      </div>

      <div v-else class="timer-running">
        <div class="timer-time live">{{ formatElapsed(currentElapsed) }}</div>
        <div class="timer-info">
          <el-tag :color="taskColor(activeTimer.task_type)" style="color: white; border: none;">
            {{ taskLabel(activeTimer.task_type) }}
          </el-tag>
          <span v-if="activeTimer.project_id" style="margin-left: 8px;">
            📁 {{ projectName(activeTimer.project_id) }}
          </span>
          <span v-if="activeTimer.notes" style="margin-left: 8px; color: #909399;">
            📝 {{ activeTimer.notes }}
          </span>
        </div>
        <el-button type="danger" size="large" :icon="VideoPause" @click="stopTimer" style="margin-top: 12px;">
          结束打卡
        </el-button>
      </div>
    </el-card>

    <!-- 今日 + 按类型统计 -->
    <el-row :gutter="16" style="margin-top: 16px;">
      <el-col :span="8">
        <el-card shadow="never">
          <div style="font-size: 12px; color: #909399;">今日工时</div>
          <div style="font-size: 26px; font-weight: 600; color: #303133; margin-top: 6px;">
            {{ formatMinutes(todaySummary.total_minutes) }}
          </div>
          <div v-if="todaySummary.ongoing_count > 0" style="font-size: 12px; color: #f56c6c; margin-top: 4px;">
            🔴 有 {{ todaySummary.ongoing_count }} 个正在进行
          </div>
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card shadow="never">
          <div style="font-size: 12px; color: #909399; margin-bottom: 8px;">累计按类型分布</div>
          <div class="task-bars">
            <div v-for="t in byTaskSummary" :key="t.task_type" class="task-bar-row">
              <span class="task-bar-label">{{ t.label }}</span>
              <div class="task-bar">
                <div class="task-bar-fill"
                  :style="{ width: (t.minutes / Math.max(...byTaskSummary.map(x=>x.minutes), 1) * 100) + '%',
                            background: taskColor(t.task_type) }"></div>
              </div>
              <span class="task-bar-value">{{ formatMinutes(t.minutes) }}</span>
            </div>
            <div v-if="!byTaskSummary.length" style="color: #c0c4cc; font-size: 13px;">暂无数据</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 工时列表（按天分组）-->
    <el-card shadow="never" style="margin-top: 16px;">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>工时记录</span>
          <el-button type="primary" :icon="Plus" size="small" @click="openManualAdd">补录工时</el-button>
        </div>
      </template>

      <div v-for="[day, items] in entriesByDay" :key="day" class="day-group">
        <div class="day-header">
          <strong>{{ day }}</strong>
          <span style="color: #909399; margin-left: 12px;">共 {{ formatMinutes(dayTotal(items)) }}</span>
        </div>
        <el-table :data="items" stripe size="small">
          <el-table-column label="时间" width="180">
            <template #default="{ row }">
              {{ row.start_at?.slice(11, 16) }} - {{ row.end_at ? row.end_at.slice(11, 16) : '进行中' }}
            </template>
          </el-table-column>
          <el-table-column label="时长" width="120">
            <template #default="{ row }">
              <span v-if="row.duration_minutes">{{ formatMinutes(row.duration_minutes) }}</span>
              <el-tag v-else type="danger" size="small">进行中</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="120">
            <template #default="{ row }">
              <el-tag :color="taskColor(row.task_type)" style="color: white; border: none;" size="small">
                {{ taskLabel(row.task_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="项目" width="180">
            <template #default="{ row }">
              <span v-if="row.project_id">{{ projectName(row.project_id) }}</span>
              <span v-else style="color: #ccc;">—</span>
            </template>
          </el-table-column>
          <el-table-column prop="notes" label="备注" min-width="200" />
          <el-table-column label="操作" width="140">
            <template #default="{ row }">
              <el-button link type="primary" :icon="Edit" @click="openEditEntry(row)">编辑</el-button>
              <el-button link type="danger" :icon="Delete" @click="deleteEntry(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="!entriesByDay.length" style="text-align: center; color: #c0c4cc; padding: 40px 0;">
        暂无工时记录
      </div>
    </el-card>

    <!-- 手动补录对话框 -->
    <el-dialog v-model="manualDialog" :title="isEditEntry ? '编辑工时' : '补录工时'" width="500px">
      <el-form :model="manualForm" label-width="100px">
        <el-form-item label="开始时间" required>
          <el-date-picker v-model="manualForm.start_at" type="datetime"
            value-format="YYYY-MM-DDTHH:mm" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker v-model="manualForm.end_at" type="datetime"
            value-format="YYYY-MM-DDTHH:mm" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="manualForm.task_type" style="width: 100%;">
            <el-option v-for="t in taskTypes" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="项目">
          <el-select v-model="manualForm.project_id" clearable filterable style="width: 100%;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="客户">
          <el-select v-model="manualForm.customer_id" clearable filterable style="width: 100%;">
            <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="manualForm.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="manualDialog = false">取消</el-button>
        <el-button type="primary" @click="saveManual">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.timer-card { background: linear-gradient(135deg, #1d2229 0%, #2a3038 100%); border: none; }
.timer-card :deep(.el-card__body) { color: white; padding: 32px; }
.timer-idle, .timer-running { text-align: center; }
.timer-time {
  font-size: 56px; font-weight: 200; color: white; letter-spacing: 4px;
  font-family: 'SF Mono', Menlo, monospace;
  margin-bottom: 20px;
}
.timer-time.live { color: #67c23a; animation: blink 1.5s infinite; }
@keyframes blink { 50% { opacity: 0.7; } }
.timer-form {
  display: flex; gap: 12px; justify-content: center; align-items: center;
  flex-wrap: wrap;
}
.timer-info {
  margin-top: 12px;
  font-size: 14px;
  color: white;
}

.task-bars { display: flex; flex-direction: column; gap: 8px; }
.task-bar-row {
  display: grid; grid-template-columns: 100px 1fr 100px;
  align-items: center; gap: 12px; font-size: 13px;
}
.task-bar-label { color: #606266; }
.task-bar {
  height: 12px; background: #f0f2f5; border-radius: 6px; overflow: hidden;
}
.task-bar-fill {
  height: 100%; border-radius: 6px;
  transition: width 0.3s;
}
.task-bar-value { color: #909399; text-align: right; }

.day-group { margin-bottom: 16px; }
.day-header {
  padding: 8px 0; border-bottom: 1px solid #ebeef5; margin-bottom: 8px;
  font-size: 13px;
}
</style>
