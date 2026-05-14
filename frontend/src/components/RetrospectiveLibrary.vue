<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, MagicStick, Star, StarFilled } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const retros = ref([])
const projects = ref([])
const loading = ref(false)
const filterProject = ref(null)

const drawerVisible = ref(false)
const isEdit = ref(false)
const generating = ref(false)
const form = reactive({
  id: null, project_id: null, title: '',
  highlights: '', issues: '', lessons: '',
  reusable_assets: [], overall_rating: null,
  summary: '', author_notes: ''
})

async function load() {
  loading.value = true
  try {
    ;[retros.value, projects.value] = await Promise.all([
      api.retroList(filterProject.value),
      api.projectList({})
    ])
  } finally {
    loading.value = false
  }
}

function projectName(id) {
  return projects.value.find(p => p.id === id)?.name || '未关联项目'
}

function openCreate() {
  isEdit.value = false
  Object.assign(form, {
    id: null, project_id: null, title: '',
    highlights: '', issues: '', lessons: '',
    reusable_assets: [], overall_rating: null,
    summary: '', author_notes: ''
  })
  drawerVisible.value = true
}

function openEdit(r) {
  isEdit.value = true
  Object.assign(form, r)
  drawerVisible.value = true
}

async function save() {
  if (!form.project_id) {
    ElMessage.warning('请选择关联项目')
    return
  }
  const payload = { ...form }
  delete payload.id
  if (isEdit.value) {
    await api.retroUpdate(form.id, payload)
    ElMessage.success('已更新')
  } else {
    await api.retroCreate(payload)
    ElMessage.success('已创建')
  }
  drawerVisible.value = false
  load()
}

async function remove(r) {
  await ElMessageBox.confirm(`删除该条复盘？`, '提示', { type: 'warning' })
  await api.retroDelete(r.id)
  ElMessage.success('已删除')
  load()
}

async function genSummary() {
  if (!form.id) {
    ElMessage.warning('请先保存基础内容，再生成总结')
    return
  }
  generating.value = true
  try {
    const r = await api.retroGenerateSummary(form.id)
    if (r.summary) {
      form.summary = r.summary
      ElMessage.success('AI 总结已生成')
    }
  } finally {
    generating.value = false
  }
}

function addAsset() {
  form.reusable_assets.push({ name: '', type: 'template', url: '' })
}

function removeAsset(idx) {
  form.reusable_assets.splice(idx, 1)
}

const grouped = computed(() => {
  const map = {}
  for (const r of retros.value) {
    const pid = r.project_id
    if (!map[pid]) map[pid] = []
    map[pid].push(r)
  }
  return map
})

onMounted(load)
</script>

<template>
  <div class="retro-lib">
    <div class="lib-top">
      <div>
        <div class="lib-title">项目复盘</div>
        <div class="lib-sub">{{ retros.length }} 条记录 · 沉淀经验</div>
      </div>
      <div class="lib-actions">
        <el-select v-model="filterProject" placeholder="按项目筛选" clearable filterable
          style="width: 240px;" @change="load">
          <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
        </el-select>
        <el-button type="primary" :icon="Plus" @click="openCreate">新建复盘</el-button>
      </div>
    </div>

    <div v-loading="loading" class="retro-timeline">
      <div v-for="r in retros" :key="r.id" class="retro-row">
        <div class="retro-date">
          <div class="date-large">{{ r.created_at?.slice(8, 10) }}</div>
          <div class="date-small">{{ r.created_at?.slice(0, 7) }}</div>
        </div>
        <div class="retro-card">
          <div class="card-head">
            <div>
              <div class="card-title-r">{{ r.title || projectName(r.project_id) + ' 复盘' }}</div>
              <div class="card-sub-r">{{ projectName(r.project_id) }}</div>
            </div>
            <div class="rating-row" v-if="r.overall_rating">
              <span v-for="i in 5" :key="i">
                <el-icon :size="14" :color="i <= r.overall_rating ? '#fcc40e' : '#d4d4d8'">
                  <StarFilled v-if="i <= r.overall_rating" /><Star v-else />
                </el-icon>
              </span>
            </div>
          </div>

          <div v-if="r.summary" class="ai-summary">
            <el-icon :size="13"><MagicStick /></el-icon>
            <span>{{ r.summary }}</span>
          </div>

          <div class="four-grid">
            <div v-if="r.highlights" class="grid-item">
              <div class="grid-label">✨ 亮点</div>
              <div class="grid-content">{{ r.highlights }}</div>
            </div>
            <div v-if="r.issues" class="grid-item">
              <div class="grid-label">⚠️ 问题</div>
              <div class="grid-content">{{ r.issues }}</div>
            </div>
            <div v-if="r.lessons" class="grid-item">
              <div class="grid-label">💡 经验教训</div>
              <div class="grid-content">{{ r.lessons }}</div>
            </div>
            <div v-if="r.reusable_assets?.length" class="grid-item">
              <div class="grid-label">📦 可复用资产</div>
              <div class="grid-content">
                <div v-for="(a, i) in r.reusable_assets" :key="i">· {{ a.name }}</div>
              </div>
            </div>
          </div>

          <div class="card-foot">
            <el-button link type="primary" :icon="Edit" @click="openEdit(r)">编辑</el-button>
            <el-button link type="danger" :icon="Delete" @click="remove(r)">删除</el-button>
          </div>
        </div>
      </div>

      <div v-if="!retros.length" class="empty">
        <div class="empty-icon">🔍</div>
        <div class="empty-text">还没有复盘记录</div>
        <div class="empty-hint">项目完成后及时复盘，沉淀经验和可复用资产</div>
      </div>
    </div>

    <!-- 编辑抽屉 -->
    <el-drawer v-model="drawerVisible" :title="isEdit ? '编辑复盘' : '新建复盘'" size="640px">
      <el-form :model="form" label-width="92px">
        <el-form-item label="关联项目" required>
          <el-select v-model="form.project_id" filterable style="width: 100%;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="留空使用「项目名 复盘」" />
        </el-form-item>
        <el-form-item label="整体评分">
          <el-rate v-model="form.overall_rating" :max="5" />
        </el-form-item>
        <el-form-item label="✨ 亮点">
          <el-input v-model="form.highlights" type="textarea" :rows="3"
            placeholder="做得好的地方，值得保留的实践..." />
        </el-form-item>
        <el-form-item label="⚠️ 问题">
          <el-input v-model="form.issues" type="textarea" :rows="3"
            placeholder="遇到了什么问题，哪里没做好..." />
        </el-form-item>
        <el-form-item label="💡 经验教训">
          <el-input v-model="form.lessons" type="textarea" :rows="3"
            placeholder="下次再做这类项目，会怎么改进..." />
        </el-form-item>
        <el-form-item label="📦 可复用资产">
          <div class="asset-list">
            <div v-for="(a, i) in form.reusable_assets" :key="i" class="asset-row">
              <el-input v-model="a.name" placeholder="名称" style="flex: 1;" />
              <el-select v-model="a.type" style="width: 100px;">
                <el-option label="模板" value="template" />
                <el-option label="代码" value="code" />
                <el-option label="文档" value="doc" />
                <el-option label="链接" value="link" />
                <el-option label="其他" value="other" />
              </el-select>
              <el-input v-model="a.url" placeholder="链接或路径" style="flex: 1;" />
              <el-button link type="danger" :icon="Delete" @click="removeAsset(i)" />
            </div>
            <el-button :icon="Plus" size="small" @click="addAsset">添加资产</el-button>
          </div>
        </el-form-item>
        <el-form-item label="AI 总结">
          <div style="width: 100%;">
            <el-input v-model="form.summary" type="textarea" :rows="4"
              placeholder="基于上方内容由 AI 生成的总结，也可手动编辑" />
            <el-button size="small" :icon="MagicStick" :loading="generating"
              @click="genSummary" style="margin-top: 8px;">
              AI 生成总结
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.author_notes" type="textarea" :rows="2" />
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
.retro-lib { display: flex; flex-direction: column; gap: 16px; }

.lib-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.lib-title { font-size: 18px; font-weight: 700; color: var(--text-primary); }
.lib-sub { font-size: 12px; color: var(--text-muted); margin-top: 4px; }

.lib-actions { display: flex; gap: 8px; align-items: center; }

.retro-timeline { display: flex; flex-direction: column; gap: 16px; }

.retro-row {
  display: flex;
  gap: 16px;
}

.retro-date {
  width: 64px;
  text-align: center;
  flex-shrink: 0;
  padding-top: 16px;
}

.date-large {
  font-size: 22px;
  font-weight: 800;
  color: var(--text-primary);
  background: var(--accent-yellow);
  border-radius: var(--radius-sm);
  padding: 4px 0;
}

.date-small {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
}

.retro-card {
  flex: 1;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 18px 22px;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.card-title-r {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
}

.card-sub-r {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

.ai-summary {
  background: linear-gradient(135deg, #fef3c7 0%, #fef9e7 100%);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  font-size: 13px;
  color: #78350f;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 12px;
}

.four-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.grid-item {
  background: var(--bg-card-soft);
  border-radius: var(--radius-sm);
  padding: 10px 14px;
}

.grid-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.grid-content {
  font-size: 12.5px;
  color: var(--text-primary);
  line-height: 1.6;
}

.card-foot {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-light);
}

.asset-list { display: flex; flex-direction: column; gap: 6px; }
.asset-row { display: flex; gap: 6px; align-items: center; }

.empty {
  text-align: center;
  padding: 80px 20px;
  color: var(--text-muted);
}
.empty-icon { font-size: 40px; margin-bottom: 8px; }
.empty-text { font-size: 14px; font-weight: 500; color: var(--text-secondary); }
.empty-hint { font-size: 12px; margin-top: 4px; }
</style>
