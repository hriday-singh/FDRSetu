import React, { useState } from 'react'
import { Search, Calculator } from 'lucide-react'
import { Card, CardTitle } from '@/components/ui/Card'
import { formatRupees } from '@/lib/utils'

interface RuleClause {
  id: string
  clauseNumber: string
  title: string
  page: number
  edition: string
  status: 'VERIFIED' | 'REPORTED' | 'PENDING'
  content: string
  notes?: string
}

const ruleClauses: RuleClause[] = [
  {
    id: 'c-1',
    clauseNumber: 'Clause 1.12 & Table 1.4',
    title: 'Statutory Security Deposit Schedule by Programme',
    page: 10,
    edition: 'APH 2024-25 to 2026-27',
    status: 'VERIFIED',
    content:
      'Security Deposit shall be held for a period of 10 years in the joint names of the Trust and Member Secretary, AICTE. Council shall retain the interest accrued on the deposit. The amount shall be doubled for institutions established on leased land or building.',
    notes: 'Table 1.4: Engineering UG = 35 Lakh; Diploma = 15 Lakh; Management = 15 Lakh; MCA = 15 Lakh.',
  },
  {
    id: 'c-2',
    clauseNumber: 'Clause 1.3.3',
    title: 'Exemption for Existing Institutions Over 5 Years',
    page: 12,
    edition: 'APH 2024-25 to 2026-27',
    status: 'VERIFIED',
    content:
      'Government and Government-aided technical institutions are fully exempt. Existing institutions that have functioned continuously for more than 5 years with approval are exempt from fresh security deposit when introducing courses in existing programmes.',
  },
  {
    id: 'c-3',
    clauseNumber: 'Clauses 1.4.3 and 1.4.6',
    title: 'Cryptographic Digital Signature Requirement',
    page: 4,
    edition: 'APH 2024-25 to 2026-27',
    status: 'VERIFIED',
    content:
      'Documents submitted on the AICTE web portal without a valid Class 3 Digital Signature Certificate (DSC) of the authorized signatory shall be rejected as null and void.',
  },
  {
    id: 'c-4',
    clauseNumber: 'Clause 6.46',
    title: 'Release and Refund of Security Deposit',
    page: 61,
    edition: 'APH 2024-25 to 2026-27',
    status: 'VERIFIED',
    content:
      'Release requires the four-document packet: Formal Request Letter, Affidavit-6, original FDR or RTGS proof, and latest LoA or EoA. Clearances must be obtained from PGRC, Vigilance Cell, and Grant Bureaus. For deposits completing full 10-year maturity, Certificate-3 bank certificate is waived.',
  },
  {
    id: 'c-5',
    clauseNumber: 'Clause 7.7',
    title: 'Penalties for Premature Encashment or Shortfall',
    page: 73,
    edition: 'APH 2024-25 to 2026-27',
    status: 'VERIFIED',
    content:
      'In the event of premature release or encashment before the completion of the 10-year holding period, a statutory penalty of 10 percent of the deposit principal shall be deducted.',
  },
  {
    id: 'c-6',
    clauseNumber: '2026-27 Addendum Item 10',
    title: 'Regional and Social Concessions',
    page: 2,
    edition: '2026-27 Addendum',
    status: 'REPORTED',
    content:
      '50 percent concession on statutory security deposit for institutions in North Eastern States, Jammu & Kashmir, Ladakh, Aspirational Districts, Andaman & Nicobar, Lakshadweep, and women-only or PwD-only institutions.',
  },
]

export const RulesExplorerView: React.FC = () => {
  const [search, setSearch] = useState('')
  const [selectedClause, setSelectedClause] = useState<RuleClause>(ruleClauses[0])

  // Sandbox calculator state
  const [calcProg, setCalcProg] = useState(3500000)
  const [calcMultiplier, setCalcMultiplier] = useState(1.0)
  const [calcConcession, setCalcConcession] = useState(1.0)

  const computedRequirement = calcProg * calcMultiplier * calcConcession

  const filtered = ruleClauses.filter(
    (c) =>
      c.clauseNumber.toLowerCase().includes(search.toLowerCase()) ||
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      c.content.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="space-y-6">
      <div className="pb-3 border-b border-rule">
        <h1 className="text-xl font-display font-bold tracking-tight text-ink">
          Rules and handbook explorer
        </h1>
        <p className="text-xs text-graphite mt-0.5">
          Verifiable statutory clauses from the AICTE Approval Process Handbook (APH 2024-25 to 2026-27)
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Clause List (5 cols) */}
        <div className="lg:col-span-5 space-y-3">
          <div className="flex items-center border border-rule rounded-input px-2.5 py-1.5 bg-paper focus-within:border-accent focus-within:ring-1 focus-within:ring-accent">
            <Search className="w-3.5 h-3.5 text-graphite mr-2 shrink-0" />
            <input
              type="text"
              placeholder="Search clause number or keywords…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full text-xs outline-none bg-transparent placeholder:text-graphite/60 text-ink"
            />
          </div>

          <div className="space-y-2 max-h-[600px] overflow-y-auto">
            {filtered.map((c) => {
              const isSelected = c.id === selectedClause.id
              return (
                <div
                  key={c.id}
                  onClick={() => setSelectedClause(c)}
                  className={`p-3 rounded-input border text-xs cursor-pointer transition-colors ${
                    isSelected
                      ? 'border-accent bg-paper ring-1 ring-accent'
                      : 'border-rule bg-paper hover:border-rule-2'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-ink">{c.clauseNumber}</span>
                    <span
                      className={`text-[9px] font-mono px-1.5 py-0.5 rounded-xs font-semibold ${
                        c.status === 'VERIFIED'
                          ? 'bg-success-bg text-success-ink border border-success-rule'
                          : 'bg-warning-bg text-warning-ink border border-warning-rule'
                      }`}
                    >
                      {c.status.toLowerCase()}
                    </span>
                  </div>
                  <div className="font-medium text-ink/90 truncate">{c.title}</div>
                  <div className="text-[11px] text-graphite mt-1 font-mono">
                    Page {c.page} | {c.edition}
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Right Clause Detail & Calculator (7 cols) */}
        <div className="lg:col-span-7 space-y-5">
          <Card>
            <div className="flex items-center justify-between pb-3 border-b border-rule">
              <div>
                <span className="text-xs font-mono font-bold text-ink block">
                  {selectedClause.clauseNumber}
                </span>
                <h3 className="text-sm font-semibold font-display text-ink mt-0.5">
                  {selectedClause.title}
                </h3>
              </div>
              <span className="text-[11px] font-mono bg-paper-2 text-graphite px-2 py-0.5 rounded-xs border border-rule">
                Page {selectedClause.page}
              </span>
            </div>

            <div className="py-4">
              <span className="text-xs font-semibold text-graphite block mb-1">
                Official Regulatory Text:
              </span>
              <blockquote className="p-3 bg-paper-2 rounded-xs border-l-2 border-accent text-xs text-ink leading-relaxed font-sans">
                “{selectedClause.content}”
              </blockquote>
            </div>

            {selectedClause.notes && (
              <div className="pt-3 border-t border-rule text-xs text-graphite">
                <span className="font-semibold text-ink">Handbook Table Reference: </span>
                {selectedClause.notes}
              </div>
            )}
          </Card>

          {/* Interactive Calculator Sandbox */}
          <Card>
            <div className="flex items-center gap-2 pb-2 mb-3 border-b border-rule">
              <Calculator className="w-4 h-4 text-accent" />
              <CardTitle>Interactive Statutory Calculator Sandbox</CardTitle>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div>
                <label className="block text-graphite mb-1">Programme Base</label>
                <select
                  value={calcProg}
                  onChange={(e) => setCalcProg(Number(e.target.value))}
                  className="w-full text-xs rounded-xs border border-rule p-1.5 bg-paper text-ink focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent"
                >
                  <option value={3500000}>Engineering UG (₹ 35L)</option>
                  <option value={1500000}>Diploma / PG (₹ 15L)</option>
                  <option value={500000}>MCA / Management (₹ 5L)</option>
                </select>
              </div>

              <div>
                <label className="block text-graphite mb-1">Land Status</label>
                <select
                  value={calcMultiplier}
                  onChange={(e) => setCalcMultiplier(Number(e.target.value))}
                  className="w-full text-xs rounded-xs border border-rule p-1.5 bg-paper text-ink focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent"
                >
                  <option value={1.0}>Owned Land (1.0x)</option>
                  <option value={2.0}>Leased Land (2.0x)</option>
                </select>
              </div>

              <div>
                <label className="block text-graphite mb-1">Category Concession</label>
                <select
                  value={calcConcession}
                  onChange={(e) => setCalcConcession(Number(e.target.value))}
                  className="w-full text-xs rounded-xs border border-rule p-1.5 bg-paper text-ink focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent"
                >
                  <option value={1.0}>General (100%)</option>
                  <option value={0.5}>North-East / Women (50%)</option>
                </select>
              </div>
            </div>

            <div className="mt-4 p-3 bg-paper-2 rounded-xs border border-rule flex items-center justify-between text-xs">
              <span className="text-graphite">Calculated Statutory Security Deposit:</span>
              <span className="text-base font-bold font-mono text-ink">
                {formatRupees(computedRequirement)}
              </span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
