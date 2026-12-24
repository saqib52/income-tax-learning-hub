# Visual Learning Diagrams — capital gain 38(5)

## Section 38(5) Personal Capital Asset Loss Disallowance Decision Tree (decision_tree)

```mermaid
flowchart TD
  A["Disposal of Capital Asset at a Loss"] --> B{"Is the asset listed in Sec. 38(5)?"}
  B -->|"Painting / Sculpture / Art (Sec. 38(5)(a))"| X["Loss Disallowed (Sec. 38(5))"]
  B -->|"Jewellery (Sec. 38(5)(b))"| X
  B -->|"Rare Manuscript / Book (Sec. 38(5)(c))"| X
  B -->|"Postage Stamp / Cover (Sec. 38(5)(d))"| X
  B -->|"Coin / Medallion (Sec. 38(5)(e))"| X
  B -->|"Antique (Sec. 38(5)(f))"| X
  B -->|"Other Capital Asset"| C{"Would gain be chargeable to tax?"}
  C -->|"No"| Y["Loss Disallowed (Sec. 38(2))"]
  C -->|"Yes"| Z["Loss Recognized (Sec. 38(1))"]
```

*Step-by-step decision tree for evaluating capital loss disallowance under Section 38(5) and Section 38(2).*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. V` (pp. 108-115, STATUTORY LAW)

## Capital Loss Recognition & Chargeability Test (Sec. 38(2)) (decision_tree)

```mermaid
flowchart TD
  A["Assess Asset Gain Taxability"] --> B{"If sold at a gain, is gain taxable?"}
  B -->|"No (Exempt Gain)"| C["Section 38(2) Applies: No loss shall be deducted"]
  B -->|"Yes (Taxable Gain)"| D{"Is asset covered under Sec. 38(5)?"}
  D -->|"Yes"| E["Section 38(5) Applies: No loss recognized"]
  D -->|"No"| F["Section 38(1) Applies: Loss allowed as deduction"]
```

*Decision flowchart illustrating chargeability test under Section 38(2) combined with Section 38(5) disallowances.*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. V` (pp. 108-115, STATUTORY LAW)

## Section 38(3) Capital Loss Computation Formula Workflow (flowchart)

```mermaid
flowchart TD
  A["Determine Cost of Asset (A)"] --> B["Apply Sec. 37(4) per Sec. 38(4)"]
  B --> C["Determine Consideration Received (B)"]
  C --> D["Calculate Loss = A - B (Sec. 38(3))"]
  D --> E{"Is asset under Sec. 38(5) or Sec. 38(2)?"}
  E -->|"Yes"| F["Loss = PKR 0 (Unrecognized)"]
  E -->|"No"| G["Deductible Loss Recognized"]
```

*Workflow showing computation of capital loss using formula A - B and statutory filters.*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. V` (pp. 108-115, STATUTORY LAW)

## Classification Test for Section 38(5) Asset Categories (decision_tree)

```mermaid
flowchart TD
  A["Disposed Asset Item"] --> B{"Item Category Test"}
  B -->|"Painting / Drawing / Sculpture"| C["Sec. 38(5)(a) Non-Recognition"]
  B -->|"Jewellery"| D["Sec. 38(5)(b) Non-Recognition"]
  B -->|"Rare Manuscript / Book"| E["Sec. 38(5)(c) Non-Recognition"]
  B -->|"Postage Stamp / First Day Cover"| F["Sec. 38(5)(d) Non-Recognition"]
  B -->|"Coin / Medallion"| G["Sec. 38(5)(e) Non-Recognition"]
  B -->|"Antique"| H["Sec. 38(5)(f) Non-Recognition"]
  B -->|"Standard Capital Asset"| I["Proceed to Sec. 38(1) & 38(2) Test"]
```

*Classification test mapping asset types directly to sub-clauses (a) through (f) of Section 38(5).*
**Sources:** `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. V` (pp. 108-115, STATUTORY LAW)

## Structure of Capital Gains Loss Provisions (Part V) (concept_map)

```mermaid
flowchart TD
  A["Part V: Capital Gains"] --> B["Sec. 37: Capital Gains"]
  A --> C["Sec. 37A: Securities Capital Gains"]
  A --> D["Sec. 38: Deduction of Losses"]
  D --> D1["38(1): Loss deduction allowed"]
  D --> D2["38(2): No deduction if gain exempt"]
  D --> D3["38(3): Formula A - B"]
  D --> D4["38(4): Cost determination (Sec. 37(4))"]
  D --> D5["38(5): 6 Non-recognized Loss Assets"]
```

*Concept map linking Part V statutory provisions on Capital Gains and Capital Losses.*
**Sources:** `ITO-2001 > Ch. III > Pt. V` (p. 3, STATUTORY LAW); `ITO-2001 > Sch. FOURTEENTH > Ch. III > Pt. V` (pp. 108-115, STATUTORY LAW)
