<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/bridge'

import TodayTimerCard from '@/components/TodayTimerCard.vue'
import MiniCalendar from '@/components/MiniCalendar.vue'
import MonthGoalCard from '@/components/MonthGoalCard.vue'
import ProjectsHabitList from '@/components/ProjectsHabitList.vue'
import UpcomingTodos from '@/components/UpcomingTodos.vue'

const router = useRouter()

function go(path, query) {
  router.push(query ? { path, query } : { path })
}
</script>

<template>
  <div class="dashboard">
    <!-- 顶部双栏：今日打卡 + 月历 -->
    <div class="row-top">
      <TodayTimerCard class="col-today" />
      <MiniCalendar class="col-cal" />
    </div>

    <!-- 中部双栏：本月目标 + 项目列表 -->
    <div class="row-mid">
      <MonthGoalCard class="col-goal" />
      <ProjectsHabitList class="col-projects" />
    </div>

    <!-- 底部：7 日待办 -->
    <UpcomingTodos />
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.row-top {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(320px, 1fr);
  gap: 16px;
}

.row-mid {
  display: grid;
  grid-template-columns: minmax(0, 320px) minmax(0, 1fr);
  gap: 16px;
  min-height: 320px;
}
</style>
