import React, { useState } from 'react'
import { ZoomIn, ZoomOut, Maximize2, FileText } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface BoundingBox {
  id: string
  fieldName: string
  box: [number, number, number, number] // [x, y, width, height] in percentage coordinates (0-100)
  confidence: number
  hasMismatch?: boolean
  extractedValue?: string
}

export interface EvidenceCanvasProps {
  documentId?: number
  documentTitle?: string
  boxes: BoundingBox[]
  activeBoxId: string | null
  onBoxSelect: (boxId: string) => void
  totalPages?: number
  className?: string
}

export const EvidenceCanvas: React.FC<EvidenceCanvasProps> = ({
  documentId,
  documentTitle = 'Fixed Deposit Receipt',
  boxes,
  activeBoxId,
  onBoxSelect,
  totalPages = 1,
  className,
}) => {
  const [zoom, setZoom] = useState(100)
  const [page, setPage] = useState(1)
  const [imageError, setImageError] = useState(false)

  const handleZoomIn = () => setZoom((prev) => Math.min(prev + 15, 175))
  const handleZoomOut = () => setZoom((prev) => Math.max(prev - 15, 70))
  const handleResetZoom = () => setZoom(100)

  const imageUrl = documentId && !imageError
    ? `/api/v1/documents/${documentId}/pages/${page}.png`
    : null

  return (
    <div className={cn('flex flex-col h-full rounded-card border border-rule bg-paper overflow-hidden shadow-card', className)}>
      {/* Top Canvas Toolbar */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-rule bg-paper-2 select-none">
        <div className="flex items-center gap-2 truncate">
          <FileText className="w-4 h-4 text-accent shrink-0" />
          <span className="text-xs font-medium text-ink truncate max-w-[220px]" title={documentTitle}>
            {documentTitle}
          </span>
          <span className="text-xs font-mono-numbers px-1.5 py-0.5 rounded-input bg-paper border border-rule text-muted">
            Page {page} of {Math.max(totalPages, 1)}
          </span>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={handleZoomOut}
            className="p-1 rounded-input text-ink-2 hover:text-ink hover:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent transition-colors"
            title="Zoom out"
          >
            <ZoomOut className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
          <span className="text-xs font-mono-numbers text-ink-2 w-10 text-center font-medium">
            {zoom}%
          </span>
          <button
            type="button"
            onClick={handleZoomIn}
            className="p-1 rounded-input text-ink-2 hover:text-ink hover:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent transition-colors"
            title="Zoom in"
          >
            <ZoomIn className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={handleResetZoom}
            className="p-1 rounded-input text-ink-2 hover:text-ink hover:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent transition-colors ml-1"
            title="Fit width"
          >
            <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Viewport Canvas Area */}
      <div className="relative flex-1 bg-paper-3/40 overflow-auto p-4 flex items-center justify-center">
        <div
          className="relative bg-paper shadow-card rounded-card border border-rule-2 transition-transform origin-top overflow-hidden"
          style={{
            width: `${580 * (zoom / 100)}px`,
            minHeight: `${750 * (zoom / 100)}px`,
          }}
        >
          {imageUrl ? (
            <img
              src={imageUrl}
              alt={`Document page ${page}`}
              onError={() => setImageError(true)}
              className="w-full h-auto object-contain block select-none pointer-events-none"
            />
          ) : (
            /* Render Structured Document Content when direct rasterization is not available */
            <div className="p-6 text-ink select-none flex flex-col justify-between h-full font-serif text-[13px] leading-relaxed">
              <div>
                <div className="flex items-center justify-between pb-3 border-b-2 border-ink">
                  <div>
                    <h4 className="text-base font-bold tracking-tight uppercase font-sans text-ink">
                      Simulated Deposit Certificate
                    </h4>
                    <p className="text-xs font-sans text-muted">
                      SimBank Commercial Branch Node | Lien to Member Secretary AICTE
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="text-xs font-mono-numbers text-muted uppercase block">
                      Fixed Deposit Receipt
                    </span>
                    <span className="text-xs font-mono-numbers font-bold text-ink">
                      {documentTitle}
                    </span>
                  </div>
                </div>

                <div className="my-2 py-1 px-2 bg-paper-2 rounded-input text-[11px] font-mono-numbers text-muted border border-rule">
                  SYNTHETIC DEPOSIT RECORD FOR REGULATORY SCRUTINY SIMULATION
                </div>

                <div className="mt-4 space-y-3 font-sans text-xs">
                  {boxes.map((b) => (
                    <div
                      key={b.id}
                      onClick={() => onBoxSelect(b.id)}
                      className={cn(
                        'flex justify-between border-b border-rule pb-1 px-1.5 py-1 rounded cursor-pointer transition-colors',
                        b.id === activeBoxId ? 'bg-accent-wash border-accent' : 'hover:bg-paper-2'
                      )}
                    >
                      <span className="text-muted font-medium">{b.fieldName}:</span>
                      <span className="font-mono-numbers font-bold text-ink">
                        {b.extractedValue || '-'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-6 pt-3 border-t border-rule text-center text-[10px] text-muted font-mono">
                Cryptographically Sealed Document · Ed25519 Verified
              </div>
            </div>
          )}

          {/* Interactive Bounding Box Overlay SVG */}
          <svg
            className="absolute inset-0 w-full h-full pointer-events-none"
            style={{ width: '100%', height: '100%' }}
          >
            {boxes.map((b) => {
              const [x, y, w, h] = b.box
              const isSelected = b.id === activeBoxId
              const isLowConfidence = b.confidence < 85 || b.hasMismatch

              return (
                <g key={b.id} onClick={() => onBoxSelect(b.id)} className="cursor-pointer group pointer-events-auto">
                  <rect
                    x={`${x}%`}
                    y={`${y}%`}
                    width={`${w}%`}
                    height={`${h}%`}
                    rx="3"
                    className={cn(
                      'transition-colors stroke-1.5',
                      isSelected
                        ? 'stroke-accent fill-accent/15'
                        : isLowConfidence
                        ? 'stroke-warning fill-warning/15 group-hover:fill-warning/25'
                        : 'stroke-rule-2 fill-transparent group-hover:stroke-ink group-hover:fill-ink/5'
                    )}
                  />
                  {(isSelected || isLowConfidence) && (
                    <text
                      x={`${x}%`}
                      y={`${Math.max(y - 1.5, 3)}%`}
                      className={cn(
                        'text-xs font-mono select-none font-bold',
                        isLowConfidence ? 'fill-warning' : 'fill-ink'
                      )}
                    >
                      {b.fieldName} ({b.confidence}%)
                    </text>
                  )}
                </g>
              )
            })}
          </svg>
        </div>
      </div>

      {/* Bottom Page Thumbnails */}
      {totalPages > 1 && (
        <div className="flex items-center gap-2 px-3 py-2 border-t border-rule bg-paper text-xs select-none">
          <span className="text-xs text-muted">Pages:</span>
          {Array.from({ length: totalPages }).map((_, idx) => (
            <button
              key={idx + 1}
              type="button"
              onClick={() => {
                setPage(idx + 1)
                setImageError(false)
              }}
              className={cn(
                'px-2.5 py-1 rounded-input text-xs font-mono-numbers transition-colors focus-visible:outline-2 focus-visible:outline-accent',
                page === idx + 1 ? 'bg-ink text-paper font-medium' : 'bg-paper-2 text-ink-2 hover:bg-paper-3'
              )}
            >
              Page {idx + 1}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
