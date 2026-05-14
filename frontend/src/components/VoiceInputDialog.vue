<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Microphone, VideoPause } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible'])

const dialogVisible = computed({
  get: () => props.visible,
  set: (v) => emit('update:visible', v)
})

const stage = ref('idle') // idle | recording | transcribing | classifying | preview
const transcript = ref('')
const classification = ref(null)
const audioBlob = ref(null)
const recorder = ref(null)
const stream = ref(null)

watch(dialogVisible, (v) => {
  if (!v) reset()
})

function reset() {
  stage.value = 'idle'
  transcript.value = ''
  classification.value = null
  audioBlob.value = null
  if (recorder.value && recorder.value.state !== 'inactive') recorder.value.stop()
  if (stream.value) stream.value.getTracks().forEach(t => t.stop())
}

async function startRecording() {
  try {
    stream.value = await navigator.mediaDevices.getUserMedia({ audio: true })
  } catch (e) {
    ElMessage.error('麦克风权限被拒绝，请在系统设置 → 隐私 → 麦克风 中开启')
    return
  }
  const chunks = []
  recorder.value = new MediaRecorder(stream.value, { mimeType: 'audio/webm' })
  recorder.value.ondataavailable = (e) => chunks.push(e.data)
  recorder.value.onstop = async () => {
    audioBlob.value = new Blob(chunks, { type: 'audio/webm' })
    stream.value?.getTracks().forEach(t => t.stop())
    await onRecordingComplete()
  }
  recorder.value.start()
  stage.value = 'recording'
}

function stopRecording() {
  if (recorder.value && recorder.value.state === 'recording') {
    recorder.value.stop()
  }
}

async function onRecordingComplete() {
  stage.value = 'transcribing'
  try {
    const base64 = await blobToBase64(audioBlob.value)
    const result = await api.voiceTranscribe(base64, 'webm')
    if (!result?.text) {
      ElMessage.warning('未识别到内容')
      stage.value = 'idle'
      return
    }
    transcript.value = result.text
    stage.value = 'classifying'
    const cls = await api.voiceClassify(transcript.value)
    classification.value = cls
    stage.value = 'preview'
  } catch (e) {
    stage.value = 'idle'
  }
}

async function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onloadend = () => resolve(reader.result.split(',')[1])
    reader.onerror = reject
    reader.readAsDataURL(blob)
  })
}

async function confirm() {
  try {
    await api.voiceArchive(transcript.value, classification.value)
    ElMessage.success('已归档')
    dialogVisible.value = false
  } catch (e) {
    // ai_service 已弹错
  }
}

const moduleLabels = {
  todo: '待办事项',
  customer_interaction: '客户联系记录',
  transaction: '财务交易',
  project_note: '项目笔记',
  idea: '灵感笔记',
  decision: '决策日志',
  unknown: '未分类'
}
</script>

<template>
  <el-dialog v-model="dialogVisible" title="语音录入" width="600px" :close-on-click-modal="false">
    <div class="voice-dialog">
      <!-- idle -->
      <div v-if="stage === 'idle'" class="stage idle">
        <p style="color: #909399; margin-bottom: 16px;">
          点击麦克风开始录音，再次点击结束。系统会自动转写并智能归档到对应模块。
        </p>
        <el-button type="primary" size="large" :icon="Microphone" round @click="startRecording">
          开始录音
        </el-button>
        <p class="hint">需要先在 设置 → AI 配置中心 配置 STT 与 LLM 供应商</p>
      </div>

      <!-- recording -->
      <div v-else-if="stage === 'recording'" class="stage recording">
        <div class="pulse"><el-icon :size="48"><Microphone /></el-icon></div>
        <p style="margin: 16px 0; color: #f56c6c; font-weight: 500;">录音中…</p>
        <el-button type="danger" size="large" :icon="VideoPause" round @click="stopRecording">
          结束录音
        </el-button>
      </div>

      <!-- transcribing -->
      <div v-else-if="stage === 'transcribing'" class="stage">
        <el-icon class="is-loading" :size="32"><Microphone /></el-icon>
        <p style="margin-top: 12px; color: #909399;">转写中……</p>
      </div>

      <!-- classifying -->
      <div v-else-if="stage === 'classifying'" class="stage">
        <p><strong>转写结果：</strong></p>
        <el-input v-model="transcript" type="textarea" :rows="4" />
        <p style="margin-top: 12px; color: #909399;">智能识别中……</p>
      </div>

      <!-- preview -->
      <div v-else-if="stage === 'preview'" class="stage">
        <div>
          <strong>转写文本</strong>
          <el-input v-model="transcript" type="textarea" :rows="3" style="margin-top: 6px;" />
        </div>
        <div style="margin-top: 16px;">
          <strong>归档目标</strong>
          <div class="classify-result" v-if="classification">
            <el-tag size="large" type="success">
              {{ moduleLabels[classification.target_module] || classification.target_module }}
            </el-tag>
            <span style="margin-left: 8px; color: #909399;">
              置信度 {{ Math.round((classification.confidence || 0) * 100) }}%
            </span>
          </div>
          <div v-if="classification?.fields" class="fields-preview">
            <div v-for="(v, k) in classification.fields" :key="k" class="field-row">
              <span class="field-key">{{ k }}：</span>
              <span class="field-value">{{ v }}</span>
            </div>
          </div>
          <div v-if="classification?.reason" style="margin-top: 8px; color: #909399; font-size: 12px;">
            理由：{{ classification.reason }}
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button v-if="stage === 'preview'" @click="reset">重录</el-button>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button v-if="stage === 'preview'" type="primary" @click="confirm">确认归档</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.voice-dialog { min-height: 200px; padding: 16px 0; }
.stage { display: flex; flex-direction: column; align-items: center; text-align: center; }
.stage.idle, .stage:not(.recording) { text-align: left; align-items: stretch; }
.idle { padding: 20px 0; align-items: center !important; text-align: center !important; }
.recording { padding: 30px 0; }
.hint { margin-top: 16px; color: #c0c4cc; font-size: 12px; }
.pulse {
  width: 100px; height: 100px; border-radius: 50%;
  background: #fef0f0; display: flex; align-items: center; justify-content: center;
  color: #f56c6c;
  animation: pulse 1.2s infinite;
}
@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.08); }
}
.classify-result { margin-top: 8px; }
.fields-preview {
  margin-top: 12px; padding: 12px; background: #f5f7fa; border-radius: 4px;
}
.field-row { padding: 4px 0; font-size: 13px; }
.field-key { color: #909399; }
.field-value { color: #303133; font-weight: 500; }
</style>
