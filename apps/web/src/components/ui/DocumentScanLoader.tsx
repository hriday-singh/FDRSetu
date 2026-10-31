import React, { useState, useEffect } from 'react'
import { FileText, CheckCircle2, ShieldCheck, Cpu } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface PipelineStage {
  id: string
  label: string
  details: string
  durationMs: number
}

const defaultStages: PipelineStage[] = [
  {
    id: 'stage-1',
    label: 'Document Ingestion and Hash Registration',
    details: 'Computing SHA-256 cryptographic digest and verifying encrypted vault storage',
    durationMs: 400,
  },
  {
    id: 'stage-2',
    label: 'Vector PDF Text Layer Extraction',
    details: 'Parsing PyMuPDF font maps, embedded metadata, and digital signature blocks',
    durationMs: 500,
  },
  {
    id: 'stage-3',
    label: 'RapidOCR Neural Character Recognition',
    details: 'Running PP-OCRv5 models on ONNX Runtime for stamp coordinates and numeric boxes',
    durationMs: 700,
  },
  {
    id: 'stage-4',
    label: 'Statutory Table 1.4 Clause Math Proof',
    details: 'Evaluating programme level base amount, land multipliers, and concession rules',
    durationMs: 450,
  },
  {
    id: 'stage-5',
    label: 'SimBank Cryptographic Seal Verification',
    details: 'Decoding QR certificate and verifying Ed25519 signature with trusted bank key',
    durationMs: 350,
  },
]

export interface DocumentScanLoaderProps {
  filename?: string
  stages?: PipelineStage[]
  onComplete?: () => void
  className?: string
}

export const DocumentScanLoader: React.FC<DocumentScanLoaderProps> = ({
  filename = 'fixed_deposit_receipt_scan.pdf',
  stages = defaultStages,
  onComplete,
  className,
}) => {
  const [currentStageIndex, setCurrentStageIndex] = useState(0)
  const isDone = currentStageIndex >= stages.length

  useEffect(() => {
    if (currentStageIndex < stages.length) {
      const currentDuration = stages[currentStageIndex]?.durationMs || 500
      const timeoutId = setTimeout(() => {
        setCurrentStageIndex((prev) => prev + 1)
      }, currentDuration)
      return () => clearTimeout(timeoutId)
    }

    const completionTimer = setTimeout(() => {
      if (onComplete) {
        onComplete()
      }
    }, 400)

    return () => clearTimeout(completionTimer)
  }, [currentStageIndex, stages, onComplete])

  const progressPercent = Math.min(
    100,
    Math.round(((currentStageIndex) / stages.length) * 100)
  )

  return (
    <div
      className={cn(
        'rounded-card border border-rule bg-paper p-6 shadow-card max-w-xl mx-auto space-y-6 select-none',
        className
      )}
    >
      {/* Header with Status */}
      <div className="flex items-center justify-between pb-3 border-b border-rule">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-input bg-ink flex items-center justify-center text-paper">
            <Cpu className="w-4 h-4 motion-safe:animate-pulse" aria-hidden="true" />
          </div>
          <div>
            <span className="text-xs font-semibold text-ink block font-display">
              Automated Document Analysis Pipeline
            </span>
            <span className="text-xs text-muted block truncate max-w-xs">
              File: {filename}
            </span>
          </div>
        </div>

        <div className="text-right font-mono-numbers">
          <span className="text-xs font-bold text-ink block">
            {progressPercent}%
          </span>
          <span className="text-[11px] text-muted block">
            {isDone ? 'Complete' : `Stage ${Math.min(currentStageIndex + 1, stages.length)} of ${stages.length}`}
          </span>
        </div>
      </div>

      {/* Visual Scanner Canvas Silhouette */}
      <div className="relative h-24 bg-paper-2 border-y border-rule overflow-hidden flex items-center justify-center p-3">
        {/* Animated Scan Beam without bounce overshoot */}
        {!isDone && (
          <div
            className="absolute inset-x-0 h-0.5 bg-accent motion-safe:animate-pulse opacity-90 transition-transform duration-300"
            style={{
              top: `${Math.min(95, Math.max(5, (currentStageIndex + 1) * 20))}%`,
            }}
          />
        )}

        {/* Document Skeleton Preview */}
        <div className="w-36 h-16 bg-paper border border-rule p-2 flex flex-col justify-between">
          <div className="flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5 text-muted" aria-hidden="true" />
            <div className="h-1.5 w-16 bg-paper-3 rounded-xs" />
          </div>
          <div className="space-y-1">
            <div className="h-1 w-full bg-paper-2 rounded-xs" />
            <div className="h-1 w-20 bg-paper-2 rounded-xs" />
          </div>
          <div className="flex justify-between items-center text-[11px] text-muted">
            <span>OCR BBOX</span>
            <span>Ed25519</span>
          </div>
        </div>

        {isDone && (
          <div className="absolute inset-0 bg-success-bg border border-success-border flex items-center justify-center gap-1.5 text-success-fg text-xs font-semibold">
            <ShieldCheck className="w-4 h-4 text-success" aria-hidden="true" />
            <span>Document pipeline analysis complete</span>
          </div>
        )}
      </div>

      {/* Progressive Stage Stepper */}
      <div className="space-y-2.5">
        {stages.map((stage, idx) => {
          const isCompleted = idx < currentStageIndex || isDone
          const isCurrent = idx === currentStageIndex && !isDone

          return (
            <div
              key={stage.id}
              className={cn(
                'p-2.5 rounded-input border text-xs transition-colors flex items-start gap-3',
                isCompleted
                  ? 'border-success-border bg-success-bg text-ink'
                  : isCurrent
                  ? 'border-accent bg-accent-wash text-ink'
                  : 'border-rule bg-paper text-muted opacity-70'
              )}
            >
              <div className="pt-0.5">
                {isCompleted ? (
                  <CheckCircle2 className="w-4 h-4 text-success shrink-0" aria-hidden="true" />
                ) : isCurrent ? (
                  <span className="w-4 h-4 rounded-full border-2 border-accent border-t-transparent animate-spin block shrink-0" aria-hidden="true" />
                ) : (
                  <span className="w-4 h-4 rounded-full border border-rule-2 block shrink-0" aria-hidden="true" />
                )}
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-xs truncate">
                    {stage.label}
                  </span>
                  <span className="text-[11px] font-mono-numbers">
                    {isCompleted ? 'Verified' : isCurrent ? 'Analyzing…' : 'Queued'}
                  </span>
                </div>
                <p className="text-xs text-muted mt-0.5 leading-snug">
                  {stage.details}
                </p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
