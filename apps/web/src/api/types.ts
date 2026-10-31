/**
 * FDR SETU API TYPES
 * Derived from OpenAPI 3.1 specification for services/api.
 */

import type { components } from './schema'

export type Schemas = components['schemas']

// Core Enums
export type Role = Schemas['Role']
export type LifecycleStatus = Schemas['LifecycleStatus']
export type DecisionStatus = Schemas['DecisionStatus']
export type ConfirmationStatus = Schemas['ConfirmationStatus']
export type PriorityLevel = Schemas['Severity']
export type ProcessingStatus = Schemas['ProcessingStatus']
export type Route = Schemas['Route']

// User Session
export interface UserSession {
  id: number
  name: string
  email: string
  role: Role
  unit?: string | null
  institutionId?: number | null
  institutionName?: string
}

// Entities
export type Instrument = Schemas['InstrumentOut']
export type CaseDetail = Schemas['CaseOut']
export type DocumentOut = Schemas['DocumentOut']
export type FieldExtract = Schemas['FieldExtractOut']
export type RuleCheckResult = Schemas['CheckResultOut']
export type SealCheck = Schemas['SealCheckOut']
export type LetterResult = Schemas['LetterResultOut']
export type ConfirmationOut = Schemas['ConfirmationOut']
export type Note = Schemas['NoteOut']
export type DecisionOut = Schemas['DecisionOut']

export type ReleaseCase = Schemas['ReleaseDetailOut']
export type ReleaseItem = Schemas['ReleaseOut']
export type ClearanceOut = Schemas['ClearanceOut']
export type OrderOut = Schemas['OrderOut']

export type Alert = Schemas['AlertOut']
export type Institution = Schemas['InstitutionOut']
export type Application = Schemas['ApplicationOut']
export type AuditEvent = Schemas['AuditOut']
export type RuleItem = Schemas['RuleOut']
export type AppSettings = Schemas['AppSettings']
export type TrustedKey = Schemas['TrustedKeyOut']
export type BankContact = Schemas['BankContactOut']
export type LabRun = Schemas['LabRunOut']
export type LabResults = Schemas['LabResultsOut']

// Pagination
export interface Paginated<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

// Queue Item
export interface QueueItem {
  id: number
  institution_id: number
  number: string
  bank: string
  principal: number // paise
  review_priority: PriorityLevel | null
  priority_reasons: Array<{ rule_id: string; points: number; reason: string }>
  review_wait: string | null
  created_at: string
}

// Error Envelope
export interface ApiErrorEnvelope {
  error: {
    code: string
    message: string
    details: Record<string, unknown>
    request_id: string
  }
}
