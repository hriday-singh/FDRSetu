import React, { useState } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import { X, ShieldAlert } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface ReasonModalProps {
  isOpen: boolean
  onClose: () => void
  onConfirm: (category: string, notes: string) => void
  title: string
  description?: string
  actionLabel?: string
  isDestructive?: boolean
  categories?: string[]
}

const defaultCategories = [
  'Illegible character resolved by direct visual scrutiny',
  'Field truncated during document conversion',
  'Discrepancy resolved through bank confirmation verification',
  'Statutory Table 1.4 exception documented under regional policy',
  'Typographical error corrected against verified certificate',
  'Other administrative justification',
]

export const ReasonModal: React.FC<ReasonModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  title,
  description = 'Every manual correction or regulatory decision is recorded in the immutable audit trail.',
  actionLabel = 'Confirm Action',
  isDestructive = false,
  categories = defaultCategories,
}) => {
  const [selectedCategory, setSelectedCategory] = useState(categories[0] || '')
  const [notes, setNotes] = useState('')

  const handleConfirm = () => {
    if (!selectedCategory) return
    onConfirm(selectedCategory, notes)
    setNotes('')
    onClose()
  }

  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-graphite/40 transition-opacity" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-card border border-rule bg-paper p-5 shadow-card outline-none">
          <div className="flex items-center justify-between pb-3 border-b border-rule">
            <div className="flex items-center gap-2">
              <ShieldAlert className={cn('w-4 h-4', isDestructive ? 'text-error' : 'text-ink-2')} aria-hidden="true" />
              <Dialog.Title className="text-sm font-semibold text-ink font-display">
                {title}
              </Dialog.Title>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                className="text-muted hover:text-ink p-1 rounded-input focus-visible:outline-2 focus-visible:outline-accent"
                aria-label="Close dialog"
              >
                <X className="w-4 h-4" aria-hidden="true" />
              </button>
            </Dialog.Close>
          </div>

          <Dialog.Description className="text-xs text-muted mt-2 mb-4">
            {description}
          </Dialog.Description>

          <div className="flex flex-col gap-3">
            {/* Standard Category */}
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Standard Reason Category
              </label>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="w-full text-xs rounded-input border border-rule-2 bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            {/* Note elaboration */}
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Additional Scrutiny Notes (Optional)
              </label>
              <textarea
                rows={3}
                placeholder="Provide specific documentary references or rationale…"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="w-full text-xs rounded-input border border-rule-2 bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20 placeholder:text-muted"
              />
            </div>
          </div>

          {/* Action Footer */}
          <div className="flex items-center justify-end gap-2 mt-5 pt-3 border-t border-rule">
            <button
              type="button"
              onClick={onClose}
              className="px-3 py-1.5 text-xs font-medium text-ink-2 hover:text-ink rounded-input border border-rule bg-paper hover:bg-paper-2 active:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={handleConfirm}
              className={cn(
                'px-3.5 py-1.5 text-xs font-medium rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent',
                isDestructive
                  ? 'bg-error text-paper hover:opacity-90'
                  : 'bg-accent text-accent-ink hover:opacity-90 shadow-key-accent'
              )}
            >
              {actionLabel}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
