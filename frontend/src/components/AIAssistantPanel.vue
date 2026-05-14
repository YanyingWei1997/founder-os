<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Promotion, Delete } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible'])
const drawerVisible = computed({
  get: () => props.visible,
  set: (v) => emit('update:visible', v)
})

const messages = ref([])
const input = ref('')
const sending = ref(false)
const conversationId = ref(null)
const listRef = ref(null)

async function loadHistory() {
  if (conversationId.value) {
    const msgs = await api.aiAssistantHistory(conversationId.value)
    messages.value = msgs
  }
}

watch(drawerVisible, (v) => {
  if (v) loadHistory()
})

async function send() {
  if (!input.value.trim() || sending.value) return
  const userMsg = { role: 'user', content: input.value }
  messages.value.push(userMsg)
  const question = input.value
  input.value = ''
  sending.value = true
  await scrollBottom()

  try {
    const result = await api.aiAssistantAsk(question, conversationId.value)
    if (result?.conversation_id) conversationId.value = result.conversation_id
    messages.value.push({ role: 'assistant', content: result?.reply || '（无响应）' })
    await scrollBottom()
  } finally {
    sending.value = false
  }
}

async function clearChat() {
  messages.value = []
  conversationId.value = null
}

async function scrollBottom() {
  await nextTick()
  if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight
}

const suggestions = [
  '本月收支怎么样？',
  '哪些客户超过30天没联系？',
  '今天有几条待办？',
  '哪些项目快到期了？'
]
</script>

<template>
  <el-drawer v-model="drawerVisible" title="AI 助手" size="420px" :with-header="true">
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
        <span style="font-size: 16px; font-weight: 600;">🤖 AI 助手</span>
        <el-tooltip content="清空对话"><el-button :icon="Delete" link @click="clearChat" /></el-tooltip>
      </div>
    </template>

    <div class="assistant-body">
      <div ref="listRef" class="msg-list">
        <div v-if="messages.length === 0" class="empty-state">
          <p>问我关于你公司数据的任何问题：</p>
          <div class="suggestions">
            <div v-for="s in suggestions" :key="s" class="suggestion" @click="input = s">{{ s }}</div>
          </div>
          <p style="margin-top: 24px; color: #c0c4cc; font-size: 12px;">
            需要先在 设置 → AI 配置中心 配置 LLM 供应商
          </p>
        </div>
        <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
          <div class="msg-bubble">{{ m.content }}</div>
        </div>
        <div v-if="sending" class="msg assistant">
          <div class="msg-bubble loading">思考中…</div>
        </div>
      </div>

      <div class="input-row">
        <el-input
          v-model="input"
          type="textarea"
          :rows="2"
          placeholder="输入问题，回车发送，Shift+回车换行"
          resize="none"
          @keydown.enter.exact.prevent="send"
        />
        <el-button type="primary" :icon="Promotion" :loading="sending" @click="send" />
      </div>
    </div>
  </el-drawer>
</template>

<style scoped>
.assistant-body {
  display: flex; flex-direction: column; height: 100%;
}
.msg-list {
  flex: 1; overflow-y: auto; padding: 4px 4px 16px;
}
.empty-state {
  color: #909399; text-align: center; padding: 32px 0;
}
.suggestions {
  margin-top: 16px; display: flex; flex-direction: column; gap: 6px;
}
.suggestion {
  padding: 8px 12px; background: #f5f7fa; border-radius: 4px;
  cursor: pointer; font-size: 13px; color: #606266;
}
.suggestion:hover { background: #ecf5ff; color: #409eff; }
.msg {
  display: flex; margin-bottom: 12px;
}
.msg.user { justify-content: flex-end; }
.msg.assistant { justify-content: flex-start; }
.msg-bubble {
  max-width: 80%; padding: 10px 14px; border-radius: 10px;
  font-size: 13px; line-height: 1.5; white-space: pre-wrap;
}
.msg.user .msg-bubble { background: #409eff; color: white; }
.msg.assistant .msg-bubble { background: #f5f7fa; color: #303133; }
.msg-bubble.loading { font-style: italic; color: #909399; }
.input-row {
  display: flex; gap: 8px; padding-top: 12px;
  border-top: 1px solid #e4e7ed;
}
.input-row .el-button { height: auto; align-self: stretch; }
</style>
