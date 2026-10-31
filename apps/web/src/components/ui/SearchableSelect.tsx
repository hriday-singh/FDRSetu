import React, { useState, useMemo } from 'react'
import * as Popover from '@radix-ui/react-popover'
import { ChevronDown, Check, Search, X } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface SelectOption {
  value: string
  label: string
  subLabel?: string
  badge?: string
}

export interface SearchableSelectProps {
  options: SelectOption[]
  value: string | null
  onChange: (value: string) => void
  placeholder?: string
  searchPlaceholder?: string
  disabled?: boolean
  error?: string
  id?: string
  className?: string
}

export const SearchableSelect: React.FC<SearchableSelectProps> = ({
  options,
  value,
  onChange,
  placeholder = 'Select option…',
  searchPlaceholder = 'Search…',
  disabled = false,
  error,
  id,
  className,
}) => {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')

  const selectedOption = useMemo(
    () => options.find((opt) => opt.value === value) || null,
    [options, value]
  )

  const filteredOptions = useMemo(() => {
    if (!search.trim()) return options
    const query = search.toLowerCase()
    return options.filter(
      (opt) =>
        opt.label.toLowerCase().includes(query) ||
        (opt.subLabel && opt.subLabel.toLowerCase().includes(query)) ||
        (opt.badge && opt.badge.toLowerCase().includes(query))
    )
  }, [options, search])

  return (
    <div className={cn('relative flex flex-col gap-1.5', className)}>
      <Popover.Root open={open} onOpenChange={setOpen}>
        <Popover.Trigger asChild disabled={disabled}>
          <button
            id={id}
            type="button"
            className={cn(
              'flex items-center justify-between w-full border rounded-input bg-paper px-3 py-2 text-sm text-left transition-colors focus-visible:outline-2 focus-visible:outline-accent',
              error ? 'border-error' : 'border-rule-2 hover:border-rule-2',
              disabled && 'opacity-60 cursor-not-allowed bg-paper-2'
            )}
          >
            <div className="flex items-center gap-2 truncate">
              {selectedOption ? (
                <div className="flex items-center gap-2 truncate">
                  <span className="text-ink font-medium truncate">
                    {selectedOption.label}
                  </span>
                  {selectedOption.badge && (
                    <span className="text-xs font-mono-numbers px-1.5 py-0.5 rounded-pill bg-paper-3 text-ink-2">
                      {selectedOption.badge}
                    </span>
                  )}
                </div>
              ) : (
                <span className="text-muted">{placeholder}</span>
              )}
            </div>

            <ChevronDown className="w-4 h-4 text-muted ml-2 shrink-0" aria-hidden="true" />
          </button>
        </Popover.Trigger>

        <Popover.Portal>
          <Popover.Content
            align="start"
            sideOffset={4}
            className="z-50 w-[var(--radix-popover-trigger-width)] min-w-[280px] max-w-[420px] rounded-card border border-rule-2 bg-paper p-1.5 shadow-card"
          >
            {/* Search Input */}
            <div className="flex items-center border-b border-rule px-2 pb-2 mb-1 gap-2">
              <Search className="w-3.5 h-3.5 text-muted shrink-0" aria-hidden="true" />
              <input
                type="text"
                autoFocus
                placeholder={searchPlaceholder}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full text-xs outline-none bg-transparent placeholder:text-muted text-ink"
              />
              {search && (
                <button
                  type="button"
                  onClick={() => setSearch('')}
                  className="text-muted hover:text-ink focus-visible:outline-2 focus-visible:outline-accent"
                  aria-label="Clear search"
                >
                  <X className="w-3 h-3" aria-hidden="true" />
                </button>
              )}
            </div>

            {/* Options List */}
            <div className="max-h-60 overflow-y-auto divide-y divide-rule/40">
              {filteredOptions.length === 0 ? (
                <div className="py-4 text-center text-xs text-muted">
                  No matching options found
                </div>
              ) : (
                filteredOptions.map((option) => {
                  const isSelected = option.value === value

                  return (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => {
                        onChange(option.value)
                        setOpen(false)
                        setSearch('')
                      }}
                      className={cn(
                        'flex items-center justify-between w-full px-2.5 py-2 text-xs text-left rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent',
                        isSelected
                          ? 'bg-paper-2 font-medium text-ink'
                          : 'hover:bg-paper-2 text-ink-2 hover:text-ink'
                      )}
                    >
                      <div className="flex flex-col truncate pr-2">
                        <span className="truncate">{option.label}</span>
                        {option.subLabel && (
                          <span className="text-xs text-muted truncate">
                            {option.subLabel}
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-1.5 shrink-0">
                        {option.badge && (
                          <span className="text-xs font-mono-numbers px-1.5 py-0.5 rounded-pill bg-paper-3 text-ink-2">
                            {option.badge}
                          </span>
                        )}
                        {isSelected && <Check className="w-3.5 h-3.5 text-accent" aria-hidden="true" />}
                      </div>
                    </button>
                  )
                })
              )}
            </div>
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>

      {error && <p className="text-xs text-error font-medium">{error}</p>}
    </div>
  )
}
