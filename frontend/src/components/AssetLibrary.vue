<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Search, Star, StarFilled, Edit, Delete,
  Link, CopyDocument, View
} from '@element-plus/icons-vue'
import api from '@/api/bridge'

const assets = ref([])
const categories = ref([])
const loading = ref(false)
const filters = reactive({ type: 'link', category: null, favorite_only: false, search: '' })

const editorVisible = ref(false)
const isEdit = ref(false)
const form = reactive({
  id: null, type: 'link', title: '', description: '',
  url: '', content: '', category: 'other',
  icon: '📌', tags: []
})

const viewVisible = ref(false)
const viewing = ref(null)

const types = [
  { value: 'link', label: '🔗 网址', icon: '🔗' },
  { value: 'skill', label: '🛠 Skill', icon: '🛠' },
  { value: 'snippet', label: '📋 片段', icon: '📋' }
]

async function load() {
  loading.value = true
  try {
    const payload = { type_: filters.type, search: filters.search || undefined }
    if (filters.category) payload.category = filters.category
    if (filters.favorite_only) payload.favorite_only = true
    ;[assets.value, categories.value] = await Promise.all([
      api.assetList(payload),
      api.assetCategories()
    ])
  } finally {
    loading.value = false
  }
}

function catMeta(key) {
  return categories.value.find(c => c.key === key) || { label: key, icon: '📌', color: '#6b7280' }
}

function openCreate(type) {
  isEdit.value = false
  Object.assign(form, {
    id: null, type: type || filters.type, title: '', description: '',
    url: '', content: '', category: 'other', icon: '', tags: []
  })
  editorVisible.value = true
}

function openEdit(a) {
  isEdit.value = true
  Object.assign(form, a)
  editorVisible.value = true
}

function viewItem(a) {
  viewing.value = a
  viewVisible.value = true
}

async function save() {
  if (!form.title) { ElMessage.warning('请填写标题'); return }
  if (form.type === 'link' && !form.url) { ElMessage.warning('请填写网址'); return }
  if (form.type !== 'link' && !form.content) { ElMessage.warning('请填写内容'); return }
  const payload = { ...form }
  delete payload.id
  if (isEdit.value) {
    await api.assetUpdate(form.id, payload)
  } else {
    await api.assetCreate(payload)
  }
  ElMessage.success('已保存')
  editorVisible.value = false
  load()
}

async function remove(a) {
  await ElMessageBox.confirm(`删除「${a.title}」？`, '提示', { type: 'warning' })
  await api.assetDelete(a.id)
  ElMessage.success('已删除')
  load()
}

async function toggleFav(a) {
  await api.assetToggleFavorite(a.id)
  load()
}

async function openLink(a) {
  await api.assetTouch(a.id)
  await api.assetOpenUrl(a.url)
  load()
}

async function copyContent(a) {
  await navigator.clipboard.writeText(a.content || '')
  await api.assetTouch(a.id)
  ElMessage.success('已复制')
  load()
}

const categoryCountMap = computed(() => {
  const m = {}
  for (const a of assets.value) m[a.category] = (m[a.category] || 0) + 1
  return m
})

onMounted(load)
</script>

<template>
  <div class="asset-lib">
    <!-- 顶栏 -->
    <div class="lib-top">
      <div>
        <div class="lib-title">工具与资源</div>
        <div class="lib-sub">{{ assets.length }} 条 · 收藏的网址、工作流、片段</div>
      </div>
      <div class="lib-actions">
        <el-input v-model="filters.search" placeholder="搜索"
          :prefix-icon="Search" clearable style="width: 240px;"
          @keyup.enter="load" @clear="load" />
        <el-button :type="filters.favorite_only ? 'warning' : ''"
          @click="filters.favorite_only = !filters.favorite_only; load()">
          <el-icon><StarFilled /></el-icon>
          收藏
        </el-button>
        <el-button type="primary" :icon="Plus" @click="openCreate(filters.type)">添加</el-button>
      </div>
    </div>

    <!-- 类型 Tab -->
    <div class="type-tabs">
      <button v-for="t in types" :key="t.value"
        class="type-tab"
        :class="{ active: filters.type === t.value }"
        @click="filters.type = t.value; filters.category = null; load()">
        {{ t.label }}
      </button>
    </div>

    <!-- 分类胶囊 -->
    <div class="cat-tabs">
      <button class="cat-pill" :class="{ active: filters.category === null }"
        @click="filters.category = null; load()">
        全部 <span class="cnt">{{ assets.length }}</span>
      </button>
      <button v-for="c in categories" :key="c.key"
        class="cat-pill"
        :class="{ active: filters.category === c.key }"
        :style="filters.category === c.key ? { background: c.color, color: 'white' } : {}"
        @click="filters.category = c.key; load()">
        <span>{{ c.icon }}</span>
        {{ c.label }}
        <span class="cnt">{{ categoryCountMap[c.key] || 0 }}</span>
      </button>
    </div>

    <!-- 卡片网格 -->
    <div v-loading="loading" class="asset-grid">
      <!-- LINK 卡片 -->
      <div v-if="filters.type === 'link'" v-for="a in assets" :key="a.id"
        class="link-card" @click="openLink(a)">
        <div class="link-icon" :style="{ background: catMeta(a.category).color + '20', color: catMeta(a.category).color }">
          {{ a.icon || '🔗' }}
        </div>
        <div class="link-info">
          <div class="link-title">
            {{ a.title }}
            <el-icon v-if="a.is_favorite" :size="12" color="#fcc40e"><StarFilled /></el-icon>
          </div>
          <div class="link-url">{{ a.url }}</div>
          <div v-if="a.description" class="link-desc">{{ a.description }}</div>
        </div>
        <div class="link-actions" @click.stop>
          <button class="mini-btn" @click="toggleFav(a)" :title="a.is_favorite ? '取消收藏' : '收藏'">
            <el-icon :size="13" :color="a.is_favorite ? '#fcc40e' : ''">
              <StarFilled v-if="a.is_favorite" /><Star v-else />
            </el-icon>
          </button>
          <button class="mini-btn" @click="openEdit(a)" title="编辑">
            <el-icon :size="13"><Edit /></el-icon>
          </button>
          <button class="mini-btn danger" @click="remove(a)" title="删除">
            <el-icon :size="13"><Delete /></el-icon>
          </button>
        </div>
      </div>

      <!-- SKILL / SNIPPET 卡片 -->
      <div v-if="filters.type !== 'link'" v-for="a in assets" :key="a.id"
        class="skill-card">
        <div class="card-top">
          <span class="cat-tag" :style="{ background: catMeta(a.category).color + '20', color: catMeta(a.category).color }">
            {{ a.icon || catMeta(a.category).icon }} {{ catMeta(a.category).label }}
          </span>
          <button class="mini-btn" @click="toggleFav(a)">
            <el-icon :size="13" :color="a.is_favorite ? '#fcc40e' : ''">
              <StarFilled v-if="a.is_favorite" /><Star v-else />
            </el-icon>
          </button>
        </div>
        <div class="card-title">{{ a.title }}</div>
        <div v-if="a.description" class="card-desc">{{ a.description }}</div>
        <div class="card-preview">{{ (a.content || '').slice(0, 120) }}...</div>
        <div class="card-foot">
          <span v-if="a.usage_count > 0" class="usage">使用 {{ a.usage_count }} 次</span>
          <span v-if="a.is_builtin" class="builtin-tag">内置</span>
          <div class="foot-actions">
            <button class="action-btn primary" @click="viewItem(a)">
              <el-icon :size="11"><View /></el-icon> 查看
            </button>
            <button v-if="a.type === 'snippet'" class="action-btn" @click="copyContent(a)">
              <el-icon :size="11"><CopyDocument /></el-icon> 复制
            </button>
            <button class="action-btn" @click="openEdit(a)">
              <el-icon :size="11"><Edit /></el-icon>
            </button>
            <button class="action-btn danger" @click="remove(a)">
              <el-icon :size="11"><Delete /></el-icon>
            </button>
          </div>
        </div>
      </div>

      <div v-if="!assets.length" class="empty">
        <div class="empty-icon">📂</div>
        <div class="empty-text">没有匹配的资源</div>
        <div class="empty-hint">点击右上「添加」创建</div>
      </div>
    </div>

    <!-- 编辑抽屉 -->
    <el-drawer v-model="editorVisible" :title="isEdit ? '编辑资源' : '添加资源'" size="560px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="类型">
          <el-radio-group v-model="form.type" :disabled="isEdit">
            <el-radio-button v-for="t in types" :key="t.value" :value="t.value">
              {{ t.label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="标题" required>
          <el-input v-model="form.title" />
        </el-form-item>
        <el-form-item label="图标 (emoji)">
          <el-input v-model="form.icon" maxlength="2" placeholder="如 📚 🔗 🤖" style="width: 120px;" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width: 100%;">
            <el-option v-for="c in categories" :key="c.key"
              :label="c.icon + ' ' + c.label" :value="c.key" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" placeholder="一句话说明用途" />
        </el-form-item>
        <el-form-item v-if="form.type === 'link'" label="网址" required>
          <el-input v-model="form.url" placeholder="https://..." />
        </el-form-item>
        <el-form-item v-else label="内容" required>
          <el-input v-model="form.content" type="textarea" :rows="14"
            placeholder="Markdown 支持，可填工作流步骤 / 文本片段..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editorVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-drawer>

    <!-- 查看对话框 -->
    <el-dialog v-model="viewVisible" :title="viewing?.title" width="720px">
      <div v-if="viewing">
        <div class="view-meta">
          <span class="cat-tag" :style="{ background: catMeta(viewing.category).color + '20', color: catMeta(viewing.category).color }">
            {{ viewing.icon }} {{ catMeta(viewing.category).label }}
          </span>
        </div>
        <div v-if="viewing.description" class="view-desc">{{ viewing.description }}</div>
        <div class="view-content">{{ viewing.content }}</div>
      </div>
      <template #footer>
        <el-button v-if="viewing?.type === 'snippet'" type="primary"
          :icon="CopyDocument" @click="copyContent(viewing); viewVisible = false">
          复制内容
        </el-button>
        <el-button @click="viewVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.asset-lib { display: flex; flex-direction: column; gap: 14px; }

.lib-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}
.lib-title { font-size: 18px; font-weight: 700; color: var(--text-primary); }
.lib-sub { font-size: 12px; color: var(--text-muted); margin-top: 4px; }
.lib-actions { display: flex; gap: 8px; align-items: center; }

.type-tabs { display: flex; gap: 4px; }
.type-tab {
  padding: 8px 16px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-pill);
  font-size: 13px;
  cursor: pointer;
  color: var(--text-secondary);
  font-family: var(--font-sans);
}
.type-tab.active {
  background: var(--bg-dark-card);
  color: white;
  border-color: var(--bg-dark-card);
}

.cat-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
.cat-pill {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 5px 10px; background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-pill);
  font-size: 12px; color: var(--text-secondary);
  cursor: pointer;
  font-family: var(--font-sans);
}
.cat-pill.active { color: white; }
.cnt {
  font-size: 10.5px;
  padding: 0 5px;
  background: rgba(0,0,0,0.06);
  border-radius: var(--radius-pill);
}
.cat-pill.active .cnt { background: rgba(255,255,255,0.2); }

/* LINK 卡片 */
.asset-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 10px;
}

.link-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.15s;
}
.link-card:hover { border-color: var(--text-muted); box-shadow: var(--shadow-floating); }

.link-icon {
  width: 40px; height: 40px;
  border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}

.link-info { flex: 1; min-width: 0; }
.link-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
  display: flex; align-items: center; gap: 4px;
}
.link-url {
  font-size: 11px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.link-desc {
  font-size: 11.5px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.link-actions {
  display: flex;
  flex-direction: column;
  gap: 4px;
  opacity: 0;
  transition: opacity 0.15s;
}
.link-card:hover .link-actions { opacity: 1; }

.mini-btn {
  width: 24px; height: 24px;
  border-radius: 50%;
  background: var(--bg-card-soft);
  border: none;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-secondary);
}
.mini-btn:hover { background: var(--bg-base-alt); }
.mini-btn.danger:hover { background: #fee2e2; color: #991b1b; }

/* SKILL/SNIPPET 卡片 */
.skill-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.skill-card:hover { box-shadow: var(--shadow-floating); }

.card-top { display: flex; justify-content: space-between; align-items: center; }

.cat-tag {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 10px;
  border-radius: var(--radius-pill);
  font-size: 11px;
  font-weight: 600;
}

.card-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.card-desc { font-size: 12px; color: var(--text-muted); }

.card-preview {
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-card-soft);
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  line-height: 1.5;
  max-height: 70px;
  overflow: hidden;
}

.card-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 6px;
  border-top: 1px solid var(--border-light);
}

.usage, .builtin-tag { font-size: 11px; color: var(--text-muted); }
.builtin-tag {
  background: var(--bg-card-soft);
  padding: 1px 7px;
  border-radius: var(--radius-pill);
}

.foot-actions { display: flex; gap: 4px; }
.action-btn {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  background: var(--bg-card-soft);
  color: var(--text-secondary);
  border: none; cursor: pointer;
  font-size: 11px; font-weight: 500;
}
.action-btn.primary { background: var(--bg-dark-card); color: white; }
.action-btn.danger:hover { background: #fee2e2; color: #991b1b; }
.action-btn:hover:not(.primary):not(.danger) { background: #e4e7ed; }

.empty {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px 0;
  color: var(--text-muted);
}
.empty-icon { font-size: 40px; margin-bottom: 8px; }

.view-meta { margin-bottom: 12px; }
.view-desc {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 14px;
}
.view-content {
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-primary);
  white-space: pre-wrap;
  background: var(--bg-card-soft);
  padding: 16px 20px;
  border-radius: var(--radius-md);
  max-height: 480px;
  overflow-y: auto;
}
</style>
