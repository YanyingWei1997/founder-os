<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { User, Folder, List, Money, ChatRound } from '@element-plus/icons-vue'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible'])
const dialogVisible = computed({
  get: () => props.visible,
  set: (v) => emit('update:visible', v)
})

const router = useRouter()

const options = [
  { key: 'todo', label: '新建待办', icon: List, route: '/todos', desc: '快速添加一条待办事项' },
  { key: 'customer', label: '新建客户', icon: User, route: '/customers', desc: '录入新客户档案' },
  { key: 'project', label: '新建项目', icon: Folder, route: '/projects', desc: '开启一个新项目' },
  { key: 'transaction', label: '记一笔账', icon: Money, route: '/finance', desc: '录入收入或支出' },
  { key: 'voice', label: '语音录入', icon: ChatRound, route: null, desc: '用语音说一句话自动归档' }
]

function pick(opt) {
  dialogVisible.value = false
  if (opt.key === 'voice') {
    // 触发语音弹窗（事件总线）
    window.dispatchEvent(new CustomEvent('open-voice'))
  } else {
    router.push({ path: opt.route, query: { action: 'new' } })
  }
}
</script>

<template>
  <el-dialog v-model="dialogVisible" title="快添加" width="480px">
    <div class="quick-add-grid">
      <div v-for="opt in options" :key="opt.key" class="quick-card" @click="pick(opt)">
        <el-icon :size="24"><component :is="opt.icon" /></el-icon>
        <div class="card-text">
          <div class="card-title">{{ opt.label }}</div>
          <div class="card-desc">{{ opt.desc }}</div>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<style scoped>
.quick-add-grid { display: flex; flex-direction: column; gap: 8px; }
.quick-card {
  display: flex; align-items: center; gap: 12px;
  padding: 14px 16px; border: 1px solid #e4e7ed; border-radius: 6px;
  cursor: pointer; transition: all 0.15s;
}
.quick-card:hover { background: #ecf5ff; border-color: #409eff; }
.card-text { flex: 1; }
.card-title { font-weight: 500; color: #303133; }
.card-desc { font-size: 12px; color: #909399; margin-top: 2px; }
</style>
