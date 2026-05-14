/**
 * Pywebview Bridge API 客户端封装。
 *
 * 设计：
 * - 等待 window.pywebview 就绪（首次加载有 ~50ms 延迟）
 * - 统一错误处理：API 返回 {error: ...} 时抛错，方便业务层 try/catch
 * - 非 pywebview 环境（浏览器开发）走 mock，便于纯前端调试
 */

import { ElMessage } from 'element-plus'

const isPywebview = typeof window !== 'undefined' && navigator.userAgent.toLowerCase().includes('pywebview')
const useMock = !isPywebview && !window.pywebview

let pywebviewReady = null

function waitForPywebview() {
  if (pywebviewReady) return pywebviewReady
  pywebviewReady = new Promise((resolve) => {
    if (window.pywebview?.api) {
      resolve()
      return
    }
    const handler = () => {
      window.removeEventListener('pywebviewready', handler)
      resolve()
    }
    window.addEventListener('pywebviewready', handler)
    // 兜底：轮询 1 秒
    let tries = 0
    const timer = setInterval(() => {
      if (window.pywebview?.api || tries++ > 20) {
        clearInterval(timer)
        resolve()
      }
    }, 50)
  })
  return pywebviewReady
}

async function callApi(method, ...args) {
  if (useMock) {
    console.warn(`[mock] ${method}`, args)
    return mockApi(method, args)
  }
  await waitForPywebview()
  if (!window.pywebview?.api?.[method]) {
    throw new Error(`Bridge API 不存在方法：${method}`)
  }
  const result = await window.pywebview.api[method](...args)
  if (result && typeof result === 'object' && 'error' in result) {
    ElMessage.error(`${method}: ${result.error}`)
    throw new Error(result.error)
  }
  return result
}

function mockApi(method, _args) {
  if (method === 'ping') return { status: 'ok', message: 'mock' }
  if (method === 'dashboard_stats') {
    return {
      active_projects: 0,
      total_customers: 0,
      pending_todos: 0,
      today_due_todos: 0,
      overdue_todos: 0,
      month_income: '0',
      month_expense: '0',
      month_profit: '0',
      receivable_pending: '0',
    }
  }
  if (method.endsWith('_list')) return []
  if (method.endsWith('_create') || method.endsWith('_update')) return { id: 1, mock: true }
  return null
}

export const api = {
  // ---- Dashboard ----
  dashboardStats: () => callApi('dashboard_stats'),

  // ---- Customers ----
  customerList: (filters) => callApi('customer_list', filters || {}),
  customerGet: (id) => callApi('customer_get', id),
  customerCreate: (data) => callApi('customer_create', data),
  customerUpdate: (id, data) => callApi('customer_update', id, data),
  customerArchive: (id) => callApi('customer_archive', id),
  customerDelete: (id) => callApi('customer_delete', id),
  contactList: (customerId) => callApi('contact_list', customerId),
  contactCreate: (customerId, data) => callApi('contact_create', customerId, data),
  interactionList: (customerId, limit) => callApi('interaction_list', customerId, limit || 50),
  interactionCreate: (customerId, data) => callApi('interaction_create', customerId, data),

  // ---- Projects ----
  projectList: (filters) => callApi('project_list', filters || {}),
  projectGet: (id) => callApi('project_get', id),
  projectCreate: (data) => callApi('project_create', data),
  projectUpdate: (id, data) => callApi('project_update', id, data),
  projectArchive: (id) => callApi('project_archive', id),
  milestoneList: (projectId) => callApi('milestone_list', projectId),
  milestoneCreate: (projectId, data) => callApi('milestone_create', projectId, data),
  deliverableList: (projectId) => callApi('deliverable_list', projectId),
  deliverableCreate: (projectId, data) => callApi('deliverable_create', projectId, data),

  // ---- Todos ----
  todoList: (filters) => callApi('todo_list', filters || {}),
  todoGet: (id) => callApi('todo_get', id),
  todoCreate: (data) => callApi('todo_create', data),
  todoUpdate: (id, data) => callApi('todo_update', id, data),
  todoComplete: (id) => callApi('todo_complete', id),
  todoPostpone: (id, newDueDate) => callApi('todo_postpone', id, newDueDate),
  todoDelete: (id) => callApi('todo_delete', id),
  todoCalendar: (year, month) => callApi('todo_calendar', year, month),
  todoUpcoming: (days) => callApi('todo_upcoming', days || 7),

  // ---- Finance ----
  accountList: (filters) => callApi('account_list', filters || {}),
  accountCreate: (data) => callApi('account_create', data),
  categoryList: (type) => callApi('category_list', type),
  categoryCreate: (data) => callApi('category_create', data),
  transactionList: (filters) => callApi('transaction_list', filters || {}),
  transactionCreate: (data) => callApi('transaction_create', data),
  receivableList: (filters) => callApi('receivable_list', filters || {}),
  receivableCreate: (data) => callApi('receivable_create', data),
  financeMonthlySummary: (year, month) => callApi('finance_monthly_summary', year, month),

  // ---- Settings ----
  settingGet: (key, def) => callApi('setting_get', key, def),
  settingSet: (key, value) => callApi('setting_set', key, value),
  settingList: (category) => callApi('setting_list', category),
  settingListGrouped: () => callApi('setting_list_grouped'),

  // ---- AI Credentials ----
  aiCredentialList: () => callApi('ai_credential_list'),
  aiCredentialCreate: (data) => callApi('ai_credential_create', data),
  aiCredentialUpdate: (id, data) => callApi('ai_credential_update', id, data),
  aiCredentialDelete: (id) => callApi('ai_credential_delete', id),
  aiCredentialTest: (id) => callApi('ai_credential_test', id),
  aiProviderCatalog: () => callApi('ai_provider_catalog'),
  aiCredentialFromPreset: (presetKey, apiKey) => callApi('ai_credential_from_preset', presetKey, apiKey),
  aiCredentialFromCompany: (companyId, apiKey, model, endpoint, capability) =>
    callApi('ai_credential_from_company', companyId, apiKey, model, endpoint || null, capability || 'llm'),

  // ---- Voice ----
  voiceTranscribe: (base64, format) => callApi('voice_transcribe', base64, format),
  voiceClassify: (text) => callApi('voice_classify', text),
  voiceArchive: (text, classification) => callApi('voice_archive', text, classification),

  // ---- AI Assistant ----
  aiAssistantAsk: (question, conversationId) => callApi('ai_assistant_ask', question, conversationId),
  aiAssistantHistory: (conversationId) => callApi('ai_assistant_history', conversationId),

  // ---- AI Autocomplete ----
  aiAutocomplete: (entity, partial) => callApi('ai_autocomplete', entity, partial),

  // ---- AI 智能提取承诺 ----
  aiExtractCommitments: (text, context) => callApi('ai_extract_commitments', text, context || null),
  aiCommitTodos: (commitments, customerId) => callApi('ai_commit_todos', commitments, customerId || null),

  // ---- 提示词库 ----
  promptList: (filters) => callApi('prompt_list', filters || {}),
  promptGet: (id) => callApi('prompt_get', id),
  promptCreate: (data) => callApi('prompt_create', data),
  promptUpdate: (id, data) => callApi('prompt_update', id, data),
  promptDelete: (id) => callApi('prompt_delete', id),
  promptToggleFavorite: (id) => callApi('prompt_toggle_favorite', id),
  promptRender: (id, values) => callApi('prompt_render', id, values || {}),
  promptCategories: () => callApi('prompt_categories'),
  promptCategoryCounts: () => callApi('prompt_category_counts'),

  // ---- 项目复盘 ----
  retroList: (projectId) => callApi('retro_list', projectId || null),
  retroGet: (id) => callApi('retro_get', id),
  retroCreate: (data) => callApi('retro_create', data),
  retroUpdate: (id, data) => callApi('retro_update', id, data),
  retroDelete: (id) => callApi('retro_delete', id),
  retroGenerateSummary: (id) => callApi('retro_generate_summary', id),

  // ---- 项目类型字典 ----
  projectTypeList: () => callApi('project_type_list'),
  projectTypeCreate: (data) => callApi('project_type_create', data),
  projectTypeBatchCreate: (text) => callApi('project_type_batch_create', text),
  projectTypeUpdate: (id, data) => callApi('project_type_update', id, data),
  projectTypeDelete: (id) => callApi('project_type_delete', id),

  // ---- 工具与资源 ----
  assetList: (filters) => callApi('asset_list', filters || {}),
  assetGet: (id) => callApi('asset_get', id),
  assetCreate: (data) => callApi('asset_create', data),
  assetUpdate: (id, data) => callApi('asset_update', id, data),
  assetDelete: (id) => callApi('asset_delete', id),
  assetToggleFavorite: (id) => callApi('asset_toggle_favorite', id),
  assetTouch: (id) => callApi('asset_touch', id),
  assetOpenUrl: (url) => callApi('asset_open_url', url),
  assetCategories: () => callApi('asset_categories'),

  // ---- Time Tracking (打卡) ----
  timeGetActive: () => callApi('time_get_active'),
  timeStart: (data) => callApi('time_start', data),
  timeStop: (entryId) => callApi('time_stop', entryId),
  timeManualAdd: (data) => callApi('time_manual_add', data),
  timeUpdate: (id, data) => callApi('time_update', id, data),
  timeDelete: (id) => callApi('time_delete', id),
  timeList: (filters) => callApi('time_list', filters || {}),
  timeSummaryToday: () => callApi('time_summary_today'),
  timeSummaryByTask: (dateFrom, dateTo) => callApi('time_summary_by_task', dateFrom, dateTo),

  // ---- Analytics (盈利分析) ----
  analyticsToday: () => callApi('analytics_today'),
  analyticsMonthly: (months) => callApi('analytics_monthly', months || 6),
  analyticsByProject: () => callApi('analytics_by_project'),
  analyticsCostStructure: (year, month) => callApi('analytics_cost_structure', year, month),
}

export default api
