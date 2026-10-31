# Design System and Bespoke Primitives

This document specifies the visual foundations, design tokens, and custom UI primitives for FDR Setu.

## 1. Visual Directives and Design Philosophy

The interface is built for accuracy, statutory compliance, and speed. It avoids decorative clutter, generic UI kits, and unnecessary explanatory paragraphs. Every element is self-explanatory through intentional labeling, clean typography, and consistent feedback.

### Key Visual Rules
- **Color Discipline**: A high-contrast warm monochrome foundation with muted pastel accents. Large color-filled hero blocks or saturated backgrounds are prohibited.
- **Elevation and Borders**: Avoid heavy drop shadows. Containers, cards, and popovers rely on crisp structural borders (`1px solid #EAEAEA` or `rgba(0,0,0,0.06)`).
- **Typography**:
  - Primary UI, labels, and table cells: `Geist Sans`, `Helvetica Neue`, or system sans-serif.
  - Financial figures, certificate numbers, dates, IFSC codes, and hashes: `Geist Mono` with tabular numerals.
  - No decorative serif headings in administrative workbenches.
- **Spacing**: Generous whitespace between logical groups. Compact, high-density presentation inside data grids.

---

## 2. Design Tokens (`src/styles/tokens.css`)

```css
:root {
  /* Surface and Backgrounds */
  --bg-canvas: #FBFBFA;
  --bg-surface: #FFFFFF;
  --bg-subtle: #F7F6F3;
  --bg-hover: #F1F0EC;
  --bg-active: #E8E7E3;

  /* Borders and Dividers */
  --border-light: #EAEAEA;
  --border-medium: #D6D6D4;
  --border-focus: #111111;

  /* Text and Foreground */
  --fg-primary: #111111;
  --fg-secondary: #555553;
  --fg-muted: #888884;
  --fg-disabled: #BCBCB8;
  --fg-inverse: #FFFFFF;

  /* Semantic Muted Pastels (Status and Badges) */
  --badge-green-bg: #EDF3EC;
  --badge-green-fg: #2E5A32;
  --badge-amber-bg: #FBF3DB;
  --badge-amber-fg: #8C5E00;
  --badge-red-bg: #FDEBEC;
  --badge-red-fg: #942927;
  --badge-blue-bg: #E1F3FE;
  --badge-blue-fg: #1B5D8A;
  --badge-neutral-bg: #F0EFEA;
  --badge-neutral-fg: #4F4E4A;

  /* Simulated Bank Distinction */
  --simbank-badge-bg: #EFF6FF;
  --simbank-badge-fg: #1E40AF;
  --simbank-border: #BFDBFE;

  /* Typography */
  --font-sans: 'Geist Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'Geist Mono', 'SF Mono', monospace;

  /* Radii */
  --radius-xs: 3px;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;

  /* Focus Ring */
  --focus-ring: 0 0 0 2px #FFFFFF, 0 0 0 4px #111111;
}
```

---

## 3. Bespoke UI Primitives

Standard generic browser inputs or generic template dropdowns do not satisfy the specific precision required for Indian banking and AICTE compliance. We define custom primitives built directly on top of unstyled Radix UI primitives and styled via our token palette.

### Primitive A: Custom Date Selector (`DateSelector`)

Statutory instruments (fixed deposit receipts and bank guarantees) operate with strict tenures: 10 years for standard AICTE approvals, 5 or 8 years for legacy variants, and exact maturity calculations.

#### Features
- **Segmented Direct Keyboard Input**: Three discrete numeric blocks (`DD`, `MM`, `YYYY`). Entering two digits automatically advances the cursor to the next segment.
- **Tenure Presets**: One-click quick-action buttons aligned with handbook rules:
  - `+10 Years` (Standard AICTE approval deposit tenure)
  - `+5 Years` (Legacy renewal tenure)
  - `Today`
  - `Clear`
- **Minimal Popover Calendar**: A distraction-free 7x6 month grid.
  - No flashy navigation headers. Clean previous/next chevrons with month and year dropdown jumps.
  - Active selection: Solid off-black circular indicator (`#111111` with `#FFFFFF` text).
  - Selected range (for maturity window filtering): Soft pastel blue highlight (`#E1F3FE`).
  - Days-to-maturity indicator: When a date is picked, a subtle badge appears beside the field showing relative duration (for example, `Matures in 9 years, 11 months`).

#### Component Contract
```typescript
interface DateSelectorProps {
  value: string | null; // ISO YYYY-MM-DD
  onChange: (value: string | null) => void;
  minDate?: string;
  maxDate?: string;
  showHandbookPresets?: boolean; // Shows +10Y, +5Y buttons
  placeholder?: string;
  disabled?: boolean;
  error?: string;
  id?: string;
}
```

---

### Primitive B: Custom Time Selector (`TimeSelector`)

Used for logging audit actions, recording physical bank courier intake times, and inspection event schedules.

#### Features
- Dual segmented fields: `HH` and `MM` in tabular monospace numerals.
- Mode switcher: Instant toggle between 24-hour notation (`14:30`) and 12-hour AM/PM notation.
- Keyboard steppers: Up and down arrow keys increment or decrement hours and minutes.

#### Component Contract
```typescript
interface TimeSelectorProps {
  value: string; // HH:mm (24-hour format)
  onChange: (value: string) => void;
  format?: '24h' | '12h';
  disabled?: boolean;
}
```

---

### Primitive C: Searchable Command Dropdown (`SearchableSelect`)

Used across the portal for selecting banks, branches, academic programmes, and regulatory clauses.

#### Features
- **Search-First Popover**: Typing immediately filters options through rapid substring and acronym matching (for example, typing "SBI" matches "State Bank of India").
- **Option Metadata**: Displays primary text and optional muted secondary tags (for example, Bank Name + IFSC Prefix or Clause Number + Handbook Section).
- **Zero Layout Shift**: Popover uses absolute virtualized positioning, matching the trigger width with a minimum width of 280px.
- **Keyboard Navigation**: Full keyboard support (`ArrowUp`, `ArrowDown`, `Enter` to select, `Escape` to close).

#### Component Contract
```typescript
interface SelectOption {
  value: string;
  label: string;
  subLabel?: string;
  badge?: string;
}

interface SearchableSelectProps {
  options: SelectOption[];
  value: string | null;
  onChange: (value: string) => void;
  placeholder?: string;
  searchPlaceholder?: string;
  disabled?: boolean;
  error?: string;
}
```

---

### Primitive D: Indian Rupee Currency Input (`RupeeInput`)

Statutory security deposit amounts follow Indian numbering standards (lakhs and crores). Clerical errors in digit counting must be eliminated.

#### Features
- **Live Indian Number Formatting**: As the user types digits, commas are dynamically formatted (`1500000` formats to `15,00,000`).
- **Verbal Words Subtitle**: Immediately beneath the input field, a small caption renders the exact amount in words (for example: `Rupees Fifteen Lakh Only`). This allows the user to verify the amount instantly without searching through extra explanatory screens.
- **Fixed Symbol**: Clean `₹` symbol anchored at the left in muted charcoal.
- **Quick Amount Presets**: For deposit submission forms, quick chips for Table 1.4 values (`₹ 5 Lakh`, `₹ 15 Lakh`, `₹ 35 Lakh`, `₹ 70 Lakh`).

#### Component Contract
```typescript
interface RupeeInputProps {
  valueInPaise: number | null; // Database stores in paise
  onChange: (valueInPaise: number | null) => void;
  quickPresets?: number[]; // Values in rupees, e.g. [500000, 1500000, 3500000]
  disabled?: boolean;
  error?: string;
  id?: string;
}
```

---

### Primitive E: Document Bounding Box Canvas (`EvidenceCanvas`)

Central to the officer scrutiny experience. It coordinates between the rendered PDF canvas and the extracted OCR field records.

#### Features
- **Point-Accurate Geometry**: Translates PDF coordinate points `(x, y, width, height)` into canvas pixel overlays across all zoom levels.
- **Two-Way Hover Binding**: Hovering over an extracted data row in the scrutiny table highlights the corresponding bounding box on the document canvas, and clicking a bounding box scrolls the scrutiny table to that row.
- **Confidence Outlines**:
  - High confidence (> 85%): Crisp subtle charcoal border (`#111111`).
  - Low confidence or critical mismatch: Warning border with amber fill tint (`rgba(251, 243, 219, 0.45)`).

#### Component Contract
```typescript
interface BoundingBox {
  id: string;
  fieldName: string;
  page: number;
  box: [number, number, number, number]; // [x, y, w, h] in PDF points
  confidence: number;
  hasMismatch: boolean;
}

interface EvidenceCanvasProps {
  documentUrl: string;
  boxes: BoundingBox[];
  activeBoxId: string | null;
  onBoxClick: (boxId: string) => void;
  scale?: number;
}
```

---

### Primitive F: Verification Pill Badges (`StatusPill` & `ConfidenceBadge`)

Compact indicators providing unambiguous state communication without colorful distraction.

```typescript
type StatusType = 
  | 'active'
  | 'matured'
  | 'expiring'
  | 'renewed'
  | 'released'
  | 'unconfirmed'
  | 'confirmed_simbank'
  | 'confirmed_manual'
  | 'discrepancy'
  | 'pending_clearance';

interface StatusPillProps {
  status: StatusType;
  label?: string; // Optional custom text override
}
```

Visual styling matches Section 2 token values, using subtle background tints and strong contrast text. Emojis and generic bright icons are excluded.

---

### Primitive G: Officer Reason Modal (`ReasonModal`)

Every scrutiny override, field correction, case rejection, or return action requires an explicit audit justification.

#### Features
- **Categorized Reason Selection**: Dropdown with standardized administrative clauses (for example: `Illegible seal`, `Discrepancy in beneficiary name`, `Tenure under 10 years`).
- **Free-Form Elaboration**: Plain text area for specific notes.
- **Audit Preview**: Displays the operator name, role, timestamp, and target entity before confirmation.

#### Component Contract
```typescript
interface ReasonModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (reasonCategory: string, notes: string) => void;
  title: string;
  actionButtonLabel: string;
  isDestructive?: boolean;
  predefinedReasons: string[];
}
```
