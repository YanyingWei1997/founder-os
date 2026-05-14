<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/bridge'

const route = useRoute()
const activeTab = ref(route.query.tab || 'transactions')
const accounts = ref([])
const categories = ref([])
const transactions = ref([])
const receivables = ref([])
const customers = ref([])
const projects = ref([])

// 交易表单
const txDrawer = ref(false)
const txForm = reactive({
  type: 'expense',
  amount: null,
  happened_at: new Date().toISOString().slice(0, 19),
  account_id: null,
  category_id: null,
  counterparty: '',
  customer_id: null,
  project_id: null,
  description: '',
  is_reimbursable: false,
  reimbursement_status: 'none'
})

// 账户表单
const accDrawer = ref(false)
const accForm = reactive({
  name: '', type: 'bank_card', book: 'company',
  account_number: '', initial_balance: 0, notes: ''
})

// 应收应付表单
const recvDrawer = ref(false)
const recvForm = reactive({
  type: 'receivable', customer_id: null, supplier_name: '', project_id: null,
  amount_total: null, amount_paid: 0, due_date: null, expected_pay_date: null,
  description: ''
})

async function loadAll() {
  ;[accounts.value, categories.value, transactions.value, receivables.value, customers.value, projects.value] =
    await Promise.all([
      api.accountList({}),
      api.categoryList(),
      api.transactionList({}),
      api.receivableList({}),
      api.customerList({}),
      api.projectList({})
    ])
}

function categoryName(id) { return categories.value.find(c => c.id === id)?.name || '-' }
function accountName(id) { return accounts.value.find(a => a.id === id)?.name || '-' }
function customerName(id) { return customers.value.find(c => c.id === id)?.name || '-' }

async function saveTx() {
  if (!txForm.amount || !txForm.account_id || !txForm.category_id) {
    ElMessage.warning('请填写金额、账户、分类')
    return
  }
  await api.transactionCreate({ ...txForm })
  ElMessage.success('已记账')
  txDrawer.value = false
  loadAll()
}

async function saveAcc() {
  if (!accForm.name) {
    ElMessage.warning('请填写账户名')
    return
  }
  await api.accountCreate({ ...accForm })
  ElMessage.success('已创建账户')
  accDrawer.value = false
  loadAll()
}

async function saveRecv() {
  if (!recvForm.amount_total || !recvForm.due_date) {
    ElMessage.warning('请填写金额和到期日')
    return
  }
  await api.receivableCreate({ ...recvForm })
  ElMessage.success('已创建')
  recvDrawer.value = false
  loadAll()
}

const txTypeColor = { income: 'success', expense: 'danger', transfer: 'info' }
const recvStatusColor = { pending: 'info', overdue: 'danger', partial: 'warning', settled: 'success', written_off: '' }

onMounted(loadAll)
</script>

<template>
  <el-tabs v-model="activeTab">
    <!-- 交易流水 -->
    <el-tab-pane label="交易流水" name="transactions">
      <div class="toolbar">
        <el-button type="primary" @click="txDrawer = true"><el-icon><Plus /></el-icon>记一笔</el-button>
        <el-button @click="loadAll">刷新</el-button>
      </div>
      <el-table :data="transactions" stripe border>
        <el-table-column label="时间" width="160">
          <template #default="{ row }">{{ row.happened_at?.slice(0, 16).replace('T', ' ') }}</template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="txTypeColor[row.type]" size="small">
              {{ {income: '收入', expense: '支出', transfer: '转账'}[row.type] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="120">
          <template #default="{ row }">
            <span :class="row.type">¥ {{ row.amount }}</span>
          </template>
        </el-table-column>
        <el-table-column label="账户" width="140">
          <template #default="{ row }">{{ accountName(row.account_id) }}</template>
        </el-table-column>
        <el-table-column label="分类" width="140">
          <template #default="{ row }">{{ categoryName(row.category_id) }}</template>
        </el-table-column>
        <el-table-column label="对方" width="140">
          <template #default="{ row }">
            <span v-if="row.customer_id">{{ customerName(row.customer_id) }}</span>
            <span v-else>{{ row.counterparty || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="180" />
      </el-table>
    </el-tab-pane>

    <!-- 账户 -->
    <el-tab-pane label="账户" name="accounts">
      <div class="toolbar">
        <el-button type="primary" @click="accDrawer = true"><el-icon><Plus /></el-icon>新建账户</el-button>
      </div>
      <el-table :data="accounts" stripe border>
        <el-table-column prop="name" label="名称" min-width="160" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            {{ {bank_card:'银行卡', alipay:'支付宝', wechat_pay:'微信', cash:'现金', credit_card:'信用卡', other:'其他'}[row.type] }}
          </template>
        </el-table-column>
        <el-table-column label="账本" width="80">
          <template #default="{ row }">
            <el-tag :type="row.book === 'company' ? 'primary' : 'info'" size="small">
              {{ row.book === 'company' ? '公司' : '个人' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="当前余额" width="140">
          <template #default="{ row }">¥ {{ row.current_balance }}</template>
        </el-table-column>
        <el-table-column prop="account_number" label="账号" min-width="120" />
        <el-table-column prop="notes" label="备注" min-width="160" />
      </el-table>
    </el-tab-pane>

    <!-- 分类 -->
    <el-tab-pane label="收支分类" name="categories">
      <el-table :data="categories" stripe border>
        <el-table-column prop="name" label="名称" min-width="160" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.type === 'income' ? 'success' : 'danger'" size="small">
              {{ row.type === 'income' ? '收入' : '支出' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="可抵扣" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.deductible" type="success" size="small">可抵扣</el-tag>
            <span v-else style="color: #ccc;">—</span>
          </template>
        </el-table-column>
        <el-table-column label="月度预算" width="120">
          <template #default="{ row }">{{ row.budget_monthly || '—' }}</template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <!-- 应收应付 -->
    <el-tab-pane label="应收应付" name="receivables">
      <div class="toolbar">
        <el-button type="primary" @click="recvDrawer = true"><el-icon><Plus /></el-icon>新建应收/应付</el-button>
      </div>
      <el-table :data="receivables" stripe border>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="row.type === 'receivable' ? 'success' : 'danger'" size="small">
              {{ row.type === 'receivable' ? '应收' : '应付' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="对方" width="160">
          <template #default="{ row }">
            <span v-if="row.customer_id">{{ customerName(row.customer_id) }}</span>
            <span v-else>{{ row.supplier_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="总额" width="120">
          <template #default="{ row }">¥ {{ row.amount_total }}</template>
        </el-table-column>
        <el-table-column label="已支付" width="120">
          <template #default="{ row }">¥ {{ row.amount_paid }}</template>
        </el-table-column>
        <el-table-column prop="due_date" label="到期日" width="120" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="recvStatusColor[row.status]" size="small">{{
              {pending:'未到期', overdue:'逾期', partial:'部分支付', settled:'已结清', written_off:'坏账'}[row.status]
            }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="180" />
      </el-table>
    </el-tab-pane>

    <!-- 交易 Drawer -->
    <el-drawer v-model="txDrawer" title="记一笔" size="450px">
      <el-form :model="txForm" label-width="100px">
        <el-form-item label="类型">
          <el-radio-group v-model="txForm.type">
            <el-radio-button value="income">收入</el-radio-button>
            <el-radio-button value="expense">支出</el-radio-button>
            <el-radio-button value="transfer">转账</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="金额" required>
          <el-input-number v-model="txForm.amount" :precision="2" :min="0" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="时间">
          <el-date-picker v-model="txForm.happened_at" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="账户" required>
          <el-select v-model="txForm.account_id" style="width: 100%;">
            <el-option v-for="a in accounts" :key="a.id" :label="`[${a.book === 'company' ? '公' : '私'}] ${a.name}`" :value="a.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="分类" required>
          <el-select v-model="txForm.category_id" style="width: 100%;">
            <el-option-group v-for="t in ['income', 'expense']" :key="t" :label="t === 'income' ? '收入分类' : '支出分类'">
              <el-option v-for="c in categories.filter(x => x.type === t)" :key="c.id" :label="c.name" :value="c.id" />
            </el-option-group>
          </el-select>
        </el-form-item>
        <el-form-item label="对方名称">
          <el-input v-model="txForm.counterparty" placeholder="非客户也可填，如中国移动" />
        </el-form-item>
        <el-form-item label="关联客户">
          <el-select v-model="txForm.customer_id" clearable filterable style="width: 100%;">
            <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联项目">
          <el-select v-model="txForm.project_id" clearable filterable style="width: 100%;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="可报销">
          <el-switch v-model="txForm.is_reimbursable" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="txForm.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="txDrawer = false">取消</el-button>
        <el-button type="primary" @click="saveTx">保存</el-button>
      </template>
    </el-drawer>

    <!-- 账户 Drawer -->
    <el-drawer v-model="accDrawer" title="新建账户" size="400px">
      <el-form :model="accForm" label-width="100px">
        <el-form-item label="名称" required><el-input v-model="accForm.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="accForm.type" style="width: 100%;">
            <el-option label="银行卡" value="bank_card" />
            <el-option label="支付宝" value="alipay" />
            <el-option label="微信" value="wechat_pay" />
            <el-option label="现金" value="cash" />
            <el-option label="信用卡" value="credit_card" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="账本">
          <el-radio-group v-model="accForm.book">
            <el-radio-button value="company">公司</el-radio-button>
            <el-radio-button value="personal">个人</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="账号尾号"><el-input v-model="accForm.account_number" /></el-form-item>
        <el-form-item label="期初余额">
          <el-input-number v-model="accForm.initial_balance" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="accForm.notes" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="accDrawer = false">取消</el-button>
        <el-button type="primary" @click="saveAcc">保存</el-button>
      </template>
    </el-drawer>

    <!-- 应收应付 Drawer -->
    <el-drawer v-model="recvDrawer" title="新建应收/应付" size="450px">
      <el-form :model="recvForm" label-width="100px">
        <el-form-item label="类型">
          <el-radio-group v-model="recvForm.type">
            <el-radio-button value="receivable">应收</el-radio-button>
            <el-radio-button value="payable">应付</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="recvForm.type === 'receivable'" label="客户">
          <el-select v-model="recvForm.customer_id" filterable style="width: 100%;">
            <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-else label="供应商">
          <el-input v-model="recvForm.supplier_name" />
        </el-form-item>
        <el-form-item label="关联项目">
          <el-select v-model="recvForm.project_id" clearable filterable style="width: 100%;">
            <el-option v-for="p in projects" :key="p.id" :label="`${p.code} ${p.name}`" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="总额" required>
          <el-input-number v-model="recvForm.amount_total" :precision="2" :min="0" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="到期日" required>
          <el-date-picker v-model="recvForm.due_date" value-format="YYYY-MM-DD" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="承诺支付日">
          <el-date-picker v-model="recvForm.expected_pay_date" value-format="YYYY-MM-DD" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="recvForm.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recvDrawer = false">取消</el-button>
        <el-button type="primary" @click="saveRecv">保存</el-button>
      </template>
    </el-drawer>
  </el-tabs>
</template>

<style scoped>
.income { color: #67c23a; font-weight: 600; }
.expense { color: #f56c6c; font-weight: 600; }
.transfer { color: #909399; font-weight: 600; }
</style>
