import { describe, expect, it } from 'vitest'
import schema from '../api/schema.ts?raw'
import { depositStatus, KNOWN_CODES, label, tone } from '../lib/labels'

// Every enum value the API can send, read straight from the generated schema.
function schemaEnumValues(): string[] {
  const values = new Set<string>()
  for (const line of schema.matchAll(/^\s+[A-Z]\w+: ("[a-z_0-9]+"(?: \| "[a-z_0-9]+")*);$/gm)) {
    for (const v of line[1].matchAll(/"([a-z_0-9]+)"/g)) values.add(v[1])
  }
  return [...values]
}

describe('labels', () => {
  it('has a label for every enum value in the API schema', () => {
    const values = schemaEnumValues()
    expect(values.length).toBeGreaterThan(50)
    expect(values.filter((v) => !KNOWN_CODES.includes(v))).toEqual([])
  })

  it('never shows underscores', () => {
    for (const code of [...KNOWN_CODES, 'some_new_code', 'maturity_30d', 'maturity_0d']) {
      expect(label(code)).not.toContain('_')
    }
    expect(label('some_new_code')).toBe('Some new code')
    expect(label('maturity_30d')).toBe('Matures within 30 days')
    expect(label(null)).toBe('-')
  })

  it('gives fixed colour meanings', () => {
    expect(tone('active')).toBe('good')
    expect(tone('expiring')).toBe('attention')
    expect(tone('discrepancy')).toBe('problem')
    expect(tone('release_requested')).toBe('progress')
  })
})

describe('depositStatus', () => {
  it('uses the lifecycle once accepted', () => {
    expect(depositStatus({ lifecycle_status: 'expiring', decision_status: 'accepted' })).toBe('expiring')
  })

  it('never calls an unreviewed deposit active', () => {
    expect(depositStatus({ lifecycle_status: null, decision_status: 'undecided', processing_status: 'ready_for_review' })).toBe('undecided')
    expect(depositStatus({ lifecycle_status: null, processing_status: 'extracting' })).toBe('extracting')
    expect(depositStatus({ lifecycle_status: null, decision_status: 'rejected' })).toBe('rejected')
  })
})
