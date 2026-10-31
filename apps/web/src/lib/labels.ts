/**
 * Plain-English words for every code the API sends. Screens never show raw codes like
 * `release_requested`; they call `label()` or render a <StatusPill>.
 */

export type Tone = 'good' | 'attention' | 'problem' | 'progress' | 'neutral'

interface Entry {
  label: string
  tone: Tone
}

const e = (label: string, tone: Tone = 'neutral'): Entry => ({ label, tone })

const ENTRIES: Record<string, Entry> = {
  // Deposit life (LifecycleStatus)
  active: e('Active', 'good'),
  expiring: e('Maturing soon', 'attention'),
  matured: e('Matured', 'problem'),
  renewed: e('Renewed'),
  release_requested: e('Release requested', 'progress'),
  cleared: e('Cleared for release', 'progress'),
  released: e('Released', 'good'),
  closed: e('Closed'),

  // Review decision (DecisionStatus / Decision)
  undecided: e('Awaiting review', 'attention'),
  accepted: e('Accepted', 'good'),
  returned: e('Sent back', 'attention'),
  rejected: e('Rejected', 'problem'),
  accept: e('Accept', 'good'),
  return: e('Send back', 'attention'),
  hold: e('Hold', 'attention'),
  refer: e('Refer', 'progress'),
  reject: e('Reject', 'problem'),

  // Reading the uploaded documents (ProcessingStatus)
  uploaded: e('Submitted', 'progress'),
  extracting: e('Reading documents', 'progress'),
  needs_correction: e('Needs correction', 'attention'),
  ready_for_review: e('Ready for review', 'progress'),

  // Bank confirmation (ConfirmationStatus)
  unconfirmed: e('Not yet confirmed'),
  seal_valid: e('Certificate verified', 'good'),
  confirmed_simulator: e('Bank confirmed', 'good'),
  confirmed_manual: e('Bank confirmed by letter', 'good'),
  discrepancy: e('Bank mismatch', 'problem'),

  // Release (ReleaseStatus)
  requested: e('Requested', 'progress'),
  blocked: e('Blocked', 'problem'),
  awaiting_clearances: e('Waiting for clearances', 'progress'),
  awaiting_order: e('Waiting for release order', 'progress'),
  awaiting_approval: e('Waiting for approval', 'attention'),
  approved: e('Approved', 'good'),
  sending: e('Sending to bank', 'progress'),
  refused: e('Bank refused', 'problem'),

  // Queues
  needs_review: e('Ready for review', 'progress'),
  awaiting_bank_reply: e('Waiting for bank reply', 'progress'),
  awaiting_clearance: e('Waiting for clearances', 'progress'),
  release_approval: e('Releases to approve', 'attention'),

  // Alerts (AlertStatus and kinds)
  open: e('Open', 'attention'),
  acked: e('Seen'),
  resolved: e('Resolved', 'good'),
  renewal_due: e('Renewal due', 'attention'),
  unclaimed: e('Matured, not claimed', 'problem'),
  bank_unverified: e('Bank could not confirm', 'problem'),
  bank_closed: e('Bank says closed', 'problem'),
  bank_lien_lost: e('Lien removed by bank', 'problem'),
  bank_facility_taken: e('Loan taken on deposit', 'problem'),

  // Severity
  critical: e('Urgent', 'problem'),
  high: e('High', 'problem'),
  medium: e('Medium', 'attention'),
  low: e('Low'),
  info: e('Info'),

  // Document kinds (DocKind)
  payment_receipt: e('Payment receipt'),
  fdr_advice: e('FDR from bank'),
  affidavit_3: e('Affidavit (Annexure 3)'),
  affidavit_6: e('Affidavit (Annexure 6)'),
  loa_eoa: e('Approval letter (LoA / EoA)'),
  bank_letter: e('Bank letter'),
  request_letter: e('Request letter'),
  other: e('Other document'),

  // How a deposit came in (Route)
  online_payment: e('Paid online'),
  legacy_fdr: e('Existing FDR'),
  rpgf: e('RPGF'),

  // Application type
  new_institution: e('New institution'),
  new_programme: e('New programme'),
  existing: e('Existing institution'),
  conversion: e('Conversion'),
  top_up: e('Top-up'),
  merger: e('Merger'),

  // Ownership and land
  private: e('Private'),
  government: e('Government'),
  government_aided: e('Government aided'),
  owned: e('Owned'),
  leased_private: e('Leased (private)'),
  leased_government: e('Leased (government)'),
  mixed: e('Mixed'),

  // Roles
  institution: e('Institution'),
  scrutiny: e('Scrutiny officer'),
  approver: e('Approver'),
  clearance: e('Clearance unit'),
  approval_bureau: e('Approval bureau'),
  council: e('Council'),
  admin: e('Administrator'),
  auditor: e('Auditor'),

  // Units that must clear a release
  pgrc: e('Grievance cell (PGRC)'),
  vigilance: e('Vigilance'),
  grant_bureau: e('Grants bureau'),

  // Clearance outcome
  objection: e('Objection raised', 'problem'),

  // What a document or note belongs to (OwnerType)
  instrument: e('Deposit'),
  application: e('Application'),
  release_case: e('Release request'),

  // Rule status
  confirmed: e('In force', 'good'),
  pending: e('Draft', 'attention'),
  retired: e('Retired'),
}

/** `maturity_30d` -> "Matures within 30 days"; `maturity_0d` -> "Matures today". */
function maturityAlert(code: string): Entry | null {
  const m = /^maturity_(\d+)d$/.exec(code)
  if (!m) return null
  const days = Number(m[1])
  return days === 0 ? e('Matures today', 'problem') : e(`Matures within ${days} days`, 'attention')
}

function sentenceCase(code: string): string {
  const words = code.replace(/[_-]+/g, ' ').trim().toLowerCase()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

function entry(code: string | null | undefined): Entry {
  if (!code) return e('-')
  return ENTRIES[code] ?? maturityAlert(code) ?? e(sentenceCase(code))
}

/** Human label for any API code. Unknown codes become sentence case, never snake_case. */
export function label(code: string | null | undefined): string {
  return entry(code).label
}

/** Colour meaning for any API code. */
export function tone(code: string | null | undefined): Tone {
  return entry(code).tone
}

interface DepositLike {
  lifecycle_status?: string | null
  decision_status?: string | null
  processing_status?: string | null
}

/**
 * The single status a person sees for a deposit. A deposit only gets a lifecycle status
 * (active, maturing soon, ...) once it is accepted; before that, show where the review is.
 */
export function depositStatus(d: DepositLike): string {
  if (d.lifecycle_status) return d.lifecycle_status
  if (d.decision_status === 'rejected' || d.decision_status === 'returned') return d.decision_status
  if (d.processing_status === 'uploaded' || d.processing_status === 'extracting') return 'extracting'
  if (d.processing_status === 'needs_correction') return 'needs_correction'
  return 'undecided'
}

/** Exposed for the completeness test. */
export const KNOWN_CODES = Object.keys(ENTRIES)
