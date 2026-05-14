<script setup>
import { onMounted, reactive, ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/bridge'

const todos = ref([])
const projects = ref([])
const loading = ref(false)
const drawerVisible = ref(false)
const isEdit = ref(false)

const form = reactive({
  id: null,
  title: '',
  description: '',
  status: 'pending',
  priority: 'medium',
  energy_level: null,
  context: '',
  start_at: null,
  due_date: null,
  reminder_at: null,
  estimated_minutes: null,
  project_id: null
})

const statuses = [
  { value: 'pending', label: '未开始', type: 'info' },
  { value: 'in_progress', label: '进行中', type: 'primary' },
  { value: 'done', label: '已完成', type: 'success' },
  { value: 'deferred', label: '已推迟', type: 'warning' },
  { value: 'canceled', label: '已取消', type: 'danger' }
]

const grouped = computed(() => {
  const groups = { pending: [], in_progress: [], done: [], deferred: [] }
  for (const t of todos.value) {
    if (groups[t.status]) groups[t.status].push(t)
  }
  return groups
})

async function load() {
  loading.value = true
  try {
    todos.value = await api.todoList({})
  } finally {
    loading.value = false
  }
}

async function loadProjects() {
  projects.value = await api.projectList({})
}

function openCreate() {
  isEdit.value = false
  Object.assign(form, { id: null, title: '', description: '', status: 'pending',
    priority: 'medium', energy_level: null, context: '', start_at: null, due_date: null,
    reminder_at: null, estimated_minutes: null, project_id: null })
  drawerVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  Object.assign(form, row)
  drawerVisible.value = true
}

async function save() {
  if (!form.title) {
    ElMessage.warning('请填写标题')
    return
  }
  const payload = { ...form }
  delete payload.id
  if (isEdit.value) {
    await api.todoUpdate(form.id, payload)
    ElMessage.success('已更新')
  } else {
    await api.todoCreate(payload)
    ElMessage.success('已创建')
  }
  drawerVisible.value = false
  load()
}

async function complete(row) {
  await api.todoComplete(row.id)
  load()
}

async function del(row) {
  await api.todoDelete(row.id)
  ElMessage.success('已删除')
  load()
}

const priorityColor = { low: '', medium: 'info', high: 'warning', urgent: 'danger' }

onMounted(() => { load(); loadProjects() })
</script>

<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openCreate"><el-icon><Plus /></el-icon>新建待办</el-button>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-row :gutter="16" v-loading="loading">
      <el-col :span="6" v-for="s in statuses.filter(s => s.value !== 'canceled')" :key="s.value">
        <el-card shadow="never">
          <template #header>
            <el-tag :type="s.type">{{ s.label }}</el-tag>
            <span style="margin-left: 8px; color: #909399;">{{ grouped[s.value]?.length || 0 }}</span>
          </template>
          <div v-for="t in grouped[s.value]" :key="t.id" class="todo-card">
            <div class="todo-title">
              <el-tag :type="priorityColor[t.priority]" size="small" style="margin-right: 6px;">{{ t.priority }}</el-tag>
              {{ t.title }}
            </div>
            <div v-if="t.due_date" class="todo-meta">
              📅 {{ t.due_date?.slice(0, 16).replace('T', ' ') }}
            </div>
            <div v-if="t.energy_level" class="todo-meta">⚡ {{ t.energy_level }}</div>
            <div class="todo-actions">
              <el-button size="small" link type="primary" @click="openEdit(t)">编辑</el-button>
              <el-button v-if="t.status !== 'done'" size="small" link type="success" @click="complete(t)">完成</el-button>
              <el-button size="small" link type="danger" @click="del(t)">删除</el-button>
            </div>
          </div>
          <div v-if="!grouped[s.value]?.length" class="empty">暂无</div>
        </el-card>
      </el-col>
    </el-row>

    <el-drawer v-model="drawerVisible" :title="isEdit ? '编辑待办' : '新建待办'" size="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-radio-group v-model="form.priority">
            <el-radio-button value="low">低</el-radio-button>
            <el-radio-button value="medium">中</el-radio-button>
            <el-radio-button value="high">高</el-radio-button>
            <el-radio-button value="urgent">紧急</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%;">
            <el-option v-for="s in statuses" :key="s.value" :label="s.label" :value="s.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="精力等级">
          <el-radio-group v-model="form.energy_level">
            <el-radio-button value="deep">深度</el-radio-button>
            <el-radio-button value="shallow">浅度</el-radio-button>
            <el-radio-button value="routine">杂事</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="GTD 标签">
          <el-input v-model="form.context" placeholder="@home / @computer / @phone / @errands" />
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker v-model="form.start_at" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker v-model="form.due_date" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="提醒时间">
          <el-date-picker v-model="form.reminder_at" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="预估分钟">
          <el-input-number v-model="form.estimated_minutes" :min="0" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="关联项目">
          <el-select v-model="form.project_id" clearable filterable style="width: 100%;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.todo-card {
  padding: 12px;
  background: #fafafa;
  border-radius: 4px;
  margin-bottom: 8px;
  border-left: 3px solid #409eff;
}
.todo-title { font-weight: 500; margin-bottom: 6px; }
.todo-meta { font-size: 12px; color: #909399; margin-bottom: 4px; }
.todo-actions { margin-top: 6px; }
.empty { color: #c0c4cc; text-align: center; padding: 20px 0; font-size: 13px; }
</style>
