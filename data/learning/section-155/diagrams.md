# Visual Learning Diagrams — Section 155

## Section 155 Property Rent Tax Applicability Decision Tree (flowchart)

```mermaid
flowchart TD
  A["Start: Rent Payment (Sec. 155)"] --> B{"Who is the recipient?"}
  B -->|Individual or AOP| C{"Gross Rent <= Rs. 150,000?"}
  B -->|Company| D{"Gross Rent <= Rs. 400,000?"}
  C -->|Yes| E["Tax Rate: Nil"]
  C -->|No| F["Apply Individual/AOP Slab Rates"]
  D -->|Yes| G["Tax Rate: 5% of gross rent"]
  D -->|No| H["Apply Higher Company Slabs"]
```

*Decision tree for determining tax withholding applicability under Section 155 based on recipient type and rent amount.*
**Sources:** `ITO-2001 > Ch. X > Pt. V > Div. III` (p. 9, STATUTORY LAW); `ITO-2001 > Sch. FIRST > Pt. III > Div. IV` (pp. 566-569, STATUTORY LAW)

## Individual & AOP Rent Slab Decision Tree (flowchart)

```mermaid
flowchart TD
  A["Individual/AOP Gross Rent"] --> B{"Does not exceed Rs. 150,000?"}
  B -->|Yes| C["Nil Tax"]
  B -->|No| D{"Exceeds Rs. 150k but <= Rs. 400k?"}
  D -->|Yes| E["5% of amount exceeding Rs. 150,000"]
  D -->|No| F["Check higher slabs (up to 1M and above)"]
```

*Decision tree for individual and AOP rent slabs under First Schedule Part III Division V.*
**Sources:** `ITO-2001 > Sch. FIRST > Pt. III > Div. IV` (pp. 566-569, STATUTORY LAW)

## Company Rent Slab Decision Tree (flowchart)

```mermaid
flowchart TD
  A["Company Gross Rent"] --> B{"Does not exceed Rs. 400,000?"}
  B -->|Yes| C["5% of gross amount of rent"]
  B -->|No| D{"Exceeds Rs. 400k but <= Rs. 1,000,000?"}
  D -->|Yes| E["Rs. 20,000 plus 7.5% of amount exceeding Rs. 400,000"]
  D -->|No| F["Apply slab for rent exceeding Rs. 1,000,000"]
```

*Decision tree for company rent tax deduction slabs.*
**Sources:** `ITO-2001 > Sch. FIRST > Pt. III > Div. IV` (pp. 566-569, STATUTORY LAW)

## Concept Map of Section 155 in Withholding Framework (flowchart)

```mermaid
flowchart TD
  A["ITO-2001 Ch. X Pt. V Div. III"] --> B["Section 155: Rent of Immovable Property"]
  B --> C["First Schedule Part III Division V Rates"]
  C --> D["Individual and AOP Slabs"]
  C --> E["Company Slabs"]
```

*Concept map showing where Section 155 fits within the Ordinance and Schedule structure.*
**Sources:** `ITO-2001 > Ch. X > Pt. V > Div. III` (p. 9, STATUTORY LAW); `ITO-2001 > Sch. FIRST > Pt. III > Div. IV` (pp. 566-569, STATUTORY LAW)

## Tax Deductor Compliance Check (flowchart)

```mermaid
flowchart TD
  A["Making Rent Payment"] --> B{"Is property immovable?"}
  B -->|Yes| C["Deduct tax under Section 155"]
  B -->|No| D["Not covered under Section 155"]
  C --> E["Deposit tax to government treasury"]
```

*Compliance workflow for withholding agents paying property rent.*
**Sources:** `ITO-2001 > Ch. X > Pt. V > Div. III` (p. 9, STATUTORY LAW)
