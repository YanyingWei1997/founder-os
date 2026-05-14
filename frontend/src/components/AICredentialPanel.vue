<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Edit, Delete, Check, Connection, Link
} from '@element-plus/icons-vue'
import api from '@/api/bridge'

const credentials = ref([])
const catalog = ref({ llm: [], stt: [], companies: [] })
const loading = ref(false)
const testing = ref(false)

// 每个公司维护输入态
const cardInputs = reactive({})  // { companyId: { api_key, model, endpoint } }
const cardSaving = reactive({})

const groupedCreds = computed(() => {
  const g = { llm: [], stt: [] }
  for (const c of credentials.value) {
    if (g[c.capability]) g[c.capability].push(c)
  }
  return g
})

const badgeBg = { yellow: '#fef3c7', blue: '#dbeafe', green: '#d1fae5' }
const badgeColor = { yellow: '#92400e', blue: '#1e40af', green: '#065f46' }

async function load() {
  loading.value = true
  try {
    ;[credentials.value, catalog.value] = await Promise.all([
      api.aiCredentialList(),
      api.aiProviderCatalog()
    ])
    // 初始化每个公司的输入态
    for (const c of catalog.value.companies || []) {
      if (!cardInputs[c.id]) {
        const cfg = (catalog.value[c.capabilities[0]] || [])
          .find(p => p.provider === c.id || (c.id === 'openai' && p.provider === 'openai_whisper'))
        cardInputs[c.id] = {
          api_key: '',
          model: cfg?.default_model || '',
          endpoint: '',
          capability: c.capabilities[0]
        }
      }
    }
  } finally {
    loading.value = false
  }
}

function configuredFor(companyId) {
  return credentials.value.filter(c => c.provider === companyId ||
    (companyId === 'openai' && c.provider === 'openai_whisper'))
}

function providerCfg(companyId, capability) {
  if (capability === 'stt' && companyId === 'openai') {
    return (catalog.value.stt || []).find(p => p.provider === 'openai_whisper')
  }
  return (catalog.value[capability] || []).find(p => p.provider === companyId)
}

function modelOptions(companyId, capability) {
  return providerCfg(companyId, capability)?.models || []
}

async function saveCompany(company) {
  const input = cardInputs[company.id]
  if (!company.no_key && !input.api_key.trim()) {
    ElMessage.warning('请填 API Key')
    return
  }
  if (!input.model || !input.model.trim()) {
    ElMessage.warning('请选择或输入模型名称')
    return
  }
  cardSaving[company.id] = true
  try {
    await api.aiCredentialFromCompany(
      company.id,
      input.api_key.trim() || 'local',
      input.model.trim(),
      input.endpoint?.trim() || null,
      input.capability
    )
    ElMessage.success(`已添加「${company.label} · ${input.model}」`)
    input.api_key = ''
    await load()
  } finally {
    cardSaving[company.id] = false
  }
}

// === 已配置凭证操作 ===

async function remove(row) {
  await ElMessageBox.confirm(`确认删除「${row.name}」？`, '提示', { type: 'warning' })
  await api.aiCredentialDelete(row.id)
  ElMessage.success('已删除')
  load()
}

async function setDefault(row) {
  await api.aiCredentialUpdate(row.id, { is_default: true })
  ElMessage.success('已设为默认')
  load()
}

async function test(row) {
  testing.value = true
  try {
    const r = await api.aiCredentialTest(row.id)
    if (r.ok) ElMessage.success(r.message || '测试通过')
    else ElMessage.error(r.message || '测试失败')
  } finally {
    testing.value = false
  }
}

const capabilityLabels = { llm: '大语言模型', stt: '语音识别' }

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="ai-cred">

    <!-- 公司卡片网格 -->
    <div class="section-head">
      <div>
        <div class="section-title-lg">🚀 选择 AI 供应商</div>
        <div class="section-sub">按公司分组 · 模型可选可输入 · 升级新模型直接填写即可</div>
      </div>
    </div>

    <div class="company-grid">
      <div v-for="c in catalog.companies" :key="c.id"
        class="company-card"
        :class="{ configured: configuredFor(c.id).length > 0 }">
        <!-- 头部 -->
        <div class="card-top">
          <div class="logo" :style="{ background: c.color, color: 'white' }">
            {{ c.logo }}
          </div>
          <div class="info">
            <div class="name">
              {{ c.label }}
              <span v-if="c.badge" class="badge"
                :style="{ background: badgeBg[c.badge_color], color: badgeColor[c.badge_color] }">
                {{ c.badge }}
              </span>
            </div>
            <div class="sub">{{ c.subtitle }}</div>
          </div>
          <span v-if="configuredFor(c.id).length" class="configured-tag">
            <el-icon><Check /></el-icon> {{ configuredFor(c.id).length }} 个
          </span>
        </div>

        <div class="tags">
          <span v-for="t in c.tags" :key="t" class="tag">{{ t }}</span>
          <span v-for="cap in c.capabilities" :key="cap" class="cap-tag">
            {{ capabilityLabels[cap] }}
          </span>
        </div>

        <!-- 模型选择 + Key + Endpoint -->
        <div class="card-fields">
          <el-select
            v-if="c.capabilities.length > 1"
            v-model="cardInputs[c.id].capability"
            size="small" style="width: 100%; margin-bottom: 6px;">
            <el-option v-for="cap in c.capabilities" :key="cap"
              :label="capabilityLabels[cap]" :value="cap" />
          </el-select>

          <el-select
            v-model="cardInputs[c.id].model"
            placeholder="选择或输入模型名称"
            filterable allow-create default-first-option
            size="small" style="width: 100%; margin-bottom: 6px;">
            <el-option v-for="m in modelOptions(c.id, cardInputs[c.id].capability)"
              :key="m" :label="m" :value="m" />
          </el-select>

          <el-input
            v-if="!c.no_key"
            v-model="cardInputs[c.id].api_key"
            type="password" show-password
            placeholder="粘贴 API Key"
            size="small"
            style="margin-bottom: 6px;"
            @keyup.enter="saveCompany(c)"
          />

          <el-input
            v-model="cardInputs[c.id].endpoint"
            :placeholder="`Endpoint 留空使用默认（${providerCfg(c.id, cardInputs[c.id].capability)?.default_endpoint || '需填写'}）`"
            size="small"
            style="margin-bottom: 8px;"
          />

          <el-button type="primary" size="small" style="width: 100%;"
            :loading="cardSaving[c.id]"
            @click="saveCompany(c)">
            <el-icon><Plus /></el-icon> 添加凭证
          </el-button>

          <a v-if="c.key_url" :href="c.key_url" target="_blank" class="key-link">
            <el-icon :size="11"><Link /></el-icon> 获取 API Key
          </a>
        </div>
      </div>
    </div>

    <!-- 已配置列表 -->
    <div v-if="credentials.length" class="configured-section">
      <div class="section-header">
        <div>
          <div class="section-title-lg">已配置凭证</div>
          <div class="section-sub">{{ credentials.length }} 条 · 加 ⭐ 设为默认即可被使用</div>
        </div>
      </div>

      <div v-for="(items, cap) in groupedCreds" :key="cap">
        <div v-if="items.length" class="cred-cap-label">{{ capabilityLabels[cap] }}</div>
        <div v-for="row in items" :key="row.id" class="cred-row">
          <div class="cred-row-left">
            <strong>{{ row.name }}</strong>
            <span v-if="row.is_default" class="mini-tag tag-success">默认</span>
            <span v-if="!row.is_enabled" class="mini-tag tag-info">已禁用</span>
          </div>
          <div class="cred-row-mid"><code>{{ row.api_key_masked }}</code></div>
          <div class="cred-row-right">
            <el-button link :icon="Connection" :loading="testing" @click="test(row)">测试</el-button>
            <el-button v-if="!row.is_default" link type="success" :icon="Check" @click="setDefault(row)">设默认</el-button>
            <el-button link type="danger" :icon="Delete" @click="remove(row)">删除</el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ai-cred { display: flex; flex-direction: column; gap: 24px; }

.section-head {}
.section-title-lg {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
}
.section-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

.company-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.company-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 16px;
  transition: all 0.15s;
}
.company-card.configured { background: var(--bg-card-soft); }
.company-card:hover { box-shadow: var(--shadow-floating); }

.card-top {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.logo {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 13px;
  flex-shrink: 0;
}

.info { flex: 1; min-width: 0; }
.name {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
  display: flex; align-items: center; gap: 6px;
}
.badge {
  font-size: 10px;
  padding: 2px 7px;
  border-radius: var(--radius-pill);
  font-weight: 600;
}
.sub {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.configured-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  color: var(--accent-green);
  font-weight: 600;
  flex-shrink: 0;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 10px;
}
.tag, .cap-tag {
  font-size: 10.5px;
  padding: 1px 8px;
  border-radius: var(--radius-pill);
  background: var(--bg-card-soft);
  color: var(--text-muted);
}
.cap-tag {
  background: #ecf5ff;
  color: #1e40af;
  font-weight: 600;
}

.card-fields { display: flex; flex-direction: column; }

.key-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  font-size: 11px;
  color: var(--accent-blue);
  cursor: pointer;
}
.key-link:hover { text-decoration: underline; }

/* 已配置 */
.configured-section {
  background: var(--bg-card-soft);
  border-radius: var(--radius-lg);
  padding: 18px 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 14px;
}

.cred-cap-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  margin: 10px 0 6px;
  text-transform: uppercase;
}

.cred-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: white;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-light);
  margin-bottom: 6px;
}

.cred-row-left {
  flex: 1; display: flex; align-items: center; gap: 8px; min-width: 0;
}
.cred-row-left strong { font-size: 13px; color: var(--text-primary); }

.cred-row-mid {
  font-size: 11px;
  font-family: 'SF Mono', monospace;
  color: var(--text-muted);
  background: var(--bg-card-soft);
  padding: 3px 8px;
  border-radius: var(--radius-sm);
}

.cred-row-right { display: flex; gap: 4px; }

.mini-tag {
  font-size: 10px;
  padding: 1px 7px;
  border-radius: var(--radius-pill);
  font-weight: 600;
}
.tag-success { background: #d1fae5; color: #065f46; }
.tag-info { background: #f3f4f6; color: #6b7280; }
</style>
