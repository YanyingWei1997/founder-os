<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/bridge'

const customers = ref([])
const loading = ref(false)
const drawerVisible = ref(false)
const isEdit = ref(false)
const filters = reactive({ search: '', pipeline_stage: null, importance_level: null })

const form = reactive({
  id: null,
  name: '',
  short_name: '',
  type: 'company',
  importance_level: 'B',
  industry: '',
  pipeline_stage: 'lead',
  source: '',
  website: '',
  address: '',
  payment_preference: null,
  tax_id: '',
  billing_email: '',
  notes: ''
})

const pipelineOptions = [
  { value: 'lead', label: '线索' },
  { value: 'qualified', label: '意向' },
  { value: 'negotiating', label: '谈判' },
  { value: 'won', label: '成交' },
  { value: 'active', label: '合作中' },
  { value: 'dormant', label: '沉睡' },
  { value: 'lost', label: '流失' }
]

const pipelineColor = {
  lead: 'info', qualified: '', negotiating: 'warning',
  won: 'success', active: 'success', dormant: 'info', lost: 'danger'
}

async function load() {
  loading.value = true
  try {
    const params = { search: filters.search || undefined }
    if (filters.pipeline_stage) params.pipeline_stage = filters.pipeline_stage
    if (filters.importance_level) params.importance_level = filters.importance_level
    customers.value = await api.customerList(params)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  isEdit.value = false
  Object.assign(form, { id: null, name: '', short_name: '', type: 'company',
    importance_level: 'B', industry: '', pipeline_stage: 'lead', source: '',
    website: '', address: '', payment_preference: null, tax_id: '', billing_email: '', notes: '' })
  drawerVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  Object.assign(form, row)
  drawerVisible.value = true
}

async function save() {
  if (!form.name) {
    ElMessage.warning('请填写客户名称')
    return
  }
  const payload = { ...form }
  delete payload.id
  if (isEdit.value) {
    await api.customerUpdate(form.id, payload)
    ElMessage.success('已更新')
  } else {
    await api.customerCreate(payload)
    ElMessage.success('已创建')
  }
  drawerVisible.value = false
  load()
}

async function archive(row) {
  await api.customerArchive(row.id)
  ElMessage.success('已归档')
  load()
}

onMounted(load)
</script>

<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">
        <el-icon><Plus /></el-icon>新建客户
      </el-button>
      <el-input v-model="filters.search" placeholder="搜索名称" clearable style="width: 200px;"
        @keyup.enter="load" @clear="load" />
      <el-select v-model="filters.pipeline_stage" placeholder="阶段" clearable style="width: 140px;" @change="load">
        <el-option v-for="o in pipelineOptions" :key="o.value" :label="o.label" :value="o.value" />
      </el-select>
      <el-select v-model="filters.importance_level" placeholder="重要性" clearable style="width: 120px;" @change="load">
        <el-option label="A 类" value="A" />
        <el-option label="B 类" value="B" />
        <el-option label="C 类" value="C" />
      </el-select>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-table :data="customers" v-loading="loading" stripe border>
      <el-table-column prop="name" label="名称" min-width="180">
        <template #default="{ row }">
          <strong>{{ row.name }}</strong>
          <span v-if="row.short_name" style="color: #909399;">（{{ row.short_name }}）</span>
        </template>
      </el-table-column>
      <el-table-column prop="importance_level" label="级别" width="80">
        <template #default="{ row }">
          <el-tag :type="row.importance_level === 'A' ? 'danger' : row.importance_level === 'B' ? 'warning' : 'info'">
            {{ row.importance_level }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="pipeline_stage" label="阶段" width="100">
        <template #default="{ row }">
          <el-tag :type="pipelineColor[row.pipeline_stage]" size="small">
            {{ pipelineOptions.find(o => o.value === row.pipeline_stage)?.label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="industry" label="行业" width="120" />
      <el-table-column prop="source" label="来源" width="120" />
      <el-table-column prop="billing_email" label="发票邮箱" min-width="180" />
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="归档后可在已归档中找回" @confirm="archive(row)">
            <template #reference>
              <el-button link type="danger">归档</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-drawer v-model="drawerVisible" :title="isEdit ? '编辑客户' : '新建客户'" size="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="简称">
          <el-input v-model="form.short_name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-radio-group v-model="form.type">
            <el-radio value="company">公司</el-radio>
            <el-radio value="individual">个人</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="重要性">
          <el-radio-group v-model="form.importance_level">
            <el-radio-button value="A">A</el-radio-button>
            <el-radio-button value="B">B</el-radio-button>
            <el-radio-button value="C">C</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="销售阶段">
          <el-select v-model="form.pipeline_stage" style="width: 100%;">
            <el-option v-for="o in pipelineOptions" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="行业">
          <el-input v-model="form.industry" />
        </el-form-item>
        <el-form-item label="客户来源">
          <el-input v-model="form.source" placeholder="如：朋友介绍、官网、活动" />
        </el-form-item>
        <el-form-item label="网站">
          <el-input v-model="form.website" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="付款偏好">
          <el-select v-model="form.payment_preference" clearable style="width: 100%;">
            <el-option label="对公转账" value="bank_transfer" />
            <el-option label="支付宝" value="alipay" />
            <el-option label="微信" value="wechat" />
            <el-option label="现金" value="cash" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="税号">
          <el-input v-model="form.tax_id" />
        </el-form-item>
        <el-form-item label="发票邮箱">
          <el-input v-model="form.billing_email" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.notes" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>
