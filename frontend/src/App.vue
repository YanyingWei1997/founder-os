<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  HomeFilled, User, Folder, List, Money, Setting,
  Microphone, ChatRound, Stopwatch, TrendCharts, Bell,
  Reading, ArrowDown, EditPen
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import GlobalSearch from '@/components/GlobalSearch.vue'
import QuickAddDialog from '@/components/QuickAddDialog.vue'
import VoiceInputDialog from '@/components/VoiceInputDialog.vue'
import AIAssistantPanel from '@/components/AIAssistantPanel.vue'
import FloatingActions from '@/components/FloatingActions.vue'
import QuickTransactionDialog from '@/components/QuickTransactionDialog.vue'
import api from '@/api/bridge'

const route = useRoute()
const router = useRouter()

const menus = [
  { path: '/', title: '仪表盘', icon: HomeFilled, shortcut: '1' },
  { path: '/projects', title: '项目 & 客户', icon: Folder, shortcut: '2' },
  { path: '/todos', title: '待办事项', icon: List, shortcut: '3' },
  { path: '/timetrack', title: '打卡 / 工时', icon: Stopwatch, shortcut: '4' },
  { path: '/analytics', title: '盈利分析', icon: TrendCharts, shortcut: '5' },
  { path: '/finance', title: '财务管理', icon: Money, shortcut: '6' },
  { path: '/knowledge', title: '知识库', icon: Reading, shortcut: '7' }
]

const activePath = computed(() => route.path)
const activeTitle = computed(() => menus.find(m => m.path === activePath.value)?.title || '')
function go(path) { router.push(path) }

const voiceVisible = ref(false)
const quickAddVisible = ref(false)
const quickTxVisible = ref(false)
const assistantVisible = ref(false)

// 公司品牌信息 + 工作台卡片（均可自定义）
const companyNameZh = ref('公司管理')
const companyNameEn = ref('CompanyOS')
const companyLogoChar = ref('公')
const workbenchName = ref('你的工作台')
const workbenchSubtitle = ref('个人企业版')
const workbenchAvatarChar = ref('Y')
const statusEmoji = ref('🌟')
const statusLabel = ref('努力工作中')

async function loadBrand() {
  const [zh, en, ch, wn, ws, wa, se, sl] = await Promise.all([
    api.settingGet('company_name_zh', '公司管理'),
    api.settingGet('company_name_en', 'CompanyOS'),
    api.settingGet('company_logo_char', '公'),
    api.settingGet('workbench_name', '你的工作台'),
    api.settingGet('workbench_subtitle', '个人企业版'),
    api.settingGet('workbench_avatar_char', 'Y'),
    api.settingGet('user_status_emoji', '🌟'),
    api.settingGet('user_status_label', '努力工作中')
  ])
  companyNameZh.value = zh || '公司管理'
  companyNameEn.value = en || 'CompanyOS'
  companyLogoChar.value = (ch || '公').slice(0, 2)
  workbenchName.value = wn || '你的工作台'
  workbenchSubtitle.value = ws || '个人企业版'
  workbenchAvatarChar.value = (wa || 'Y').slice(0, 2)
  statusEmoji.value = se || '🌟'
  statusLabel.value = sl || '努力工作中'
}

// 状态预设
const statusOptions = [
  { emoji: '🌟', label: '努力工作中', color: '#fcc40e' },
  { emoji: '💪', label: '继续保持', color: '#10b981' },
  { emoji: '🎯', label: '深度专注', color: '#3b82f6' },
  { emoji: '🚀', label: '冲刺中', color: '#ef4444' },
  { emoji: '☕', label: '休息一下', color: '#a855f7' },
  { emoji: '🍵', label: '泡杯茶', color: '#f97316' },
  { emoji: '🍔', label: '吃饭中', color: '#eab308' },
  { emoji: '😴', label: '摸鱼时间', color: '#94a3b8' },
  { emoji: '🌱', label: '学习成长', color: '#22c55e' },
  { emoji: '🎨', label: '创作时间', color: '#ec4899' },
  { emoji: '🌙', label: '深夜加班', color: '#6366f1' },
  { emoji: '🏖', label: '休假中', color: '#06b6d4' },
]

const statusMenuVisible = ref(false)

async function setStatus(opt) {
  statusEmoji.value = opt.emoji
  statusLabel.value = opt.label
  await api.settingSet('user_status_emoji', opt.emoji)
  await api.settingSet('user_status_label', opt.label)
  statusMenuVisible.value = false
  ElMessage({ message: `${opt.emoji} ${opt.label}`, type: 'success', duration: 1500 })
}

async function customStatus() {
  statusMenuVisible.value = false
  try {
    const { value } = await ElMessageBox.prompt('输入自定义状态文字（前面可加 emoji）', '自定义状态', {
      inputValue: `${statusEmoji.value} ${statusLabel.value}`,
      inputPlaceholder: '例如：🏃 路上 / 📞 接电话'
    })
    if (!value) return
    const trimmed = value.trim()
    // 简单解析：首字符若为非汉字 / 非字母，当作 emoji
    const firstChar = Array.from(trimmed)[0] || '🌟'
    const isEmoji = !/[一-龥a-zA-Z]/.test(firstChar)
    const emoji = isEmoji ? firstChar : '🌟'
    const label = isEmoji ? trimmed.slice(firstChar.length).trim() : trimmed
    await setStatus({ emoji, label: label || '工作中' })
  } catch (_) {}
}

function goToSettings() { go('/settings') }

const greetings = ['你好，老板 👋', '欢迎回来 ✨', '今天也加油 🚀', '继续保持 💪']
const greeting = greetings[Math.floor(Date.now() / 86400000) % greetings.length]

const now = new Date()
const dateStr = `${now.getFullYear()} 年 ${now.getMonth() + 1} 月 ${now.getDate()} 日`

function onKeyDown(e) {
  if (!(e.metaKey || e.ctrlKey)) return
  if (e.shiftKey && e.key.toLowerCase() === 'v') {
    e.preventDefault(); voiceVisible.value = true; return
  }
  if (e.key.toLowerCase() === 'k') {
    e.preventDefault()
    document.querySelector('.global-search-input input')?.focus()
    return
  }
  if (e.key.toLowerCase() === 'n') {
    e.preventDefault(); quickAddVisible.value = true; return
  }
  if (e.key.toLowerCase() === 'j') {
    e.preventDefault(); assistantVisible.value = !assistantVisible.value; return
  }
  // ⌘+, （macOS 习惯）→ 设置
  if (e.key === ',') {
    e.preventDefault(); go('/settings'); return
  }
  const idx = parseInt(e.key, 10)
  if (idx >= 1 && idx <= 7) {
    e.preventDefault(); go(menus[idx - 1].path)
  }
}

function onOpenVoice() { voiceVisible.value = true }
function onOpenQuickTx() { quickTxVisible.value = true }
function onSettingsUpdated() { loadBrand() }

onMounted(() => {
  loadBrand()
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('open-voice', onOpenVoice)
  window.addEventListener('open-quick-transaction', onOpenQuickTx)
  window.addEventListener('settings-updated', onSettingsUpdated)
})
onUnmounted(() => {
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('open-voice', onOpenVoice)
  window.removeEventListener('open-quick-transaction', onOpenQuickTx)
  window.removeEventListener('settings-updated', onSettingsUpdated)
})
</script>

<template>
  <div class="app-shell">
    <!-- 左侧悬浮 sidebar -->
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-logo">{{ companyLogoChar }}</div>
        <div class="brand-name">
          <div class="brand-name-zh">{{ companyNameZh }}</div>
          <div class="brand-name-en">{{ companyNameEn }}</div>
        </div>
      </div>

      <nav class="nav">
        <button
          v-for="m in menus"
          :key="m.path"
          class="nav-item"
          :class="{ active: activePath === m.path }"
          @click="go(m.path)"
        >
          <el-icon :size="18"><component :is="m.icon" /></el-icon>
          <span class="nav-label">{{ m.title }}</span>
          <span v-if="activePath !== m.path" class="kbd">⌘{{ m.shortcut }}</span>
        </button>
      </nav>

      <div class="sidebar-footer">
        <!-- 状态胶囊 -->
        <el-popover
          v-model:visible="statusMenuVisible"
          placement="right-start"
          :width="200"
          trigger="click"
          popper-class="status-popover"
        >
          <template #reference>
            <button class="status-pill">
              <span class="status-emoji">{{ statusEmoji }}</span>
              <span class="status-text">{{ statusLabel }}</span>
              <el-icon class="status-arrow"><ArrowDown /></el-icon>
            </button>
          </template>
          <div class="status-menu">
            <div class="status-menu-title">心情 / 状态</div>
            <div class="status-grid">
              <button v-for="opt in statusOptions" :key="opt.label"
                class="status-opt"
                :class="{ active: opt.label === statusLabel }"
                @click="setStatus(opt)">
                <span class="opt-emoji">{{ opt.emoji }}</span>
                <span class="opt-label">{{ opt.label }}</span>
              </button>
            </div>
            <button class="status-custom" @click="customStatus">
              <el-icon><EditPen /></el-icon> 自定义状态
            </button>
          </div>
        </el-popover>

        <!-- 用户卡片（点击跳设置）-->
        <button class="user-card" @click="goToSettings" title="点击进入设置">
          <div class="user-avatar">{{ workbenchAvatarChar }}</div>
          <div class="user-info">
            <div class="user-name">{{ workbenchName }}</div>
            <div class="user-role">{{ workbenchSubtitle }}</div>
          </div>
          <el-icon class="card-arrow"><Setting /></el-icon>
        </button>
      </div>
    </aside>

    <!-- 主区域 -->
    <div class="main-wrap">
      <!-- 顶部欢迎栏 -->
      <header class="topbar">
        <div class="topbar-left">
          <div class="greeting">{{ greeting }}</div>
          <div class="greeting-sub">{{ dateStr }} · 当前在「{{ activeTitle }}」</div>
        </div>
        <div class="topbar-right">
          <GlobalSearch />
          <el-tooltip content="语音录入  ⌘⇧V" placement="bottom">
            <button class="icon-btn" @click="voiceVisible = true">
              <el-icon :size="18"><Microphone /></el-icon>
            </button>
          </el-tooltip>
          <el-tooltip content="AI 助手  ⌘J" placement="bottom">
            <button class="icon-btn" @click="assistantVisible = !assistantVisible">
              <el-icon :size="18"><ChatRound /></el-icon>
            </button>
          </el-tooltip>
          <el-tooltip content="通知" placement="bottom">
            <button class="icon-btn">
              <el-icon :size="18"><Bell /></el-icon>
            </button>
          </el-tooltip>
        </div>
      </header>

      <!-- 内容区 -->
      <main class="content">
        <router-view />
      </main>
    </div>

    <!-- 悬浮快捷动作 -->
    <FloatingActions
      @add-transaction="quickTxVisible = true"
      @voice="voiceVisible = true"
      @quick-add="quickAddVisible = true"
    />

    <!-- 全局弹层 -->
    <VoiceInputDialog v-model:visible="voiceVisible" />
    <QuickAddDialog v-model:visible="quickAddVisible" />
    <QuickTransactionDialog v-model:visible="quickTxVisible" />
    <AIAssistantPanel v-model:visible="assistantVisible" />
  </div>
</template>

<style>
.app-shell {
  height: 100vh;
  background: var(--bg-base);
  display: flex;
  padding: 12px;
  gap: 12px;
}

/* ========== 左侧 sidebar ========== */
.sidebar {
  width: 240px;
  background: var(--bg-sidebar);
  color: var(--text-on-dark);
  border-radius: var(--radius-xl);
  padding: 20px 14px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  box-shadow: var(--shadow-card);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 10px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  margin-bottom: 16px;
}

.brand-logo {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-sm);
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 16px;
  flex-shrink: 0;
}

.brand-name-zh {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 1px;
  color: white;
}

.brand-name-en {
  font-size: 11px;
  letter-spacing: 1.5px;
  color: rgba(255, 255, 255, 0.5);
  margin-top: 2px;
}

.nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 14px;
  background: transparent;
  border: none;
  cursor: pointer;
  border-radius: var(--radius-sm);
  color: rgba(255, 255, 255, 0.65);
  font-size: 13.5px;
  font-weight: 500;
  text-align: left;
  transition: all 0.15s;
  font-family: var(--font-sans);
}

.nav-item:hover {
  background: var(--bg-sidebar-hover);
  color: white;
}

.nav-item.active {
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(252, 196, 14, 0.3);
}

.nav-label { flex: 1; }

.kbd {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.3);
  font-family: 'SF Mono', monospace;
  letter-spacing: 0.5px;
}

.sidebar-footer {
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 状态胶囊 */
.status-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: var(--radius-pill);
  cursor: pointer;
  color: rgba(255, 255, 255, 0.85);
  font-size: 12.5px;
  font-family: var(--font-sans);
  width: 100%;
  transition: all 0.15s;
}
.status-pill:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.15);
}
.status-emoji {
  font-size: 16px;
  line-height: 1;
}
.status-text {
  flex: 1;
  text-align: left;
}
.status-arrow {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
}

/* 用户卡片（可点击）*/
.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-sm);
  background: rgba(255, 255, 255, 0.04);
  border: none;
  cursor: pointer;
  width: 100%;
  text-align: left;
  font-family: var(--font-sans);
  transition: all 0.15s;
}
.user-card:hover {
  background: rgba(255, 255, 255, 0.1);
}
.card-arrow {
  color: rgba(255, 255, 255, 0.4);
  font-size: 14px;
  flex-shrink: 0;
}
.user-card:hover .card-arrow {
  color: var(--accent-yellow);
  transform: rotate(45deg);
  transition: transform 0.3s;
}

.user-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--accent-yellow);
  color: var(--text-on-yellow);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  flex-shrink: 0;
}

.user-info { flex: 1; min-width: 0; }
.user-name {
  font-size: 13px;
  font-weight: 600;
  color: white;
}

.user-role {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
  margin-top: 2px;
}

/* 状态选择菜单（popover 内）*/
.status-menu {
  padding: 4px 0;
}
.status-menu-title {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 600;
  padding: 0 4px 8px;
}
.status-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
}
.status-opt {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: 12px;
  color: var(--text-primary);
  font-family: var(--font-sans);
  transition: all 0.15s;
}
.status-opt:hover {
  background: var(--bg-card-soft);
  border-color: var(--border-light);
}
.status-opt.active {
  background: var(--accent-yellow-soft);
  border-color: var(--accent-yellow);
  font-weight: 600;
}
.opt-emoji { font-size: 14px; }
.opt-label { font-size: 12px; }

.status-custom {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 8px;
  background: var(--bg-card-soft);
  border: 1px dashed var(--border-medium);
  border-radius: var(--radius-sm);
  margin-top: 8px;
  cursor: pointer;
  font-size: 12px;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  width: 100%;
}
.status-custom:hover {
  background: var(--accent-yellow-soft);
  color: var(--text-on-yellow);
  border-color: var(--accent-yellow);
}

/* ========== 主区 ========== */
.main-wrap {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--bg-panel);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-card);
  overflow: hidden;
}

.topbar {
  height: 84px;
  padding: 18px 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
  border-bottom: 1px solid var(--border-light);
}

.greeting {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.5px;
}

.greeting-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.icon-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--bg-card-soft);
  border: 1px solid var(--border-light);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: all 0.15s;
}

.icon-btn:hover {
  background: var(--bg-base-alt);
  color: var(--text-primary);
  transform: translateY(-1px);
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px 32px;
}
</style>
