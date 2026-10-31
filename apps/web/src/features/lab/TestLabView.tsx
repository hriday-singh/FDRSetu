import React, { useState, useEffect, useCallback } from 'react'
import { Play, RefreshCw } from 'lucide-react'
import { api } from '@/api/client'
import type { LabResults } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { formatDate } from '@/lib/utils'

interface Suite {
  name: string
  passed: number
  total: number
}

/** Admin tool: runs the built-in sample deposits through every check and shows how many pass. */
export const TestLabView: React.FC = () => {
  const [results, setResults] = useState<LabResults | null>(null)
  const [running, setRunning] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setResults(await api.getLabResults())
    } catch {
      setResults(null) // no run yet
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let ignore = false
    api
      .getLabResults()
      .then((r) => {
        if (!ignore) setResults(r)
      })
      .catch(() => {}) // no run yet
      .finally(() => {
        if (!ignore) setLoading(false)
      })
    return () => {
      ignore = true
    }
  }, [])

  const runAll = async () => {
    setRunning(true)
    setError(null)
    try {
      await api.triggerLabRun()
      // The run happens in the background; give it a moment before reading results.
      setTimeout(() => {
        void load().finally(() => setRunning(false))
      }, 1500)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not start the test run.')
      setRunning(false)
    }
  }

  const run = results?.run
  const suites = (run?.suites_json as Suite[] | undefined) ?? []
  const allPassed = results ? results.passed === results.total : false

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">Test lab</h1>
          <p className="text-sm text-muted mt-1">Runs the sample deposits through every check to make sure nothing is broken.</p>
        </div>
        <button
          type="button"
          disabled={running}
          onClick={runAll}
          className="inline-flex items-center gap-1.5 self-start px-4 py-2 text-sm font-medium text-accent-ink bg-accent rounded-input shadow-key-accent transition-opacity hover:opacity-90 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-accent"
        >
          {running ? <RefreshCw className="w-4 h-4 animate-spin" aria-hidden="true" /> : <Play className="w-4 h-4" aria-hidden="true" />}
          {running ? 'Running…' : 'Run tests'}
        </button>
      </div>

      {error && (
        <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-sm text-muted">Loading…</p>
      ) : !results || !run ? (
        <Card>
          <p className="text-sm text-muted">No test run yet. Press “Run tests” to start one.</p>
        </Card>
      ) : (
        <>
          <Card className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-2xl font-bold font-mono-numbers text-ink">
                {results.passed} of {results.total} passed
              </div>
              <div className="text-xs text-muted mt-1">Last run {formatDate(run.created_at)}</div>
            </div>
            <StatusPill status={allPassed ? 'active' : 'discrepancy'} label={allPassed ? 'All passed' : 'Some failed'} />
          </Card>

          {run.error && (
            <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
              {run.error}
            </div>
          )}

          {suites.length > 0 && (
            <Card>
              <ul className="divide-y divide-rule">
                {suites.map((s) => (
                  <li key={s.name} className="py-2.5 flex items-center justify-between gap-3 text-sm">
                    <span className="text-ink">{s.name}</span>
                    <span className="flex items-center gap-2">
                      <span className="font-mono-numbers text-ink-2">
                        {s.passed} / {s.total}
                      </span>
                      <StatusPill
                        status={s.passed === s.total ? 'active' : 'discrepancy'}
                        label={s.passed === s.total ? 'Passed' : 'Failed'}
                      />
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          )}

          <p className="text-xs text-muted">{results.notice}</p>
        </>
      )}
    </div>
  )
}
