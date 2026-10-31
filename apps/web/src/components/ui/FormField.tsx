import React from 'react'

/** A label above any input. */
export const Field: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <label className="block">
    <span className="block text-xs font-medium text-ink-2 mb-1">{label}</span>
    {children}
  </label>
)

/** File picker for PDFs and scans, showing the chosen file name. */
export const FileField: React.FC<{ label: string; file: File | null; onChange: (f: File | null) => void }> = ({
  label,
  file,
  onChange,
}) => (
  <label className="block">
    <span className="block text-xs font-medium text-ink-2 mb-1">{label}</span>
    <input
      type="file"
      accept="application/pdf,image/*"
      onChange={(e) => onChange(e.target.files?.[0] ?? null)}
      className="block w-full text-sm text-ink-2 file:mr-3 file:px-3 file:py-1.5 file:rounded-input file:border file:border-rule file:bg-paper-2 file:text-ink file:text-xs file:font-medium hover:file:bg-paper-3"
    />
    {file && <span className="block text-xs text-muted mt-1">{file.name}</span>}
  </label>
)

export const inputClass =
  'w-full text-sm rounded-input border border-rule-2 bg-paper px-3 py-2 text-ink outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/20'
