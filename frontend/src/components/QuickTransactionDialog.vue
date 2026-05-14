<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/bridge'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible'])
const dialogVisible = computed({
  get: () => props.visible,
  set: (v) => emit('update:visible', v)
})

const accounts = ref([])
const categories = ref([])

const form = reactive({
  type: 'expense',
  amount: null,
  happened_at: new Date().toISOString().slice(0, 19),
  account_id: null,
  category_id: null,
  counterparty: '',
  description: ''
})

const filteredCategories = computed(() =>
  categories.value.filter(c => c.type === form.type)
)

async function loadOptions() {
  ;[accounts.value, categories.value] = await Promise.all([
    api.accountList({}),
    api.categoryList()
  ])
  // 默认选第一个公司账户
  if (!form.account_id && accounts.value.length) {
    form.account_id = accounts.value.find(a => a.book === 'company')?.id || accounts.value[0].id
  }
}

watch(dialogVisible, (v) => {
  if (v) {
    loadOptions()
    // 重置时间为现在
    form.happened_at = new Date().toISOString().slice(0, 19)
  }
})

// 切换类型时清空分类
watch(() => form.type, () => {
  form.category_id = null
})

async function save() {
  if (!form.amount || !form.account_id || !form.category_id) {
    ElMessage.warning('请填写金额、账户、分类')
    return
  }
  await api.transactionCreate({ ...form })
  ElMessage.success('已记账')
  dialogVisible.value = false
  // 重置
  form.amount = null
  form.counterparty = ''
  form.description = ''
  form.category_id = null
}

onMounted(loadOptions)
</script>

<template>
  <el-dialog v-model="dialogVisible" title="💰 记一笔" width="500px" :close-on-click-modal="false">
    <el-form :model="form" label-width="80px">
      <el-form-item label="类型">
        <el-radio-group v-model="form.type">
          <el-radio-button value="income">收入</el-radio-button>
          <el-radio-button value="expense">支出</el-radio-button>
          <el-radio-button value="transfer">转账</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="金额" required>
        <el-input-number v-model="form.amount" :precision="2" :min="0" size="large"
          style="width: 100%;" :controls="false" placeholder="0.00" />
      </el-form-item>
      <el-form-item label="账户" required>
        <el-select v-model="form.account_id" style="width: 100%;">
          <el-option v-for="a in accounts" :key="a.id"
            :label="`[${a.book === 'company' ? '公' : '私'}] ${a.name}`" :value="a.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="分类" required>
        <el-select v-model="form.category_id" style="width: 100%;">
          <el-option v-for="c in filteredCategories" :key="c.id" :label="c.name" :value="c.id">
            <span>{{ c.name }}</span>
            <el-tag v-if="c.deductible" size="small" type="success" style="margin-left: 8px;">可抵扣</el-tag>
          </el-option>
        </el-select>
      </el-form-item>
      <el-form-item label="时间">
        <el-date-picker v-model="form.happened_at" type="datetime"
          value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%;" />
      </el-form-item>
      <el-form-item label="对方">
        <el-input v-model="form.counterparty" placeholder="如：中国移动、客户名等（可选）" />
      </el-form-item>
      <el-form-item label="说明">
        <el-input v-model="form.description" type="textarea" :rows="2" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" size="large" @click="save">保存</el-button>
    </template>
  </el-dialog>
</template>
