# Textile & Apparel ERP: Fit-Gap Analysis & Architectural Process Plan
**Target Application:** `ob_apparel` on Frappe Framework / ERPNext v15+  
**Target Industry:** Textile & Garment Exporters (Spinning, Knitting, Dyeing, Apparel, Export)  
**Core Architectural Doctrine:** **Reuse ERPNext Core Flows 100% as the Financial & Inventory Anchor. Bridge ONLY the Textile Gaps.**

---

## 1. Executive Statement: The Architecture Principle

> [!IMPORTANT]
> **"Zero-Core Touch" does NOT mean "Do not use ERPNext".**  
> "Zero-Core Touch" means:
> 1. **Never edit files inside `apps/frappe` or `apps/erpnext` source code.**
> 2. **Never reinvent parallel wheels:** Do NOT build detached stock ledgers, custom item valuation engines, or parallel manufacturing transaction systems.
> 3. **Reuse ERPNext Core Transactions as the Backbone:**
>    - Every material movement must post to ERPNext **`Stock Entry`** (`Stock Ledger Entry`).
>    - Every production order must anchor to ERPNext **`Work Order`** and **`BOM`**.
>    - Every commercial purchase must anchor to ERPNext **`Purchase Receipt`** and **`Purchase Order`**.
>    - Every export shipment must anchor to ERPNext **`Delivery Note`** and **`Sales Order`**.
> 4. **`ob_apparel` is the Textile Domain Extension Layer (The GAP Filler):**
>    - ERPNext tracks **Item + Warehouse + Batch (Kg) + Financial Valuation**.
>    - `ob_apparel` tracks the **Physical Shopfloor Reality**: Roll Meters, Usable Width, GSM, 4-Point ASTM Penalty Points, Cut Bundles (Plies 1–30), Dyeing Liquor Ratios, Moisture Regain Deductions, and Digital Product Passport (DPP) payloads.
>    - The custom companion DocTypes in `ob_apparel` feed directly into ERPNext's standard mappers and controllers!

---

## 2. Module-by-Module Fit-Gap Analysis Matrix

| Module | What ERPNext ALREADY DOES (The "Fit" - 100% Reused) | The Textile / Apparel Industry GAP (What ERPNext Lacks) | How `ob_apparel` Bridges the Gap (The "Bridge" Layer) |
|---|---|---|---|
| **1. Textile Setup & Masters** | • `Item`, `UOM`, `Item Group`<br>• `Workstation`, `Operation`<br>• `Company`, `Cost Center` | • Direct vs. Indirect count conversions ($C_{\text{Ne}} \leftrightarrow \text{Denier} \leftrightarrow \text{Tex}$)<br>• Theoretical GSM formulas (Woven EPI/PPI vs. Knit CPI/WPI)<br>• ASTM D5430 4-point penalty constants. | Custom masters (`Yarn Count Master`, `Fabric Construction Master`, `Textile Settings`). Pure Python math utility in `utils/conversions.py`. |
| **2. Fibre, Spinning & Yarn** | • `Purchase Receipt` (Inward in Kg)<br>• `Batch` (Lot tracking)<br>• `Stock Entry (Manufacture)` (Spinning output)<br>• `Work Order` (Spinning run) | • Invisible Moisture Regain calculation (Commercial weight deduction above 8.5% standard)<br>• Mixing bale recipe allocation (multi-bale stack management)<br>• Yarn Lea Strength testing & Minimum CSP Hard Gate G1. | Companion `Fibre Inward` calculates moisture variance and populates ERPNext `Purchase Receipt`. Custom `Yarn Lot` links 1:1 to ERPNext `Batch`, enforcing CSP validation before allowing issue to knitting. |
| **3. Fabric & Roll Control** | • `Stock Entry (Material Transfer)`<br>• `Warehouse` (Godown racks)<br>• `Batch` (Total fabric weight in Kg) | • ERPNext Batch only knows total Kg; it cannot track individual rolls with measured meters, finished GSM, cuttable width, roll splitting, and individual roll QR barcodes. | ERPNext `Batch` holds financial valuation & Kg balance. `ob_apparel` `Fabric Roll` (linked 1:1 via Serial/Batch) holds physical roll metrics, meters, and rack barcodes. |
| **4. Dyeing & Wet Processing** | • `Work Order` (Dyeing order)<br>• `BOM` (Dyes & chemical items)<br>• `Stock Entry (Material Issue)` (Chemical issue)<br>• `Stock Entry (Manufacture)` (Dyed fabric output) | • Dyeing recipe calculation based on Liquor Ratio (e.g., 1:6, 1:8) and fabric batch weight<br>• Machine capacity overload validation (Soft-flow vessels)<br>• Wet processing stage logs (Bleach, Dye, Wash temp/pH)<br>• Shade addition re-dye workflow. | `Dyeing Batch Card` groups allocated `Fabric Roll` records, validates machine capacity, and automatically triggers standard ERPNext `Stock Entry (Manufacture)` consuming chemicals and greige fabric, outputting dyed rolls. |
| **5. Fabric Inspection (4-Point)** | • Standard `Quality Inspection` (Tabular parameter pass/fail) | • ASTM D5430 4-Point penalty point formula ($1, 2, 3, 4$ points based on defect size in inches)<br>• Continuous defect stop ($> 3\text{m}$)<br>• Automated $\text{Points / } 100\text{ sq. yds}$ calculation and Grade A / Grade B / Reject quarantine gating. | `Fabric Roll Inspection` captures discrete defect meter coordinates, computes ASTM D5430 score, and automatically updates ERPNext `Batch` status to Quarantine if Rejected. |
| **6. Cutting Room Execution** | • `Work Order` (Cut Order)<br>• `BOM` (Standard fabric consumption per piece)<br>• `Stock Entry (Material Issue)`<br>• `Stock Entry (Manufacture)` | • Fabric relaxation log timer ($\ge 24\text{ hours}$ relaxation)<br>• Lay planning and table spreading consumption<br>• Cut bundle serialization by garment component (Front, Back, Sleeve) and ply sequence (001–030)<br>• Table trimmings and end-bit scrap reconciliation. | `Cut Order` anchors to ERPNext `Work Order`. `Lay Spreading Log` records actual roll consumption. Submitting generates `Cut Bundle` records and triggers ERPNext `Stock Entry (Manufacture)`, debiting finished bundles and crediting scrap warehouse. |
| **7. Sewing Floor Execution** | • `Job Card` (Operation time & operator)<br>• `Work Order` (Sewing production)<br>• `Stock Entry (Manufacture)` | • Garment bundle tracking across operations (Collar $\rightarrow$ Sleeve $\rightarrow$ Body $\rightarrow$ Hem)<br>• Mandatory trims checklist validation before sewing issue<br>• Line-wise bundle WIP tracking and operator piece rate output logs. | `Sewing Issue` transfers bundles to active sewing lines with trims checklist. `Sewing Production Entry` logs bundle progress and completes standard ERPNext `Job Card` records. |
| **8. Garment Quality & AQL** | • `Quality Inspection` (Basic pass/fail) | • 100% endline table checking (stitch defects, puckering, stains)<br>• ISO 2859 / AQL 1.5, 2.5, 4.0 sampling table lookup based on shipment carton lot size<br>• Defect classification (Critical, Major, Minor) with Ac / Re thresholds. | `Garment Inspection` captures sewing line defects. `AQL Inspection Audit` auto-pulls sample size from order quantity and enforces Hard Gate on ERPNext `Delivery Note`. |
| **9. Garment Finishing & Packing** | • `Stock Entry (Repack)`<br>• `Item` (Finished Garment SKU) | • Garment washing batch chemical recipes and cycle logs<br>• Finishing floor tracking (trimming, steam pressing, hangtag attachment)<br>• Carton packing matrix (Solid size-color pack vs. Assorted ratio pack). | `Garment Wash Batch` handles finishing recipes. `Packing Carton` groups passed garments into export cartons and updates ERPNext packable inventory balance. |
| **10. Packing & Export Logistics** | • `Delivery Note`<br>• `Sales Invoice`<br>• `Shipment` | • Container stuffing allocation (20ft / 40ft High Cube)<br>• Export document checklist (Commercial Invoice, Packing List, Bill of Lading, Certificate of Origin, REX Form)<br>• Gatekeeper blocking shipping release if documents are pending. | Links directly to ERPNext `Delivery Note`. `Shipment` doc enforces mandatory export document checklist before container gate release. |
| **11. Style & PLM (Tech Pack)** | • `Item Master` (Product template & variants)<br>• `BOM` (Standard Bill of Materials) | • Garment Tech Pack hierarchy (Artwork, Flats, Colorways)<br>• Multi-size Point of Measure (POM) graded measurement charts with tolerances<br>• Multi-stage buyer sample approval cycle (Proto $\rightarrow$ Fit $\rightarrow$ Size Set $\rightarrow$ PP Sample) with Hard Gate G6. | `Style Master` acts as the master engineering template that generates ERPNext `Item` variants and `BOM`. `Sample Approval` enforces Hard Gate G6 blocking `Work Order` creation until PP sample is approved. |
| **12. Costing & Budgeting** | • `Quotation`<br>• `Sales Order`<br>• `Budget` (Financial account level) | • Industrial Engineering (IE) sewing operation breakdown with SAM/SMV minutes<br>• Cut & Make (CM) tailor labor costing per dozen/piece<br>• Order-level material budget lock (capping purchase order rates against pre-costing). | `Operation Breakdown` computes garment SAM/SMV. `Pre Costing Sheet` calculates FOB quoted price. Upon `Sales Order` confirmation, `Order Budget` freezes material cost caps and blocks exceeding ERPNext `Purchase Orders`. |
| **13. Subcontracting Extension** | • `Subcontracting Order`<br>• `Subcontracting Receipt`<br>• `Stock Entry (Send to Subcontractor)` | • Statutory outward job work challans (Annexure format) for cut panels/bundles<br>• Subcontractor Service Level Agreement (SLA) turnaround days tracking<br>• Process loss variance vs. contractual cap and automated Purchase Debit Note generation for damaged panels. | Integrates with ERPNext `Subcontracting Order`. `Job Work Challan` tracks panels sent to printers/embroiderers. `Job Work Loss Entry` calculates vendor damage and generates standard ERPNext `Purchase Debit Note`. |
| **14. Compliance & DPP** | • `Supplier Master`<br>• `Quality Inspection` | • Environmental and social certificate registry (GOTS, OEKO-TEX, ZDHC, SMETA, WRAP)<br>• Automated daily expiry cron alerts (60, 30, 7 days)<br>• Bidirectional fiber-to-garment traceback engine in $< 15$ seconds<br>• EU ESPR Digital Product Passport (DPP) data payload (JSON-LD) and GS1 2D QR Code generator. | `Certificate Record` and `Supplier Compliance Profile` enforce gatekeepers on ERPNext `Purchase Order` and `Purchase Receipt`. `Product DPP Record` aggregates style, origin, fiber %, and care data into a 2D QR Code. |

---

## 3. The Unified Transaction Data Flow Architecture

```mermaid
flowchart TD
    subgraph "1. Procurement & Fibre Intake"
        PO[ERPNext Purchase Order] --> PR[ERPNext Purchase Receipt]
        FI[ob_apparel Fibre Inward] -.->|Moisture Deduction| PR
        PR --> BATCH_FIBRE[ERPNext Batch: Cotton Bales in Kg]
    end

    subgraph "2. Spinning (Fibre to Yarn)"
        WO_SPIN[ERPNext Work Order: Spinning] --> SE_SPIN_ISSUE[ERPNext Stock Entry: Material Transfer]
        BATCH_FIBRE --> SE_SPIN_ISSUE
        SE_SPIN_ISSUE --> SE_SPIN_MANUF[ERPNext Stock Entry: Manufacture]
        SE_SPIN_MANUF --> BATCH_YARN[ERPNext Batch: Yarn Cones in Kg]
        YL[ob_apparel Yarn Lot] -.->|CSP QA Gate G1| BATCH_YARN
    end

    subgraph "3. Knitting & Dyeing"
        WO_DYE[ERPNext Work Order: Dyeing] --> SE_DYE_ISSUE[ERPNext Stock Entry: Issue Dyes/Chemicals]
        BATCH_YARN --> SE_DYE_ISSUE
        DBC[ob_apparel Dyeing Batch Card] -.->|Liquor Ratio Recipe| WO_DYE
        SE_DYE_ISSUE --> SE_DYE_MANUF[ERPNext Stock Entry: Manufacture]
        SE_DYE_MANUF --> BATCH_FABRIC[ERPNext Batch: Dyed Fabric in Kg]
        FR[ob_apparel Fabric Roll] -.->|Meters, GSM, Barcode| BATCH_FABRIC
        QC_4PT[ob_apparel 4-Point Inspection] -.->|ASTM Pass/Quarantine Gate| FR
    end

    subgraph "4. Cutting & Sewing"
        SO[ERPNext Sales Order] --> WO_GARMENT[ERPNext Work Order: Garmenting]
        CO[ob_apparel Cut Order] -.->|Lay Plan & Spreading| WO_GARMENT
        FR -->|QC Passed Only| SE_CUT_ISSUE[ERPNext Stock Entry: Issue to Cutting]
        SE_CUT_ISSUE --> SE_CUT_MANUF[ERPNext Stock Entry: Manufacture Bundles]
        SE_CUT_MANUF --> CB[ob_apparel Cut Bundles: Plies 001-030]
        CB --> SEW_ENTRY[ob_apparel Sewing Production Entry]
        SEW_ENTRY --> JC[ERPNext Job Cards: Operations Completed]
    end

    subgraph "5. Finishing, Packing & Export"
        JC --> SE_GARMENT_MANUF[ERPNext Stock Entry: Finished Garment]
        SE_GARMENT_MANUF --> PC[ob_apparel Packing Carton: Assorted Ratio]
        PC --> DN[ERPNext Delivery Note]
        DN --> SI[ERPNext Sales Invoice]
        DN --> SHP[ob_apparel Shipment: Container & Export Docs]
        SHP --> DPP[ob_apparel Product DPP: GS1 2D QR Code]
    end
```

---

## 4. Phased Implementation Roadmap

```
┌────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: SHOPFLOOR MANUFACTURING & PHYSICAL TRACEABILITY (CORE MVP)   │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Textile Setup & Masters (Counts, Conversions, Machines, Shifts)     │
│ 2. Fibre Inward & Spinning Work Order Integration                      │
│ 3. Fabric Roll Master & Godown Rack Decoupled Inventory (Meters vs Kg) │
│ 4. Dyeing Batch Card & Recipe Machine Integration                      │
│ 5. ASTM D5430 4-Point Roll Inspection & Quarantine Hard Gate           │
│ 6. Cutting Execution (Lay Spreading, Roll Consumption, Cut Bundles)   │
│ 7. Sewing Floor (Line Master, Trims Checklist Issue, Bundle WIP)      │
│ 8. Garment Quality (Endline QC, AQL 2.5 Final Carton Audit)            │
│ 9. Garment Finishing & Carton Packing Ratios                           │
│ 10. Packing List, Container Stuffing & Shipping Document Checklist     │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: COMMERCIALS, SUBCONTRACTING & DIGITAL PRODUCT PASSPORT        │
├────────────────────────────────────────────────────────────────────────┤
│ 11. Style Master & PLM (Tech Pack, Graded POM, PP Sample Approval Gate)│
│ 12. Costing & Budgeting (SAM/SMV Breakdown, Pre-Costing, Budget Lock) │
│ 13. Subcontracting Extension (Job Work Challans, Spoilage Debit Notes) │
│ 14. Supplier Compliance & Certificate Management (GOTS, Oeko, Expiry)  │
│ 15. Digital Product Passport (DPP Data Model, GS1 2D QR Code Web View) │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Architectural Non-Negotiables (Zero-Core & SOLID Checklist)

1. **No Core Modification:**
   - Run `git status` on `apps/frappe` and `apps/erpnext` before and after every sprint. It must return **0 changed files**.
2. **Standard Document Mappers:**
   - Always use ERPNext's official mapper functions (e.g. `make_stock_entry`, `make_work_order`) to create dependent transactions.
3. **Decoupled Financial & Physical Data:**
   - ERPNext `Batch` and `Stock Ledger Entry` track stock value and quantity in **Kilograms**.
   - `ob_apparel` companion records (`Fabric Roll`, `Cut Bundle`) track physical length in **Meters**, width in **Inches**, density in **GSM**, and unique QR barcodes.
4. **Defensive Programming:**
   - Always wrap decimal calculations in `frappe.utils.flt(val, precision)`.
   - Never suppress standard `frappe.ValidationError` exceptions.
