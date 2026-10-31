/**
 * FDR SETU UNIFIED API CLIENT
 * Connects frontend screens directly to the FastAPI backend.
 * Implements token authentication, transparent 401 refresh with httpOnly cookies,
 * structured error envelopes with request_id, and typed REST methods.
 */

import type {
  Alert,
  AppSettings,
  Application,
  AuditEvent,
  BankContact,
  CaseDetail,
  ClearanceOut,
  ConfirmationOut,
  DecisionOut,
  DocumentOut,
  FieldExtract,
  Institution,
  Instrument,
  LabResults,
  LabRun,
  Note,
  OrderOut,
  Paginated,
  ReleaseCase,
  ReleaseItem,
  RuleItem,
  TrustedKey,
  UserSession,
} from './types'

export const API_BASE_URL =
  import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

export class ApiClientError extends Error {
  code: string
  details: Record<string, unknown>
  requestId: string
  status: number

  constructor(
    message: string,
    code: string = 'UNKNOWN_ERROR',
    details: Record<string, unknown> = {},
    requestId: string = '-',
    status: number = 500
  ) {
    super(message)
    this.name = 'ApiClientError'
    this.code = code
    this.details = details
    this.requestId = requestId
    this.status = status
  }
}

export class ApiClient {
  private accessToken: string | null = null
  private onUnauthorizedCallback: (() => void) | null = null
  private refreshPromise: Promise<string | null> | null = null

  constructor() {
    this.accessToken = localStorage.getItem('fdr_access_token')
  }

  setAccessToken(token: string | null) {
    this.accessToken = token
    if (token) {
      localStorage.setItem('fdr_access_token', token)
    } else {
      localStorage.removeItem('fdr_access_token')
    }
  }

  getAccessToken(): string | null {
    return this.accessToken
  }

  setOnUnauthorized(cb: () => void) {
    this.onUnauthorizedCallback = cb
  }

  private async parseError(response: Response): Promise<ApiClientError> {
    try {
      const data = await response.json()
      if (data && data.error) {
        return new ApiClientError(
          data.error.message || 'API request failed',
          data.error.code || 'API_ERROR',
          data.error.details || {},
          data.error.request_id || response.headers.get('x-request-id') || '-',
          response.status
        )
      }
      if (data && data.detail) {
        const msg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
        return new ApiClientError(
          msg,
          'VALIDATION_ERROR',
          {},
          response.headers.get('x-request-id') || '-',
          response.status
        )
      }
    } catch {
      // not a json response
    }
    return new ApiClientError(
      response.statusText || 'Network request failed',
      'HTTP_ERROR',
      {},
      response.headers.get('x-request-id') || '-',
      response.status
    )
  }

  private async tryRefreshToken(): Promise<string | null> {
    if (this.refreshPromise) return this.refreshPromise

    this.refreshPromise = (async () => {
      try {
        const resp = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: 'POST',
          credentials: 'include',
        })
        if (!resp.ok) {
          this.setAccessToken(null)
          return null
        }
        const data = await resp.json()
        const token = data.access_token
        this.setAccessToken(token)
        return token
      } catch {
        this.setAccessToken(null)
        return null
      } finally {
        this.refreshPromise = null
      }
    })()

    return this.refreshPromise
  }

  async request<T>(
    endpoint: string,
    options: RequestInit = {},
    isRetry = false
  ): Promise<T> {
    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`
    const headers = new Headers(options.headers || {})

    if (this.accessToken && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${this.accessToken}`)
    }

    if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }

    const config: RequestInit = {
      ...options,
      headers,
      credentials: 'include',
    }

    const response = await fetch(url, config)

    if (response.status === 401 && !isRetry && !endpoint.includes('/auth/login')) {
      const newToken = await this.tryRefreshToken()
      if (newToken) {
        return this.request<T>(endpoint, options, true)
      }
      if (this.onUnauthorizedCallback) {
        this.onUnauthorizedCallback()
      }
      throw new ApiClientError('Session expired. Please log in again.', 'UNAUTHORIZED', {}, '-', 401)
    }

    if (!response.ok) {
      throw await this.parseError(response)
    }

    if (response.status === 204) {
      return {} as T
    }

    const contentType = response.headers.get('content-type')
    if (contentType && contentType.includes('application/json')) {
      return response.json()
    }
    return response.blob() as unknown as T
  }

  // ==========================================
  // AUTH
  // ==========================================
  async login(email: string, password: string): Promise<{ access_token: string; user: UserSession }> {
    const res = await this.request<{
      access_token: string
      token_type: string
      user: {
        id: number
        name: string
        email: string
        role: string
        unit: string | null
        institution_id: number | null
      }
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    this.setAccessToken(res.access_token)
    return {
      access_token: res.access_token,
      user: {
        id: res.user.id,
        name: res.user.name,
        email: res.user.email,
        role: res.user.role as UserSession['role'],
        unit: res.user.unit,
        institutionId: res.user.institution_id,
      },
    }
  }

  async logout(): Promise<void> {
    try {
      await this.request('/auth/logout', { method: 'POST' })
    } finally {
      this.setAccessToken(null)
    }
  }

  async getCurrentUser(): Promise<UserSession> {
    const u = await this.request<{
      id: number
      name: string
      email: string
      role: string
      unit: string | null
      institution_id: number | null
    }>('/auth/me')
    return {
      id: u.id,
      name: u.name,
      email: u.email,
      role: u.role as UserSession['role'],
      unit: u.unit,
      institutionId: u.institution_id,
    }
  }

  // ==========================================
  // DASHBOARD & STATS
  // ==========================================
  async getDashboardCounts(): Promise<Record<string, number>> {
    return this.request<Record<string, number>>('/dashboard/counts')
  }

  // ==========================================
  // INSTRUMENTS
  // ==========================================
  async getInstruments(params?: {
    search?: string
    status?: string
    bank?: string
    institution_id?: number
    limit?: number
    offset?: number
  }): Promise<Paginated<Instrument>> {
    const q = new URLSearchParams()
    if (params?.search) q.set('search', params.search)
    if (params?.status && params.status !== 'all') q.set('status', params.status)
    if (params?.bank) q.set('bank', params.bank)
    if (params?.institution_id) q.set('institution_id', String(params.institution_id))
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<Instrument>>(`/instruments?${q.toString()}`)
  }

  async getInstrument(id: number | string): Promise<Instrument> {
    return this.request<Instrument>(`/instruments/${id}`)
  }

  async submitDepositRecord(payload: Record<string, unknown>): Promise<Instrument> {
    return this.request<Instrument>('/instruments', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async getInstrumentChain(id: number | string): Promise<Instrument[]> {
    return this.request<Instrument[]>(`/instruments/${id}/chain`)
  }

  async submitRenewal(id: number | string, payload: Record<string, unknown>): Promise<Instrument> {
    return this.request<Instrument>(`/instruments/${id}/renewal`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async runBankStatusCheck(id: number | string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/instruments/${id}/bank-status`, {
      method: 'POST',
    })
  }

  async runSealCheck(id: number | string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/instruments/${id}/seal-check`, {
      method: 'POST',
    })
  }

  async requestBankConfirmation(id: number | string, payload: Record<string, unknown>): Promise<ConfirmationOut> {
    return this.request<ConfirmationOut>(`/instruments/${id}/confirmation-request`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async recordBankConfirmationReply(id: number | string, payload: Record<string, unknown>): Promise<ConfirmationOut> {
    return this.request<ConfirmationOut>(`/instruments/${id}/confirmation-reply`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  // ==========================================
  // CASES & SCRUTINY
  // ==========================================
  async getCaseDetail(instrumentId: number | string): Promise<CaseDetail> {
    return this.request<CaseDetail>(`/cases/${instrumentId}`)
  }

  async runCaseChecks(instrumentId: number | string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/cases/${instrumentId}/checks`, {
      method: 'POST',
    })
  }

  async correctCaseField(
    instrumentId: number | string,
    fieldName: string,
    correctedValue: string,
    reason: string,
    documentId: number
  ): Promise<FieldExtract> {
    return this.request<FieldExtract>(`/cases/${instrumentId}/fields/${fieldName}/correct`, {
      method: 'POST',
      body: JSON.stringify({
        document_id: documentId,
        value: correctedValue,
        reason,
      }),
    })
  }

  async addCaseNote(
    instrumentId: number | string,
    body: string,
    kind: string = 'note'
  ): Promise<Note> {
    return this.request<Note>(`/cases/${instrumentId}/notes`, {
      method: 'POST',
      body: JSON.stringify({ body, kind }),
    })
  }

  async submitCaseDecision(
    instrumentId: number | string,
    decision: 'accept' | 'reject' | 'refer',
    reason: string
  ): Promise<DecisionOut> {
    return this.request<DecisionOut>(`/cases/${instrumentId}/decision`, {
      method: 'POST',
      body: JSON.stringify({ decision, reason }),
    })
  }

  async approveCaseDecision(
    instrumentId: number | string,
    reason?: string
  ): Promise<DecisionOut> {
    return this.request<DecisionOut>(`/cases/${instrumentId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ approver_reason: reason }),
    })
  }

  async getCaseTimeline(instrumentId: number | string): Promise<Array<Record<string, unknown>>> {
    return this.request<Array<Record<string, unknown>>>(`/cases/${instrumentId}/timeline`)
  }

  async getQueue(queueName: string, params?: { limit?: number; offset?: number }): Promise<Paginated<Instrument>> {
    const q = new URLSearchParams()
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<Instrument>>(`/queues/${queueName}?${q.toString()}`)
  }

  // ==========================================
  // ALERTS
  // ==========================================
  async getAlerts(params?: {
    instrument_id?: number
    status?: string
    severity?: string
    limit?: number
    offset?: number
  }): Promise<Paginated<Alert>> {
    const q = new URLSearchParams()
    if (params?.instrument_id) q.set('instrument_id', String(params.instrument_id))
    if (params?.status) q.set('status', params.status)
    if (params?.severity) q.set('severity', params.severity)
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<Alert>>(`/alerts?${q.toString()}`)
  }

  async acknowledgeAlert(alertId: number | string): Promise<Alert> {
    return this.request<Alert>(`/alerts/${alertId}/ack`, {
      method: 'POST',
      body: JSON.stringify({}),
    })
  }

  // ==========================================
  // DOCUMENTS
  // ==========================================
  async uploadDocument(
    ownerType: 'instrument' | 'application' | 'release_case',
    ownerId: number | string,
    kind: string,
    file: File
  ): Promise<{ document: DocumentOut; job_id?: number }> {
    const form = new FormData()
    form.append('owner_type', ownerType)
    form.append('owner_id', String(ownerId))
    form.append('kind', kind)
    form.append('file', file)

    return this.request<{ document: DocumentOut; job_id?: number }>('/documents', {
      method: 'POST',
      body: form,
    })
  }

  async getDocument(id: number | string): Promise<DocumentOut> {
    return this.request<DocumentOut>(`/documents/${id}`)
  }

  getDocumentPageUrl(id: number | string, page: number): string {
    return `${API_BASE_URL}/documents/${id}/pages/${page}.png`
  }

  getDocumentFileUrl(id: number | string): string {
    return `${API_BASE_URL}/documents/${id}/file`
  }

  // ==========================================
  // INSTITUTIONS & APPLICATIONS
  // ==========================================
  async getInstitutions(params?: { search?: string; limit?: number; offset?: number }): Promise<Paginated<Institution>> {
    const q = new URLSearchParams()
    if (params?.search) q.set('search', params.search)
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<Institution>>(`/institutions?${q.toString()}`)
  }

  async getInstitution(id: number | string): Promise<Institution> {
    return this.request<Institution>(`/institutions/${id}`)
  }

  async createInstitution(payload: Record<string, unknown>): Promise<Institution> {
    return this.request<Institution>('/institutions', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async getApplications(params?: { institution_id?: number; limit?: number; offset?: number }): Promise<Paginated<Application>> {
    const q = new URLSearchParams()
    if (params?.institution_id) q.set('institution_id', String(params.institution_id))
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<Application>>(`/applications?${q.toString()}`)
  }

  async createApplication(payload: Record<string, unknown>): Promise<Application> {
    return this.request<Application>('/applications', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  // ==========================================
  // RELEASE DESK
  // ==========================================
  async getReleaseCases(params?: { status?: string; limit?: number; offset?: number }): Promise<Paginated<ReleaseItem>> {
    const q = new URLSearchParams()
    if (params?.status) q.set('status', params.status)
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    return this.request<Paginated<ReleaseItem>>(`/release?${q.toString()}`)
  }

  async getReleaseCase(caseId: number | string): Promise<ReleaseCase> {
    return this.request<ReleaseCase>(`/release/${caseId}`)
  }

  async createReleaseRequest(payload: Record<string, unknown>): Promise<ReleaseItem> {
    return this.request<ReleaseItem>('/release', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async runReleasePrechecks(caseId: number | string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/release/${caseId}/prechecks`, {
      method: 'POST',
    })
  }

  async recordClearance(caseId: number | string, payload: Record<string, unknown>): Promise<ClearanceOut> {
    return this.request<ClearanceOut>(`/release/${caseId}/clearances`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async recordOrder(caseId: number | string, payload: Record<string, unknown>): Promise<OrderOut> {
    return this.request<OrderOut>(`/release/${caseId}/order`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async approveRelease(caseId: number | string, reason?: string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/release/${caseId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reason: reason || 'Release approved by second approver.' }),
    })
  }

  async dispatchReleaseInstruction(caseId: number | string): Promise<{ success: boolean; message: string }> {
    const res = await this.request<{ status: string; job_id?: number }>(`/release/${caseId}/send`, {
      method: 'POST',
    })
    return {
      success: true,
      message: `Instruction queued (Job ${res.job_id || 'dispatched'}).`,
    }
  }

  async replayReleaseInstruction(caseId: number | string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/release/${caseId}/replay`, {
      method: 'POST',
    })
  }

  async downloadReport(name: string, format: 'csv' | 'pdf' = 'csv'): Promise<void> {
    const token = this.getAccessToken()
    const res = await fetch(`${API_BASE_URL}/reports/${name}?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error(`Report generation failed: ${res.statusText}`)
    const blob = await res.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${name}.${format}`
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.URL.revokeObjectURL(url)
  }

  // ==========================================
  // RULES & SETTINGS
  // ==========================================
  async getRules(): Promise<RuleItem[]> {
    return this.request<RuleItem[]>('/rules')
  }

  async getRule(id: string): Promise<RuleItem> {
    return this.request<RuleItem>(`/rules/${id}`)
  }

  async setRuleStatus(id: string, status: string, reason: string): Promise<RuleItem> {
    return this.request<RuleItem>(`/rules/${id}/status`, {
      method: 'POST',
      body: JSON.stringify({ status, reason }),
    })
  }

  async getSettings(): Promise<AppSettings> {
    return this.request<AppSettings>('/admin/settings')
  }

  async updateSettings(patch: Partial<AppSettings>): Promise<AppSettings> {
    return this.request<AppSettings>('/admin/settings', {
      method: 'PUT',
      body: JSON.stringify(patch),
    })
  }

  // ==========================================
  // TRUSTED KEYS & BANK CONTACTS
  // ==========================================
  async getTrustedKeys(): Promise<TrustedKey[]> {
    return this.request<TrustedKey[]>('/admin/trusted-keys')
  }

  async addTrustedKey(payload: Record<string, unknown>): Promise<TrustedKey> {
    return this.request<TrustedKey>('/admin/trusted-keys', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async revokeTrustedKey(keyPk: string, reason: string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(`/admin/trusted-keys/${keyPk}/revoke`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    })
  }

  async getBankContacts(): Promise<BankContact[]> {
    return this.request<BankContact[]>('/admin/bank-contacts')
  }

  async addBankContact(payload: Record<string, unknown>): Promise<BankContact> {
    return this.request<BankContact>('/admin/bank-contacts', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  // ==========================================
  // USERS & AUDIT
  // ==========================================
  async getUsers(): Promise<Array<{ id: number; name: string; email: string; role: string; unit: string | null; active: boolean }>> {
    return this.request<Array<{ id: number; name: string; email: string; role: string; unit: string | null; active: boolean }>>('/admin/users')
  }

  async createUser(payload: Record<string, unknown>): Promise<{ id: number; email: string }> {
    return this.request<{ id: number; email: string }>('/admin/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async getAuditLogs(params?: { entity?: string; limit?: number; offset?: number }): Promise<Paginated<AuditEvent>> {
    const q = new URLSearchParams()
    if (params?.entity) q.set('entity', params.entity)
    if (params?.limit) q.set('limit', String(params.limit))
    if (params?.offset) q.set('offset', String(params.offset))
    // Fallback if audit log endpoint format is list vs paginated
    return this.request<Paginated<AuditEvent>>(`/audit/logs?${q.toString()}`)
  }

  // ==========================================
  // TEST LAB & REPORTS
  // ==========================================
  async triggerLabRun(): Promise<LabRun> {
    return this.request<LabRun>('/lab/run', { method: 'POST' })
  }

  async getLabResults(runId?: number): Promise<LabResults> {
    const q = runId ? `?run_id=${runId}` : ''
    return this.request<LabResults>(`/lab/results${q}`)
  }

  getReportDownloadUrl(name: string, format: 'csv' | 'pdf' = 'csv'): string {
    return `${API_BASE_URL}/reports/${name}?format=${format}`
  }
}

export const api = new ApiClient()
