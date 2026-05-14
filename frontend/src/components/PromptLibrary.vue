<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Search, Star, StarFilled, Edit, Delete,
  CopyDocument, MagicStick
} from '@element-plus/icons-vue'
import api from '@/api/bridge'

const prompts = ref([])
const categories = ref([])
const loading = ref(false)
const filters = reactive({ category: null, favorite_only: false, search: '' })

const editorVisible = ref(false)
const isEdit = ref(false)
const form = reactive({
  id: null, title: '', description: '',
  category: 'other', content: '', tags: [], target_model: null
})

const useVisible = ref(false)
const usePrompt = ref(null)
const useValues = reactive({})
const renderedText = ref('')

async function load() {
  loading.value = true
  try {
    const payload = { search: filters.search || undefined }
    if (filters.category) payload.category = filters.category
    if (filters.favorite_only) payload.favorite_only = true
    ;[prompts.value, categories.value] = await Promise.all([
      api.promptList(payload),
      api.promptCategories()
    ])
  } finally {
    loading.value = false
  }
}

function catMeta(key) {
  return categories.value.find(c => c.key === key) || { label: key, icon: '📌', color: '#6b7280' }
}

function openCreate() {
  isEdit.value = false
  Object.assign(form, {
    id: null, title: '', description: '',
    category: 'other', content: '', tags: [], target_model: null
  })
  editorVisible.value = true
}

function openEdit(p) {
  isEdit.value = true
  Object.assign(form, p)
  editorVisible.value = true
}

async function save() {
  if (!form.title || !form.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }
  const payload = { ...form }
  delete payload.id
  if (isEdit.value) {
    await api.promptUpdate(form.id, payload)
    ElMessage.success('已更新')
  } else {
    await api.promptCreate(payload)
    ElMessage.success('已创建')
  }
  editorVisible.value = false
  load()
}

async function toggleFav(p) {
  await api.promptToggleFavorite(p.id)
  load()
}

async function remove(p) {
  if (p.is_builtin) {
    await ElMessageBox.confirm('这是内置提示词，删除后无法恢复，确定？', '提示', { type: 'warning' })
  } else {
    await ElMessageBox.confirm(`删除「${p.title}」？`, '提示', { type: 'warning' })
  }
  await api.promptDelete(p.id)
  ElMessage.success('已删除')
  load()
}

async function openUse(p) {
  // 重新拉一遍最新（避免缓存）
  const fresh = await api.promptGet(p.id)
  usePrompt.value = fresh
  Object.keys(useValues).forEach(k => delete useValues[k])
  for (const v of fresh.variables || []) {
    useValues[v] = ''
  }
  renderedText.value = fresh.content
  useVisible.value = true
}

async function doRender() {
  const r = await api.promptRender(usePrompt.value.id, useValues)
  renderedText.value = r.rendered
  ElMessage.success('已应用变量')
}

async function copyText() {
  await navigator.clipboard.writeText(renderedText.value)
  ElMessage.success('已复制到剪贴板')
}

async function quickCopy(p) {
  // 没变量直接复制
  if (!p.variables?.length) {
    await navigator.clipboard.writeText(p.content)
    // 计数 +1
    await api.promptRender(p.id, {})
    ElMessage.success('已复制')
    load()
  } else {
    openUse(p)
  }
}

const categoryCountMap = computed(() => {
  const m = {}
  for (const p of prompts.value) m[p.category] = (m[p.category] || 0) + 1
  return m
})

onMounted(load)
</script>

<template>
  <div class="prompt-lib">
    <!-- 顶栏 -->
    <div class="lib-top">
      <div>
        <div class="lib-title">提示词知识库</div>
        <div class="lib-sub">{{ prompts.length }} 条 · 内置 + 自定义</div>
      </div>
      <div class="lib-actions">
        <el-input v-model="filters.search" placeholder="搜索标题或内容"
          :prefix-icon="Search" clearable style="width: 240px;"
          @keyup.enter="load" @clear="load" />
        <el-button :type="filters.favorite_only ? 'warning' : ''"
          @click="filters.favorite_only = !filters.favorite_only; load()">
          <el-icon><StarFilled /></el-icon>
          {{ filters.favorite_only ? '只看收藏' : '收藏' }}
        </el-button>
        <el-button type="primary" :icon="Plus" @click="openCreate">新建提示词</el-button>
      </div>
    </div>

    <!-- 分类筛选 -->
    <div class="cat-tabs">
      <button class="cat-pill" :class="{ active: filters.category === null }"
        @click="filters.category = null; load()">
        全部 <span class="cnt">{{ prompts.length }}</span>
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
    <div v-loading="loading" class="prompt-grid">
      <div v-for="p in prompts" :key="p.id" class="prompt-card">
        <div class="card-top">
          <span class="cat-tag" :style="{ background: catMeta(p.category).color + '20', color: catMeta(p.category).color }">
            {{ catMeta(p.category).icon }} {{ catMeta(p.category).label }}
          </span>
          <div class="card-actions">
            <button class="action-btn" @click="toggleFav(p)" :title="p.is_favorite ? '取消收藏' : '收藏'">
              <el-icon :size="14" :color="p.is_favorite ? '#fcc40e' : ''">
                <StarFilled v-if="p.is_favorite" /><Star v-else />
              </el-icon>
            </button>
          </div>
        </div>

        <div class="card-title">{{ p.title }}</div>
        <div v-if="p.description" class="card-desc">{{ p.description }}</div>

        <div class="card-preview">{{ p.content.slice(0, 100) }}{{ p.content.length > 100 ? '...' : '' }}</div>

        <div v-if="p.variables?.length" class="card-vars">
          <span class="var-label">变量：</span>
          <span v-for="v in p.variables" :key="v" class="var-pill">{{ v }}</span>
        </div>

        <div class="card-footer">
          <span v-if="p.usage_count > 0" class="usage">使用 {{ p.usage_count }} 次</span>
          <span v-if="p.is_builtin" class="builtin-tag">内置</span>
          <div class="footer-actions">
            <button class="footer-btn primary" @click="quickCopy(p)">
              <el-icon :size="12"><CopyDocument /></el-icon>
              {{ p.variables?.length ? '使用' : '复制' }}
            </button>
            <button class="footer-btn" @click="openEdit(p)">
              <el-icon :size="12"><Edit /></el-icon>
            </button>
            <button class="footer-btn danger" @click="remove(p)">
              <el-icon :size="12"><Delete /></el-icon>
            </button>
          </div>
        </div>
      </div>

      <div v-if="!prompts.length" class="empty">
        <div class="empty-icon">✨</div>
        <div class="empty-text">没有匹配的提示词</div>
      </div>
    </div>

    <!-- 编辑器 -->
    <el-drawer v-model="editorVisible" :title="isEdit ? '编辑提示词' : '新建提示词'" size="640px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" placeholder="一句话说明用途" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width: 100%;">
            <el-option v-for="c in categories" :key="c.key" :label="c.icon + ' ' + c.label" :value="c.key" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="form.tags" placeholder="逗号分隔，如：润色, 客户沟通"
            @blur="form.tags = typeof form.tags === 'string' ? form.tags.split(',').map(t=>t.trim()).filter(Boolean) : form.tags" />
        </el-form-item>
        <el-form-item label="内容" required>
          <el-input v-model="form.content" type="textarea" :rows="14"
            placeholder="在文中用 {变量名} 表示占位，调用时会要求填值。如：你好 {客户姓名}，关于 {项目名}..." />
        </el-form-item>
        <div style="background: var(--bg-card-soft); padding: 10px 14px; border-radius: 8px; font-size: 12px; color: var(--text-muted);">
          💡 提示：用 <code>{变量名}</code> 形式定义占位符，保存后会自动识别。
        </div>
      </el-form>
      <template #footer>
        <el-button @click="editorVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-drawer>

    <!-- 使用对话框（填变量 + 预览 + 复制） -->
    <el-dialog v-model="useVisible" :title="`使用：${usePrompt?.title}`" width="720px">
      <div v-if="usePrompt?.variables?.length" class="use-vars">
        <div class="vars-title">填入变量值：</div>
        <el-form label-width="120px">
          <el-form-item v-for="v in usePrompt.variables" :key="v" :label="v">
            <el-input v-model="useValues[v]" />
          </el-form-item>
        </el-form>
        <el-button size="small" :icon="MagicStick" @click="doRender">应用变量</el-button>
      </div>
      <div style="margin-top: 16px;">
        <div class="vars-title">最终文本（点右下角复制）：</div>
        <el-input v-model="renderedText" type="textarea" :rows="14" />
      </div>
      <template #footer>
        <el-button @click="useVisible = false">关闭</el-button>
        <el-button type="primary" :icon="CopyDocument" @click="copyText">复制到剪贴板</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.prompt-lib { display: flex; flex-direction: column; gap: 16px; }

.lib-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.lib-title { font-size: 18px; font-weight: 700; color: var(--text-primary); }
.lib-sub { font-size: 12px; color: var(--text-muted); margin-top: 4px; }

.lib-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.cat-tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.cat-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-pill);
  font-size: 12.5px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.15s;
}
.cat-pill:hover { background: var(--bg-card-soft); }
.cat-pill.active { background: var(--bg-dark-card); color: white; border-color: var(--bg-dark-card); }
.cnt {
  font-size: 11px;
  padding: 0 6px;
  background: rgba(0,0,0,0.06);
  border-radius: var(--radius-pill);
}
.cat-pill.active .cnt { background: rgba(255,255,255,0.2); }

.prompt-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 14px;
}

.prompt-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: all 0.15s;
}
.prompt-card:hover { box-shadow: var(--shadow-floating); }

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.cat-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: var(--radius-pill);
  font-size: 11px;
  font-weight: 600;
}

.card-actions { display: flex; gap: 4px; }

.action-btn {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: transparent;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}
.action-btn:hover { background: var(--bg-card-soft); }

.card-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.card-desc {
  font-size: 12px;
  color: var(--text-muted);
}

.card-preview {
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-card-soft);
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  line-height: 1.5;
  max-height: 80px;
  overflow: hidden;
}

.card-vars {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.var-label { font-size: 11px; color: var(--text-muted); }

.var-pill {
  font-size: 10.5px;
  padding: 1px 8px;
  background: #fef3c7;
  color: #92400e;
  border-radius: var(--radius-pill);
  font-weight: 600;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 8px;
  border-top: 1px solid var(--border-light);
}

.usage, .builtin-tag {
  font-size: 11px;
  color: var(--text-muted);
}

.builtin-tag {
  background: var(--bg-card-soft);
  padding: 1px 7px;
  border-radius: var(--radius-pill);
}

.footer-actions { display: flex; gap: 4px; }

.footer-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  background: var(--bg-card-soft);
  color: var(--text-secondary);
  border: none;
  cursor: pointer;
  font-size: 11px;
  font-weight: 500;
}
.footer-btn.primary {
  background: var(--bg-dark-card);
  color: white;
}
.footer-btn.primary:hover { background: #2a3038; }
.footer-btn.danger:hover { background: #fee2e2; color: #991b1b; }
.footer-btn:not(.primary):not(.danger):hover { background: #e4e7ed; }

.empty {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px 0;
  color: var(--text-muted);
}
.empty-icon { font-size: 40px; margin-bottom: 8px; }

.vars-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
}
.use-vars {
  background: var(--bg-card-soft);
  padding: 16px;
  border-radius: var(--radius-md);
}
</style>
