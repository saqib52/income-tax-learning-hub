# Visual Learning Diagrams — Heads of Income - Section 11 and Section 12

## Classification of Income Heads (Section 11) (flowchart)

```mermaid
flowchart TD
  A["Total Income (Sec. 10)"] --> B["All Income Classification (Sec. 11)"]
  B --> C1["Salary (Sec. 12)"]
  B --> C2["Income from Property"]
  B --> C3["Income from Business"]
  B --> C4["Capital Gains"]
  B --> C5["Income from Other Sources"]
```

*Shows how all income is segregated into five statutory heads under Section 11.*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. I` (pp. 66-68, STATUTORY LAW)

## Taxability Decision Tree for Employee Allowances (Section 12) (decision_tree)

```mermaid
flowchart TD
  A["Amount Received as Allowance"] --> B{"Paid on fixed monthly basis or %?"}
  B -- Yes --> C["Taxable under Head Salary (Sec. 12)"]
  B -- No --> D{"Wholly, exclusively and actually spent on employer's duties?"}
  D -- Yes --> E["Exempt from Tax"]
  D -- No --> C
```

*Decision tree illustrating when an employee allowance is taxable versus exempt under Section 12.*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. II` (pp. 68-76, STATUTORY LAW)
