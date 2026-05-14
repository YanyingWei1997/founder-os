<script setup>
import { onMounted, ref, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import api from '@/api/bridge'

const today = ref(null)
const monthly = ref({ series: [] })
const byProject = ref([])
const costStructure = ref([])

const monthlyChartRef = ref(null)
const costChartRef = ref(null)
let monthlyChart = null
let costChart = null

async function loadAll() {
  ;[today.value, monthly.value, byProject.value, costStructure.value] = await Promise.all([
    api.analyticsToday(),
    api.analyticsMonthly(6),
    api.analyticsByProject(),
    api.analyticsCostStructure()
  ])
  await nextTick()
  renderMonthlyChart()
  renderCostChart()
}

function renderMonthlyChart() {
  if (!monthlyChartRef.value) return
  if (!monthlyChart) monthlyChart = echarts.init(monthlyChartRef.value)

  const series = monthly.value.series
  monthlyChart.setOption({
    grid: { top: 30, right: 20, bottom: 30, left: 60 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['收入', '支出', '利润'], top: 0 },
    xAxis: { type: 'category', data: series.map(s => s.label) },
    yAxis: { type: 'value' },
    series: [
      {
        name: '收入',
        type: 'bar',
        data: series.map(s => Number(s.income)),
        itemStyle: { color: '#67c23a' }
      },
      {
        name: '支出',
        type: 'bar',
        data: series.map(s => Number(s.expense)),
        itemStyle: { color: '#f56c6c' }
      },
      {
        name: '利润',
        type: 'line',
        smooth: true,
        symbolSize: 8,
        data: series.map(s => Number(s.profit)),
        itemStyle: { color: '#409eff' },
        lineStyle: { width: 3 }
      }
    ]
  })
}

function renderCostChart() {
  if (!costChartRef.value) return
  if (!costChart) costChart = echarts.init(costChartRef.value)

  const data = costStructure.value
  if (!data.length) {
    costChart.setOption({
      graphic: {
        type: 'text',
        left: 'center', top: 'middle',
        style: { text: '本月暂无支出数据', fill: '#c0c4cc', fontSize: 14 }
      }
    })
    return
  }

  costChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: ¥{c} ({d}%)' },
    legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'middle' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['35%', '50%'],
      itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
      label: { show: true, formatter: '{b}\n¥{c}' },
      data: data.map(d => ({ name: d.name, value: Number(d.amount) }))
    }]
  })
}

window.addEventListener('resize', () => {
  monthlyChart?.resize()
  costChart?.resize()
})

onMounted(loadAll)
</script>

<template>
  <div>
    <!-- 今日 KPI -->
    <el-row :gutter="16">
      <el-col :span="4">
        <el-card shadow="hover">
          <div class="kpi-label">今日工时</div>
          <div class="kpi-value">{{ today?.total_hours || '0.00' }} <span class="unit">h</span></div>
          <div v-if="today?.ongoing_timers" class="kpi-extra">🔴 进行中</div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <div class="kpi-label">今日收入</div>
          <div class="kpi-value income">¥ {{ today?.income || '0.00' }}</div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <div class="kpi-label">今日支出</div>
          <div class="kpi-value expense">¥ {{ today?.expense || '0.00' }}</div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <div class="kpi-label">今日利润</div>
          <div class="kpi-value" :class="Number(today?.profit) >= 0 ? 'income' : 'expense'">
            ¥ {{ today?.profit || '0.00' }}
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="hourly-card">
          <div class="kpi-label">今日时薪</div>
          <div class="kpi-value hourly">
            ¥ {{ today?.hourly_rate || '0' }} <span class="unit">/h</span>
          </div>
          <div class="kpi-extra">净利润 ÷ 工作小时</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 月度趋势 -->
    <el-card shadow="never" style="margin-top: 16px;">
      <template #header>近 6 个月 — 收入 / 支出 / 利润</template>
      <div ref="monthlyChartRef" style="height: 320px;"></div>
    </el-card>

    <!-- 月度表 -->
    <el-card shadow="never" style="margin-top: 16px;">
      <template #header>月度明细</template>
      <el-table :data="monthly.series" stripe>
        <el-table-column prop="label" label="月份" width="120" />
        <el-table-column label="收入">
          <template #default="{ row }">¥ {{ row.income }}</template>
        </el-table-column>
        <el-table-column label="支出">
          <template #default="{ row }">¥ {{ row.expense }}</template>
        </el-table-column>
        <el-table-column label="利润">
          <template #default="{ row }">
            <span :class="Number(row.profit) >= 0 ? 'income' : 'expense'" style="font-weight: 600;">
              ¥ {{ row.profit }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="工时">
          <template #default="{ row }">{{ (row.minutes / 60).toFixed(1) }} h</template>
        </el-table-column>
        <el-table-column label="时薪">
          <template #default="{ row }">¥ {{ row.hourly_rate }}/h</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 项目时薪排行 + 成本结构 -->
    <el-row :gutter="16" style="margin-top: 16px;">
      <el-col :span="14">
        <el-card shadow="never">
          <template #header>项目盈利排行</template>
          <el-table :data="byProject" stripe>
            <el-table-column prop="code" label="编号" width="100" />
            <el-table-column prop="name" label="项目" min-width="160" />
            <el-table-column label="工时" width="100">
              <template #default="{ row }">{{ row.hours }} h</template>
            </el-table-column>
            <el-table-column label="收入" width="120">
              <template #default="{ row }"><span class="income">¥ {{ row.income }}</span></template>
            </el-table-column>
            <el-table-column label="支出" width="120">
              <template #default="{ row }"><span class="expense">¥ {{ row.expense }}</span></template>
            </el-table-column>
            <el-table-column label="时薪" width="120">
              <template #default="{ row }">
                <strong :class="Number(row.hourly_rate) >= 0 ? 'income' : 'expense'">
                  ¥ {{ row.hourly_rate }}/h
                </strong>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="10">
        <el-card shadow="never">
          <template #header>本月成本结构</template>
          <div ref="costChartRef" style="height: 320px;"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.kpi-label { font-size: 12px; color: #909399; }
.kpi-value {
  font-size: 22px; font-weight: 600; color: #303133;
  margin-top: 6px;
}
.kpi-value .unit { font-size: 12px; color: #909399; font-weight: 400; }
.kpi-value.income { color: #67c23a; }
.kpi-value.expense { color: #f56c6c; }
.kpi-value.hourly { color: #409eff; font-size: 28px; }
.kpi-extra { font-size: 11px; color: #c0c4cc; margin-top: 4px; }
.hourly-card { background: linear-gradient(135deg, #ecf5ff 0%, #fff 100%); }

.income { color: #67c23a; }
.expense { color: #f56c6c; }
</style>
