<script setup>
import { ref } from 'vue'
import PromptLibrary from '@/components/PromptLibrary.vue'
import RetrospectiveLibrary from '@/components/RetrospectiveLibrary.vue'
import AssetLibrary from '@/components/AssetLibrary.vue'

const activeTab = ref('prompts')
</script>

<template>
  <div>
    <el-tabs v-model="activeTab" class="kb-tabs">
      <el-tab-pane name="prompts">
        <template #label><span class="tab-label">✨ 提示词库</span></template>
        <PromptLibrary />
      </el-tab-pane>
      <el-tab-pane name="assets">
        <template #label><span class="tab-label">🛠 工具与资源</span></template>
        <AssetLibrary />
      </el-tab-pane>
      <el-tab-pane name="retros">
        <template #label><span class="tab-label">🔍 项目复盘</span></template>
        <RetrospectiveLibrary />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.kb-tabs :deep(.el-tabs__header) {
  margin-bottom: 20px;
}
.tab-label { font-size: 14px; padding: 0 8px; }
</style>
