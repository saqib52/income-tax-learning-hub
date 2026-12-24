# Visual Learning Diagrams — Deductible Allowances and Tax Credits

## Structure of Deductible Allowances and Tax Credits (flowchart)

```mermaid
flowchart TD
  A["Total Income"] --> B["Less: Deductible Allowances (Sec 60, 60A, 60B, 60D)"]
  B --> C["Taxable Income"]
  C --> D["Apply Tax Rates"]
  D --> E["Tax Liability"]
  E --> F["Less: Tax Credits (Sec 61, 63, 64D, etc.)"]
  F --> G["Net Tax Payable"]
```

*Shows how deductible allowances and tax credits apply sequentially to arrive at net tax payable.*
**Sources:** `ITO-2001 > Ch. III > Pt. IX` (p. 4, STATUTORY LAW); `ITO-2001 > Ch. III > Pt. X` (pp. 4-5, STATUTORY LAW)

## Decision Tree for Education Expense Allowance (Sec. 60D) (decision_tree)

```mermaid
flowchart TD
  A["Is taxpayer an individual?"] -->|Yes| B["Is taxable income < 1.5 million PKR?"]
  A -->|No| X["Not Eligible"]
  B -->|Yes| C["Are tuition fees paid with NTN / institution name?"]
  B -->|No| X
  C -->|Yes| D["Compute allowance as lesser of 5% fee, 25% income, or 60k*children"]
  C -->|No| X
```

*Step-by-step evaluation for claiming education expense allowance under Section 60D.*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. IX > Sec. 60` (pp. 137-139, STATUTORY LAW)
