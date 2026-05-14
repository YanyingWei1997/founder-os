<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Edit } from '@element-plus/icons-vue'
import api from '@/api/bridge'

const monthSummary = ref({ income: '0', expense: '0', profit: '0' })
const goal = ref(50000)

async function loadGoal() {
  const stored = await api.settingGet('monthly_profit_goal', null)
  if (stored) goal.value = Number(stored)
}

async function loadMonth() {
  const now = new Date()
  monthSummary.value = await api.financeMonthlySummary(now.getFullYear(), now.getMonth() + 1)
}

async function changeGoal() {
  try {
    const { value } = await ElMessageBox.prompt('设定本月利润目标', '修改目标', {
      inputValue: String(goal.value),
      inputPattern: /^\d+(\.\d+)?$/,
      inputErrorMessage: '请输入数字'
    })
    goal.value = Number(value)
    await api.settingSet('monthly_profit_goal', goal.value)
    ElMessage.success('已保存')
  } catch (_) {}
}

const progress = computed(() => {
  const p = Number(monthSummary.value.profit) || 0
  return Math.max(0, Math.min(100, Math.round((p / goal.value) * 100)))
})

const profitNum = computed(() => Number(monthSummary.value.profit) || 0)

onMounted(() => { loadGoal(); loadMonth() })
defineExpose({ refresh: () => { loadGoal(); loadMonth() } })
</script>

<template>
  <div class="goal-card">
    <div class="goal-header">
      <div>
        <div class="goal-title">本月利润目标</div>
        <div class="goal-sub">保持稳定增长</div>
      </div>
      <button class="edit-btn" @click="changeGoal">
        <el-icon :size="13"><Edit /></el-icon>
      </button>
    </div>

    <div class="gauge-wrap">
      <svg viewBox="0 0 160 160" class="gauge">
        <!-- 背景圆 -->
        <circle cx="80" cy="80" r="68" stroke="#f0eee7" stroke-width="14"
          fill="none" />
        <!-- 进度圆 -->
        <circle cx="80" cy="80" r="68"
          stroke="url(#grad)" stroke-width="14"
          fill="none" stroke-linecap="round"
          :stroke-dasharray="68 * 2 * Math.PI"
          :stroke-dashoffset="68 * 2 * Math.PI * (1 - progress / 100)"
          transform="rotate(-90 80 80)"
          style="transition: stroke-dashoffset 0.6s;"
        />
        <defs>
          <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#fcc40e" />
            <stop offset="100%" stop-color="#f97316" />
          </linearGradient>
        </defs>
      </svg>
      <div class="gauge-center">
        <div class="goal-label">已达成</div>
        <div class="goal-percent">¥{{ profitNum.toLocaleString() }}</div>
        <div class="goal-target">/ ¥{{ goal.toLocaleString() }}</div>
      </div>
    </div>

    <div class="goal-foot">
      <span>{{ progress }}% 完成</span>
      <span class="change-link" @click="changeGoal">修改目标</span>
    </div>
  </div>
</template>

<style scoped>
.goal-card {
  background: white;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px 22px;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.goal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.goal-title { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.goal-sub { font-size: 11px; color: var(--text-muted); margin-top: 2px; }

.edit-btn {
  width: 28px; height: 28px;
  border-radius: 50%;
  background: var(--bg-card-soft);
  border: none;
  cursor: pointer;
  color: var(--text-secondary);
  display: flex; align-items: center; justify-content: center;
}
.edit-btn:hover { background: var(--accent-yellow); color: var(--text-on-yellow); }

.gauge-wrap {
  flex: 1;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 8px 0;
}

.gauge { width: 100%; max-width: 180px; }

.gauge-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.goal-label { font-size: 11px; color: var(--text-muted); }

.goal-percent {
  font-size: 22px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.5px;
  margin-top: 2px;
}

.goal-target {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.goal-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: var(--text-secondary);
  padding-top: 12px;
  border-top: 1px solid var(--border-light);
}

.change-link {
  color: var(--text-primary);
  cursor: pointer;
  font-weight: 600;
}
.change-link:hover { color: var(--accent-orange); }
</style>
