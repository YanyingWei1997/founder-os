<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import api from '@/api/bridge'
import AICredentialPanel from '@/components/AICredentialPanel.vue'

const groups = ref([])
const loading = ref(false)
const activeTab = ref('basic')

// 项目类型字典
const projectTypes = ref([])
const batchInput = ref('')
const batchSaving = ref(false)

async function loadProjectTypes() {
  projectTypes.value = await api.projectTypeList()
}

async function batchCreate() {
  if (!batchInput.value.trim()) {
    ElMessage.warning('请输入分类名称')
    return
  }
  batchSaving.value = true
  try {
    const r = await api.projectTypeBatchCreate(batchInput.value)
    if (r.total > 0) {
      ElMessage.success(`新建 ${r.total} 条业务分类`)
    }
    if (r.skipped?.length) {
      ElMessage.info(`已跳过重复：${r.skipped.join('、')}`)
    }
    batchInput.value = ''
    loadProjectTypes()
  } finally {
    batchSaving.value = false
  }
}

async function updateTypeField(t, field, value) {
  await api.projectTypeUpdate(t.id, { [field]: value })
  loadProjectTypes()
}

async function deleteType(t) {
  await ElMessageBox.confirm(
    `确认删除「${t.label}」？关联此类型的项目会清空类型字段（项目本身保留）。`,
    '删除业务分类', { type: 'warning' }
  )
  const r = await api.projectTypeDelete(t.id)
  if (r?.ok) {
    ElMessage.success('已删除')
    loadProjectTypes()
  }
}

// 公司品牌 + 工作台
const brand = reactive({
  zh: '公司管理',
  en: 'CompanyOS',
  logo: '公'
})
const workbench = reactive({
  name: '你的工作台',
  subtitle: '个人企业版',
  avatar: 'Y'
})
const logoCustomized = ref(false)
const avatarCustomized = ref(false)

async function loadBrand() {
  brand.zh = await api.settingGet('company_name_zh', '公司管理') || '公司管理'
  brand.en = await api.settingGet('company_name_en', 'CompanyOS') || 'CompanyOS'
  brand.logo = await api.settingGet('company_logo_char', '公') || '公'
  workbench.name = await api.settingGet('workbench_name', '你的工作台') || '你的工作台'
  workbench.subtitle = await api.settingGet('workbench_subtitle', '个人企业版') || '个人企业版'
  workbench.avatar = await api.settingGet('workbench_avatar_char', 'Y') || 'Y'

  // 判断 Logo / 头像是否已被自定义（不等于名字首字 → 视为自定义）
  logoCustomized.value = brand.logo !== firstChar(brand.zh)
  avatarCustomized.value = workbench.avatar !== firstChar(workbench.name)
}

function firstChar(s) {
  if (!s) return ''
  // 用 Array.from 处理 emoji / 双字节字符
  return Array.from(s)[0] || ''
}

async function saveBrandField(key, value) {
  await api.settingSet(key, value)
  ElMessage.success('已保存')
  window.dispatchEvent(new CustomEvent('settings-updated'))
}

// 公司中文名变更时：若 Logo 未自定义，则同步 = 新首字
async function onBrandZhChange() {
  await saveBrandField('company_name_zh', brand.zh)
  if (!logoCustomized.value) {
    brand.logo = firstChar(brand.zh) || '公'
    await saveBrandField('company_logo_char', brand.logo)
  }
}

async function onLogoChange() {
  brand.logo = brand.logo.slice(0, 2)
  await saveBrandField('company_logo_char', brand.logo)
  logoCustomized.value = brand.logo !== firstChar(brand.zh)
}

async function onWorkbenchNameChange() {
  await saveBrandField('workbench_name', workbench.name)
  if (!avatarCustomized.value) {
    workbench.avatar = firstChar(workbench.name) || 'Y'
    await saveBrandField('workbench_avatar_char', workbench.avatar)
  }
}

async function onWorkbenchAvatarChange() {
  workbench.avatar = workbench.avatar.slice(0, 2)
  await saveBrandField('workbench_avatar_char', workbench.avatar)
  avatarCustomized.value = workbench.avatar !== firstChar(workbench.name)
}

async function load() {
  loading.value = true
  try {
    groups.value = await api.settingListGrouped()
  } finally {
    loading.value = false
  }
}

async function save(item) {
  await api.settingSet(item.key, item.value)
  ElMessage.success(`「${item.label || item.key}」已保存`)
  // 通知 App.vue 刷新品牌信息
  window.dispatchEvent(new CustomEvent('settings-updated'))
}

function categoryColor(cat) {
  return {
    system: '#909399', finance: '#67c23a', reminder: '#e6a23c',
    voice: '#409eff', customer: '#f56c6c', ui: '#909399', ai: '#722ed1'
  }[cat] || '#909399'
}

// 在普通设置 group 里隐藏 brand 字段（已在顶部专门展示）
const BRAND_KEYS = [
  'company_name_zh', 'company_name_en', 'company_logo_char',
  'workbench_name', 'workbench_subtitle', 'workbench_avatar_char'
]
const filteredGroups = computed(() =>
  groups.value.map(g => ({
    ...g,
    items: g.items.filter(it => !BRAND_KEYS.includes(it.key))
  })).filter(g => g.items.length > 0)
)

onMounted(() => { load(); loadBrand(); loadProjectTypes() })
</script>

<template>
  <div v-loading="loading">
    <el-tabs v-model="activeTab" type="border-card">
      <el-tab-pane label="基础设置" name="basic">

        <!-- 🏢 公司品牌专属卡片 -->
        <div class="brand-card">
          <div class="brand-card-head">
            <div>
              <div class="brand-card-title">🏢 公司品牌</div>
              <div class="brand-card-sub">自定义侧边栏顶部 Logo 与名称</div>
            </div>
            <div class="brand-preview">
              <div class="prev-logo">{{ brand.logo || '?' }}</div>
              <div class="prev-name">
                <div class="prev-zh">{{ brand.zh || '未设置' }}</div>
                <div class="prev-en">{{ brand.en || '' }}</div>
              </div>
              <div class="prev-tag">预览</div>
            </div>
          </div>

          <div class="brand-form">
            <div class="brand-field">
              <label>公司名称（中文）</label>
              <el-input v-model="brand.zh" maxlength="10" placeholder="如：垚启智创"
                @change="onBrandZhChange" />
              <span class="hint">改名后 Logo 自动同步首字</span>
            </div>
            <div class="brand-field">
              <label>公司名称（英文 / 副标题）</label>
              <el-input v-model="brand.en" maxlength="30" placeholder="如：YaoQi Studio"
                @change="saveBrandField('company_name_en', brand.en)" />
              <span class="hint">小字副标题，可填英文 / 拼音 / Slogan</span>
            </div>
            <div class="brand-field" style="max-width: 180px;">
              <label>Logo 字符</label>
              <el-input v-model="brand.logo" maxlength="2" @change="onLogoChange" />
              <span class="hint">{{ logoCustomized ? '已自定义' : '跟随公司名首字' }}</span>
            </div>
          </div>
        </div>

        <!-- 👤 工作台卡片（侧边栏底部） -->
        <div class="brand-card workbench-card">
          <div class="brand-card-head">
            <div>
              <div class="brand-card-title">👤 工作台卡片</div>
              <div class="brand-card-sub">自定义侧边栏底部的"你的工作台"卡片</div>
            </div>
            <div class="brand-preview wb-preview">
              <div class="prev-avatar">{{ workbench.avatar || '?' }}</div>
              <div class="prev-name">
                <div class="prev-zh">{{ workbench.name || '未设置' }}</div>
                <div class="prev-en wb-sub">{{ workbench.subtitle }}</div>
              </div>
              <div class="prev-tag">预览</div>
            </div>
          </div>

          <div class="brand-form">
            <div class="brand-field">
              <label>主标题</label>
              <el-input v-model="workbench.name" maxlength="10"
                @change="onWorkbenchNameChange" />
              <span class="hint">如：李博士的工作台 / 我的工作室</span>
            </div>
            <div class="brand-field">
              <label>副标题</label>
              <el-input v-model="workbench.subtitle" maxlength="20"
                @change="saveBrandField('workbench_subtitle', workbench.subtitle)" />
              <span class="hint">如：个人企业版 / 工作室 / Pro 用户</span>
            </div>
            <div class="brand-field" style="max-width: 180px;">
              <label>头像字符</label>
              <el-input v-model="workbench.avatar" maxlength="2"
                @change="onWorkbenchAvatarChange" />
              <span class="hint">{{ avatarCustomized ? '已自定义' : '跟随主标题首字' }}</span>
            </div>
          </div>
        </div>

        <!-- 🏷 业务分类 -->
        <div class="brand-card biz-card">
          <div class="brand-card-head">
            <div>
              <div class="brand-card-title">🏷 业务分类</div>
              <div class="brand-card-sub">
                自定义项目类型，新建项目时可选。空格 / 分号 / 逗号 / 换行分隔，一次创建多个。
              </div>
            </div>
          </div>

          <!-- 批量创建 -->
          <div class="batch-row">
            <el-input v-model="batchInput" type="textarea" :rows="2"
              placeholder="例如：咨询 培训 翻译 校对 设计 开发&#10;或：服务 A; 服务 B; 服务 C（支持空格 / 逗号 / 分号 / 换行）"
              @keydown.meta.enter="batchCreate" @keydown.ctrl.enter="batchCreate" />
            <el-button type="primary" :icon="Plus" :loading="batchSaving" @click="batchCreate">
              批量创建
            </el-button>
          </div>

          <!-- 已有分类 -->
          <div v-if="projectTypes.length" class="types-grid">
            <div v-for="t in projectTypes" :key="t.id" class="type-card">
              <div class="type-dot-lg" :style="{ background: t.color }"></div>
              <el-input v-model="t.label" size="small" style="flex: 1;"
                @blur="updateTypeField(t, 'label', t.label)" />
              <el-color-picker v-model="t.color" size="small"
                @change="updateTypeField(t, 'color', t.color)" />
              <button class="del-btn" @click="deleteType(t)">
                <el-icon :size="13"><Delete /></el-icon>
              </button>
            </div>
          </div>
          <div v-else class="empty-types">暂无业务分类，从上方批量创建</div>
        </div>

        <!-- 其余设置分组 -->
        <div v-for="g in filteredGroups" :key="g.category" class="settings-group">
          <h3 class="group-title">
            <span class="dot" :style="{ background: categoryColor(g.category) }"></span>
            {{ g.category_label }}
          </h3>
          <el-table :data="g.items" stripe :show-header="false" style="margin-bottom: 24px;">
            <el-table-column width="280">
              <template #default="{ row }">
                <strong>{{ row.label || row.key }}</strong>
                <div style="font-size: 12px; color: #909399; margin-top: 2px;">{{ row.description }}</div>
              </template>
            </el-table-column>
            <el-table-column>
              <template #default="{ row }">
                <el-switch
                  v-if="row.value_type === 'boolean'"
                  v-model="row.value"
                  @change="save(row)"
                />
                <el-input-number
                  v-else-if="row.value_type === 'number'"
                  v-model="row.value"
                  :step="row.key.includes('threshold') ? 0.05 : 1"
                  :min="0"
                  :max="row.key.includes('threshold') ? 1 : undefined"
                  @change="save(row)"
                  controls-position="right"
                  style="width: 180px;"
                />
                <el-input
                  v-else
                  v-model="row.value"
                  @change="save(row)"
                  style="max-width: 280px;"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <el-tab-pane label="AI 配置中心" name="ai">
        <AICredentialPanel />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.settings-group { margin-bottom: 20px; }
.group-title {
  font-size: 14px; font-weight: 600; color: var(--text-primary);
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 8px;
}
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }

/* 公司品牌 / 工作台 卡片 */
.brand-card {
  background: linear-gradient(135deg, #fef9e7 0%, #fff8d6 100%);
  border: 1px solid #fde68a;
  border-radius: var(--radius-lg);
  padding: 24px 28px;
  margin-bottom: 20px;
}
.workbench-card {
  background: linear-gradient(135deg, #f3f0fa 0%, #ede9f6 100%);
  border-color: #d8d0ed;
  margin-bottom: 20px;
}

.biz-card {
  background: linear-gradient(135deg, #e6f7ec 0%, #e0f2e6 100%);
  border-color: #b9e3c8;
  margin-bottom: 28px;
}

.batch-row {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
  align-items: stretch;
}
.batch-row :deep(.el-textarea) { flex: 1; }
.batch-row .el-button { height: auto; }

.types-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 8px;
}

.type-card {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
}

.type-dot-lg {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
}

.del-btn {
  width: 26px; height: 26px;
  border-radius: 50%;
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-muted);
  display: flex; align-items: center; justify-content: center;
}
.del-btn:hover { background: #fee2e2; color: #991b1b; }

.empty-types {
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
  padding: 16px;
  background: white;
  border-radius: var(--radius-sm);
}
.wb-preview .prev-avatar {
  width: 36px; height: 36px; border-radius: 50%;
  background: var(--accent-yellow); color: var(--text-on-yellow);
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 15px;
}
.wb-sub { color: rgba(255,255,255,0.4) !important; }

.brand-card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 18px;
  gap: 24px;
}

.brand-card-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
}

.brand-card-sub {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

/* 预览（仿侧边栏样式）*/
.brand-preview {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: var(--bg-dark-card);
  border-radius: var(--radius-md);
  position: relative;
  min-width: 240px;
}

.prev-logo {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 15px;
}

.prev-name { flex: 1; }
.prev-zh { font-size: 14px; font-weight: 700; color: white; }
.prev-en {
  font-size: 10px;
  letter-spacing: 1px;
  color: rgba(255, 255, 255, 0.5);
  margin-top: 2px;
}

.prev-tag {
  position: absolute;
  top: -10px;
  right: 8px;
  background: white;
  color: var(--text-muted);
  font-size: 10px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow-card);
}

.brand-form {
  display: grid;
  grid-template-columns: 1.2fr 1.5fr 0.6fr;
  gap: 18px;
}

.brand-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.brand-field label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.brand-field .hint {
  font-size: 11px;
  color: var(--text-muted);
}
</style>
