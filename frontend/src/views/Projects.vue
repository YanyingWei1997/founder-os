<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Grid, List, Money, Clock, User, Delete } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const route = useRoute()
const router = useRouter()

const projects = ref([])
const customers = ref([])
const projectTypes = ref([])
const loading = ref(false)
const viewMode = ref('grid')  // grid | list
const filters = reactive({ search: '', status: null })

// 主表单
const drawerVisible = ref(false)
const isEdit = ref(false)
const customerMode = ref('existing')  // existing | new

const form = reactive({
  id: null,
  name: '',
  customer_id: null,
  project_type: null,
  status: 'draft',
  priority: 'medium',
  risk_level: 'low',
  start_date: null,
  planned_end_date: null,
  contract_amount: null,
  estimated_cost: null,
  acquisition_channel: '',
  description: '',
  progress_percent: 0,
  tax_invoice_required: true
})

// 嵌入式客户表单
const customerForm = reactive({
  name: '', type: 'company',
  tax_id: '', billing_email: '',
  billing_phone: '', payment_preference: null,
  notes: ''
})

const statusOptions = [
  { value: 'draft', label: '草案', color: '#6b7280', bg: '#f3f4f6' },
  { value: 'active', label: '进行中', color: '#1d4ed8', bg: '#dbeafe' },
  { value: 'paused', label: '暂停', color: '#92400e', bg: '#fef3c7' },
  { value: 'done', label: '已完成', color: '#065f46', bg: '#d1fae5' },
  { value: 'canceled', label: '已取消', color: '#991b1b', bg: '#fee2e2' }
]

// 项目类型从数据库动态加载（在 loadAll 中获取）
const projectTypeOptions = computed(() =>
  projectTypes.value.map(t => ({ value: t.label, label: t.label, color: t.color, icon: t.icon }))
)

function projectTypeLabel(value) {
  if (!value) return ''
  const t = projectTypes.value.find(x => x.label === value)
  return t?.label || value  // 找不到就显示原值
}

function projectTypeColor(value) {
  return projectTypes.value.find(x => x.label === value)?.color || '#6b7280'
}

async function loadAll() {
  loading.value = true
  try {
    ;[projects.value, customers.value, projectTypes.value] = await Promise.all([
      api.projectList({ search: filters.search || undefined, status: filters.status || undefined }),
      api.customerList({}),
      api.projectTypeList()
    ])
  } finally {
    loading.value = false
  }
}

function customerOf(id) {
  return customers.value.find(c => c.id === id)
}

function statusMeta(value) {
  return statusOptions.find(o => o.value === value) || statusOptions[0]
}

function openCreate() {
  isEdit.value = false
  customerMode.value = 'existing'
  Object.assign(form, {
    id: null, name: '', customer_id: null, project_type: null,
    status: 'draft', priority: 'medium', risk_level: 'low',
    start_date: null, planned_end_date: null, contract_amount: null,
    estimated_cost: null, acquisition_channel: '', description: '',
    progress_percent: 0, tax_invoice_required: true
  })
  resetCustomerForm()
  drawerVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  customerMode.value = 'existing'
  Object.assign(form, row)
  // 加载关联客户到 customerForm（便于直接编辑）
  if (row.customer_id) {
    const c = customerOf(row.customer_id)
    if (c) {
      Object.assign(customerForm, {
        name: c.name || '',
        type: c.type || 'company',
        tax_id: c.tax_id || '',
        billing_email: c.billing_email || '',
        billing_phone: c.billing_phone || '',
        payment_preference: c.payment_preference || null,
        notes: c.notes || ''
      })
    }
  } else {
    resetCustomerForm()
  }
  drawerVisible.value = true
}

function resetCustomerForm() {
  Object.assign(customerForm, {
    name: '', type: 'company', tax_id: '', billing_email: '',
    billing_phone: '', payment_preference: null, notes: ''
  })
}

async function save() {
  if (!form.name) {
    ElMessage.warning('请填写项目名称')
    return
  }

  // 第一步：处理客户
  let customerId = form.customer_id

  if (customerMode.value === 'new') {
    if (!customerForm.name) {
      ElMessage.warning('请填写客户名称')
      return
    }
    const created = await api.customerCreate({ ...customerForm })
    customerId = created.id
  } else if (customerMode.value === 'existing' && form.customer_id && isEdit.value) {
    // 编辑模式 + 已有客户 → 同步更新客户信息
    if (customerForm.name) {
      await api.customerUpdate(form.customer_id, { ...customerForm })
    }
  }

  // 第二步：保存项目
  const payload = { ...form, customer_id: customerId }
  delete payload.id
  if (isEdit.value) {
    await api.projectUpdate(form.id, payload)
    ElMessage.success('项目已更新')
  } else {
    await api.projectCreate(payload)
    ElMessage.success('项目已创建')
  }

  drawerVisible.value = false
  loadAll()
}

async function archive(row) {
  await ElMessageBox.confirm(`确认归档项目「${row.name}」？`, '提示', { type: 'warning' })
  await api.projectArchive(row.id)
  ElMessage.success('已归档')
  loadAll()
}

// === 客户档案管理 ===
const customerDrawer = ref(false)

async function deleteCustomer(c) {
  const linkedProjects = projects.value.filter(p => p.customer_id === c.id).length
  const msg = linkedProjects > 0
    ? `「${c.name}」名下有 ${linkedProjects} 个项目，删除后这些项目的客户字段将被清空（项目本身保留）。确认删除？`
    : `确认删除客户「${c.name}」？`
  await ElMessageBox.confirm(msg, '删除客户', { type: 'warning', confirmButtonText: '确认删除' })
  const r = await api.customerDelete(c.id)
  if (r?.ok) {
    let info = '已删除'
    if (r.unlinked_projects > 0) info += `，${r.unlinked_projects} 个项目已解除关联`
    ElMessage.success(info)
    loadAll()
  } else {
    ElMessage.error(r?.message || '删除失败')
  }
}

// 切换"已有客户/新建客户"时联动
function onCustomerModeChange(mode) {
  customerMode.value = mode
  if (mode === 'existing') {
    resetCustomerForm()
    // 选回原客户
    if (form.customer_id) {
      const c = customerOf(form.customer_id)
      if (c) {
        Object.assign(customerForm, {
          name: c.name, type: c.type, tax_id: c.tax_id || '',
          billing_email: c.billing_email || '', billing_phone: c.billing_phone || '',
          payment_preference: c.payment_preference, notes: c.notes || ''
        })
      }
    }
  } else {
    form.customer_id = null
    resetCustomerForm()
  }
}

// 选择已有客户时填充表单
function onCustomerSelect(id) {
  const c = customerOf(id)
  if (c) {
    Object.assign(customerForm, {
      name: c.name, type: c.type, tax_id: c.tax_id || '',
      billing_email: c.billing_email || '', billing_phone: c.billing_phone || '',
      payment_preference: c.payment_preference, notes: c.notes || ''
    })
  }
}

const stats = computed(() => ({
  total: projects.value.length,
  active: projects.value.filter(p => p.status === 'active').length,
  done: projects.value.filter(p => p.status === 'done').length,
  totalAmount: projects.value.reduce((sum, p) => sum + Number(p.contract_amount || 0), 0)
}))

// URL 路由参数联动：?view=customers → 自动打开客户档案抽屉；?status=active → 过滤
function applyRouteQuery() {
  if (route.query.view === 'customers') {
    customerDrawer.value = true
  }
  if (route.query.status) {
    filters.status = route.query.status
  }
}

watch(() => route.query, applyRouteQuery, { immediate: false })

onMounted(async () => {
  await loadAll()
  applyRouteQuery()
})
</script>

<template>
  <div>
    <!-- 顶部统计条（可点击）-->
    <div class="top-stats">
      <button class="stat-pill-card" @click="filters.status = null; loadAll()">
        <div class="stat-icon icon-bubble dark">
          <el-icon :size="18"><Money /></el-icon>
        </div>
        <div>
          <div class="stat-label">总合同金额</div>
          <div class="stat-value">¥ {{ stats.totalAmount.toLocaleString() }}</div>
        </div>
      </button>
      <button class="stat-pill-card" @click="filters.status = 'active'; loadAll()">
        <div class="stat-icon icon-bubble yellow"><el-icon :size="18"><Clock /></el-icon></div>
        <div>
          <div class="stat-label">进行中</div>
          <div class="stat-value">{{ stats.active }}</div>
        </div>
      </button>
      <button class="stat-pill-card" @click="filters.status = 'done'; loadAll()">
        <div class="stat-icon icon-bubble green"><el-icon :size="18"><Plus /></el-icon></div>
        <div>
          <div class="stat-label">已完成</div>
          <div class="stat-value">{{ stats.done }}</div>
        </div>
      </button>
      <button class="stat-pill-card" @click="customerDrawer = true">
        <div class="stat-icon icon-bubble blue"><el-icon :size="18"><User /></el-icon></div>
        <div>
          <div class="stat-label">合作客户</div>
          <div class="stat-value">{{ customers.length }}</div>
        </div>
        <span class="stat-action">查看/删除 →</span>
      </button>
    </div>

    <!-- 工具栏 -->
    <div class="toolbar">
      <el-button type="primary" size="large" :icon="Plus" @click="openCreate">新建项目</el-button>
      <el-input v-model="filters.search" placeholder="搜索项目名或编号" :prefix-icon="Search"
        clearable style="width: 240px;" @keyup.enter="loadAll" @clear="loadAll" />
      <el-select v-model="filters.status" placeholder="状态" clearable style="width: 140px;" @change="loadAll">
        <el-option v-for="o in statusOptions" :key="o.value" :label="o.label" :value="o.value" />
      </el-select>
      <el-button :icon="User" @click="customerDrawer = true">客户档案</el-button>
      <div style="flex: 1;"></div>
      <div class="view-toggle">
        <button :class="{ active: viewMode === 'grid' }" @click="viewMode = 'grid'">
          <el-icon><Grid /></el-icon>
        </button>
        <button :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'">
          <el-icon><List /></el-icon>
        </button>
      </div>
    </div>

    <!-- 卡片网格视图 -->
    <div v-if="viewMode === 'grid'" v-loading="loading" class="project-grid">
      <div v-for="p in projects" :key="p.id" class="project-card" @click="openEdit(p)">
        <div class="card-top">
          <span class="card-code">{{ p.code }}</span>
          <span class="card-status-tag"
            :style="{ background: statusMeta(p.status).bg, color: statusMeta(p.status).color }">
            {{ statusMeta(p.status).label }}
          </span>
        </div>

        <div class="card-name">{{ p.name }}</div>

        <div class="card-customer">
          <el-icon :size="13"><User /></el-icon>
          <span>{{ customerOf(p.customer_id)?.name || '未关联客户' }}</span>
        </div>

        <div class="card-progress">
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: (p.progress_percent || 0) + '%' }"></div>
          </div>
          <span class="progress-text">{{ p.progress_percent || 0 }}%</span>
        </div>

        <div class="card-footer">
          <span v-if="p.contract_amount" class="card-amount">¥ {{ Number(p.contract_amount).toLocaleString() }}</span>
          <span v-else class="card-amount-empty">未设报价</span>
          <span v-if="p.project_type" class="card-type"
            :style="{ background: projectTypeColor(p.project_type) + '20', color: projectTypeColor(p.project_type) }">
            {{ projectTypeLabel(p.project_type) }}
          </span>
        </div>
      </div>

      <div v-if="!projects.length && !loading" class="empty-grid">
        <div class="empty-illustration">📁</div>
        <div class="empty-title">暂无项目</div>
        <div class="empty-sub">点击右上角"新建项目"添加</div>
      </div>
    </div>

    <!-- 列表视图 -->
    <el-table v-else :data="projects" v-loading="loading" stripe @row-click="openEdit">
      <el-table-column prop="code" label="编号" width="120" />
      <el-table-column prop="name" label="项目名称" min-width="200" />
      <el-table-column label="客户" width="160">
        <template #default="{ row }">{{ customerOf(row.customer_id)?.name || '—' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <span class="card-status-tag"
            :style="{ background: statusMeta(row.status).bg, color: statusMeta(row.status).color }">
            {{ statusMeta(row.status).label }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="进度" width="200">
        <template #default="{ row }">
          <el-progress :percentage="row.progress_percent || 0" :stroke-width="8" />
        </template>
      </el-table-column>
      <el-table-column label="金额" width="140">
        <template #default="{ row }">
          <span v-if="row.contract_amount">¥ {{ Number(row.contract_amount).toLocaleString() }}</span>
          <span v-else style="color: var(--text-muted);">—</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button link type="danger" @click.stop="archive(row)">归档</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 编辑抽屉：项目 + 客户合一 -->
    <el-drawer v-model="drawerVisible" :title="isEdit ? '编辑项目' : '新建项目'" size="560px">
      <div class="drawer-body">
        <!-- 项目信息 -->
        <div class="form-section">
          <div class="form-section-title">项目信息</div>
          <el-form :model="form" label-width="92px" label-position="left">
            <el-form-item label="项目名称" required>
              <el-input v-model="form.name" placeholder="如：ABC 公司官网改版" />
            </el-form-item>
            <el-form-item label="项目类型">
              <el-select v-model="form.project_type" clearable filterable allow-create
                style="width: 100%;"
                placeholder="选择或输入新类型（设置 → 业务分类 可批量管理）">
                <el-option v-for="o in projectTypeOptions" :key="o.value"
                  :label="o.label" :value="o.value">
                  <span class="type-dot" :style="{ background: o.color }"></span>
                  {{ o.label }}
                </el-option>
              </el-select>
            </el-form-item>
            <el-form-item label="状态">
              <el-radio-group v-model="form.status">
                <el-radio-button v-for="o in statusOptions" :key="o.value" :value="o.value">
                  {{ o.label }}
                </el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="优先级">
              <el-radio-group v-model="form.priority">
                <el-radio-button value="low">低</el-radio-button>
                <el-radio-button value="medium">中</el-radio-button>
                <el-radio-button value="high">高</el-radio-button>
                <el-radio-button value="urgent">紧急</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="开始日期">
              <el-date-picker v-model="form.start_date" value-format="YYYY-MM-DD" style="width: 100%;" />
            </el-form-item>
            <el-form-item label="预计结束">
              <el-date-picker v-model="form.planned_end_date" value-format="YYYY-MM-DD" style="width: 100%;" />
            </el-form-item>
            <el-form-item label="合同金额">
              <el-input-number v-model="form.contract_amount" :precision="2" :min="0" style="width: 100%;" controls-position="right" />
            </el-form-item>
            <el-form-item label="预估成本">
              <el-input-number v-model="form.estimated_cost" :precision="2" :min="0" style="width: 100%;" controls-position="right" />
            </el-form-item>
            <el-form-item label="进度">
              <el-slider v-model="form.progress_percent" :max="100" show-input />
            </el-form-item>
            <el-form-item label="项目说明">
              <el-input v-model="form.description" type="textarea" :rows="3" placeholder="项目背景、关键交付物、注意事项..." />
            </el-form-item>
          </el-form>
        </div>

        <!-- 客户信息（嵌入式）-->
        <div class="form-section">
          <div class="form-section-title">
            客户信息
            <div class="customer-mode-toggle">
              <button :class="{ active: customerMode === 'existing' }"
                @click="onCustomerModeChange('existing')">选择已有</button>
              <button :class="{ active: customerMode === 'new' }"
                @click="onCustomerModeChange('new')">+ 新建客户</button>
            </div>
          </div>

          <el-form label-width="92px" label-position="left">
            <!-- 已有客户 -->
            <template v-if="customerMode === 'existing'">
              <el-form-item label="选择客户">
                <el-select v-model="form.customer_id" clearable filterable
                  placeholder="搜索客户名"
                  style="width: 100%;" @change="onCustomerSelect">
                  <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
                </el-select>
              </el-form-item>

              <!-- 显示已选客户的卡片 -->
              <div v-if="form.customer_id" class="customer-preview">
                <div class="customer-pre-head">
                  <div class="customer-pre-name">{{ customerOf(form.customer_id)?.name }}</div>
                  <span class="customer-pre-type">
                    {{ customerOf(form.customer_id)?.type === 'company' ? '公司' : '个人' }}
                  </span>
                </div>
                <div class="customer-pre-row" v-if="customerOf(form.customer_id)?.tax_id">
                  <span class="key">税号</span>
                  <span class="val">{{ customerOf(form.customer_id)?.tax_id }}</span>
                </div>
                <div class="customer-pre-row" v-if="customerOf(form.customer_id)?.billing_email">
                  <span class="key">开票邮箱</span>
                  <span class="val">{{ customerOf(form.customer_id)?.billing_email }}</span>
                </div>
                <div class="customer-pre-row" v-if="customerOf(form.customer_id)?.billing_phone">
                  <span class="key">联系电话</span>
                  <span class="val">{{ customerOf(form.customer_id)?.billing_phone }}</span>
                </div>
                <div class="customer-pre-hint">编辑下方字段会同步更新此客户档案</div>
              </div>
            </template>

            <!-- 客户表单（已选或新建都展示） -->
            <template v-if="customerMode === 'new' || (customerMode === 'existing' && form.customer_id)">
              <el-form-item label="客户名称" :required="customerMode === 'new'">
                <el-input v-model="customerForm.name" placeholder="公司名 / 个人姓名" />
              </el-form-item>
              <el-form-item label="类型">
                <el-radio-group v-model="customerForm.type">
                  <el-radio-button value="company">公司</el-radio-button>
                  <el-radio-button value="individual">个人</el-radio-button>
                </el-radio-group>
              </el-form-item>
              <el-form-item label="联系电话">
                <el-input v-model="customerForm.billing_phone" />
              </el-form-item>
              <el-form-item label="开票邮箱">
                <el-input v-model="customerForm.billing_email" />
              </el-form-item>
              <el-form-item label="税号">
                <el-input v-model="customerForm.tax_id" />
              </el-form-item>
              <el-form-item label="付款偏好">
                <el-select v-model="customerForm.payment_preference" clearable style="width: 100%;">
                  <el-option label="对公转账" value="bank_transfer" />
                  <el-option label="支付宝" value="alipay" />
                  <el-option label="微信" value="wechat" />
                  <el-option label="现金" value="cash" />
                  <el-option label="其他" value="other" />
                </el-select>
              </el-form-item>
              <el-form-item label="备注">
                <el-input v-model="customerForm.notes" type="textarea" :rows="2" />
              </el-form-item>
            </template>
          </el-form>
        </div>
      </div>

      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" size="large" @click="save">保存</el-button>
      </template>
    </el-drawer>

    <!-- 客户档案管理 Drawer -->
    <el-drawer v-model="customerDrawer" title="👥 客户档案" size="640px">
      <div style="margin-bottom: 12px; color: var(--text-muted); font-size: 12px;">
        共 {{ customers.length }} 位合作客户。删除会保留相关项目（仅解除关联）。
      </div>
      <el-table :data="customers" stripe>
        <el-table-column label="名称" min-width="160">
          <template #default="{ row }">
            <strong>{{ row.name }}</strong>
            <span v-if="row.short_name" style="color: var(--text-muted); margin-left: 4px;">
              ({{ row.short_name }})
            </span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            {{ row.type === 'company' ? '公司' : '个人' }}
          </template>
        </el-table-column>
        <el-table-column label="电话" width="140">
          <template #default="{ row }">{{ row.billing_phone || '—' }}</template>
        </el-table-column>
        <el-table-column label="关联项目" width="100">
          <template #default="{ row }">
            {{ projects.filter(p => p.customer_id === row.id).length }} 个
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="danger" :icon="Delete" @click="deleteCustomer(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<style scoped>
/* 顶部统计 */
.top-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 20px;
}

.stat-pill-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  transition: all 0.15s;
  text-align: left;
  font-family: var(--font-sans);
  position: relative;
}

.stat-pill-card:hover {
  border-color: var(--text-muted);
  transform: translateY(-2px);
  box-shadow: var(--shadow-floating);
}

.stat-action {
  position: absolute;
  bottom: 6px;
  right: 12px;
  font-size: 10px;
  color: var(--accent-orange);
  opacity: 0;
  transition: opacity 0.15s;
}
.stat-pill-card:hover .stat-action { opacity: 1; }

.stat-icon { width: 38px; height: 38px; }

.stat-label { font-size: 12px; color: var(--text-muted); }
.stat-value { font-size: 20px; font-weight: 700; color: var(--text-primary); margin-top: 2px; }

/* 工具栏 */
.toolbar {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 16px;
}

.view-toggle {
  display: flex;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.view-toggle button {
  width: 36px; height: 36px;
  background: transparent; border: none; cursor: pointer;
  color: var(--text-muted);
  display: flex; align-items: center; justify-content: center;
}
.view-toggle button.active { background: var(--bg-dark-card); color: white; }

/* 项目卡片网格 */
.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.project-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px;
  cursor: pointer;
  transition: all 0.15s;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.project-card:hover {
  border-color: var(--text-muted);
  transform: translateY(-2px);
  box-shadow: var(--shadow-floating);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-code {
  font-size: 11px;
  color: var(--text-muted);
  font-family: 'SF Mono', monospace;
  letter-spacing: 0.5px;
}

.card-status-tag {
  padding: 3px 10px;
  border-radius: var(--radius-pill);
  font-size: 11px;
  font-weight: 600;
}

.card-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 42px;
}

.card-customer {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-secondary);
}

.card-progress {
  display: flex;
  align-items: center;
  gap: 10px;
}

.progress-bar {
  flex: 1;
  height: 6px;
  background: var(--bg-card-soft);
  border-radius: var(--radius-pill);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent-yellow) 0%, var(--accent-orange) 100%);
  border-radius: var(--radius-pill);
  transition: width 0.3s;
}

.progress-text {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 600;
  min-width: 30px;
  text-align: right;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 8px;
  border-top: 1px solid var(--border-light);
}

.card-amount {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.card-amount-empty {
  font-size: 12px;
  color: var(--text-muted);
}

.card-type {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  font-weight: 600;
}

.type-dot {
  display: inline-block;
  width: 8px; height: 8px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}

.empty-grid {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px 20px;
  color: var(--text-muted);
}
.empty-illustration { font-size: 48px; margin-bottom: 12px; }
.empty-title { font-size: 14px; font-weight: 600; color: var(--text-secondary); }
.empty-sub { font-size: 12px; margin-top: 4px; }

/* Drawer 内部 */
.drawer-body {
  padding: 0 4px;
}

.form-section {
  background: var(--bg-card-soft);
  border-radius: var(--radius-md);
  padding: 16px 16px 4px;
  margin-bottom: 16px;
}

.form-section-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.customer-mode-toggle {
  display: flex;
  gap: 4px;
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  padding: 2px;
}

.customer-mode-toggle button {
  padding: 4px 10px;
  font-size: 11px;
  border: none;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  color: var(--text-muted);
  font-weight: 500;
}
.customer-mode-toggle button.active {
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
}

.customer-preview {
  background: white;
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  margin: -6px 0 12px;
  border: 1px solid var(--border-light);
}

.customer-pre-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.customer-pre-name { font-size: 14px; font-weight: 700; }

.customer-pre-type {
  font-size: 11px;
  background: var(--bg-card-soft);
  color: var(--text-secondary);
  padding: 2px 8px;
  border-radius: var(--radius-pill);
}

.customer-pre-row {
  display: flex;
  gap: 12px;
  font-size: 12px;
  padding: 2px 0;
}
.customer-pre-row .key { color: var(--text-muted); width: 64px; }
.customer-pre-row .val { color: var(--text-primary); }

.customer-pre-hint {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--border-light);
}
</style>
