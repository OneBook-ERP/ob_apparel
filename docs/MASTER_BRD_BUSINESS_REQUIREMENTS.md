# Master Business Requirements Document (BRD)
## Textile & Apparel Manufacturing ERP (`ob_apparel`)
**Version:** 2.0 (Clean Architecture & Full Fit-Gap Alignment)  
**Target Industry:** Indian Textile & Apparel Exporters (Spinning, Knitting, Weaving, Dyeing, Garmenting)  
**Primary Hubs:** Tirupur, Surat, Coimbatore, Ludhiana  
**Framework:** Zero-Core Extension Layer for Frappe / ERPNext  
**Source of Truth:** `Fiber, Spinning and Yarn (2).xlsx` (353 Work Breakdown Rows)

---

## 1. Project Background & Business Intent

### 1.1 The Industry Reality
Textile and apparel manufacturing in India operates on thin margins ($8\% - 15\%$) with severe international compliance, quality, and delivery pressures. A single delayed container can result in air-freight penalties costing millions of rupees, and an undetected chemical contamination (e.g. prohibited Azo dyes) can cause port rejection by European Union or US customs.

Most factories face distinct operational disconnects:
1. **Raw Material Invisible Loss:** Cotton hygroscopic moisture regain (paying for water weight instead of dry cotton).
2. **Fabric Roll Disconnect:** Standard ERPs manage fabric in total kilograms, but cutting rooms cut in linear meters, roll usable widths, and roll-wise GSM variations.
3. **Traceability Breakage:** When a buyer reports a defect on a polo shirt in Europe, the factory takes weeks to determine which knitting machine, dye lot, or spinning mill produced that fabric.
4. **Compliance Audit Overload:** Managing separate paper files for GOTS (Organic), OEKO-TEX (Chemical), SEDEX/SMETA (Social), and preparing for the mandatory **EU Digital Product Passport (DPP)**.

### 1.2 Core Architectural Principle: Reuse ERPNext, Do Not Re-invent It
This project does **NOT** build a detached, parallel ERP. It builds an **industry-specific extension layer on top of ERPNext**:
- **ERPNext Core** handles accounting, general ledger, standard valuation, basic buying/selling, and core stock ledger entries (`Stock Entry`).
- **`ob_apparel`** handles the physical textile shopfloor reality (roll meters, GSM, cut bundles, 4-point ASTM grading, dye recipes, and DPP passports) and **plugs directly into ERPNext's Work Orders and Stock Entries**.

---

## 2. End-to-End Business Flow Diagram

```
[ STAGE 1: FIBRE & SPINNING ]
  Raw Cotton Bales Inward (Moisture Deduction) 
  ──► Mixing / Blend Recipe 
  ──► Spinning Machine Run (Carding, Combing, Ring Frame) 
  ──► Waste & Noil Reconciliation 
  ──► Yarn Lot Release (Min CSP Gate G1)

[ STAGE 2: KNITTING & DYEING ]
  Yarn Issue to Knitting / Weaving 
  ──► Greige Fabric Roll Receipt & Scale Weighing 
  ──► Dyeing Recipe Formulation (Liquor Ratio) 
  ──► Soft-Flow Dyeing Machine Batch Card 
  ──► Shade Matching (Lab Dip Light Box) & Fastness QC 
  ──► Finished Compacted Fabric Roll (Meters, Width, GSM)

[ STAGE 3: INSPECTION & CUTTING ]
  ASTM D5430 4-Point Roll Audit (Grade A / B / Reject Quarantine Gate) 
  ──► Fabric Relaxation Log (24h timer) 
  ──► Cut Order & Table Spreading 
  ──► Knife Cutting & Cut Bundle Serialization (Plies 001–030) 
  ──► Cutting Room Waste & End-Bit Scrap Reconciliation

[ STAGE 4: SEWING & QUALITY ]
  Sewing Line Allocation & Trims Checklist Issue 
  ──► Sequential Operation Stitching (Collar ──► Sleeve ──► Body ──► Hem) 
  ──► Operator Output & Sewing Floor WIP Tracking 
  ──► End-of-Line 100% Quality Inspection (Pass / Rework / Reject) 
  ──► Inspection Quarantine Hold (Lines with > 5% defect rate)

[ STAGE 5: FINISHING, PACKING & EXPORT ]
  Garment Washing Batch & Finishing Stages (Trimming, Ironing, Hangtag) 
  ──► Polybagging & Carton Ratio Packing (Solid / Assorted Size-Color Pack) 
  ──► Final AQL 2.5 Pre-Shipment Audit (Pass / Fail Gate) 
  ──► Container Stuffing & Export Commercial Documentation 
  ──► Digital Product Passport (DPP) GS1 2D QR Code Generation
```

---

## 3. High-Level Business Requirements by Module

### TM01: Textile Setup & Masters
- **BR-01.1:** System must maintain standardized yarn counts across English Count ($\text{Ne}$), Denier ($\text{D}$), and $\text{Tex}$ with automated mathematical conversions.
- **BR-01.2:** System must enforce that multi-fiber blend recipes total exactly $100.00\%$.
- **BR-01.3:** System must register all factory machines across departments (Spinning, Dyeing, Cutting, Sewing) with daily rated capacities and shift working hours.

### TM02: Fibre, Spinning & Yarn
- **BR-02.1:** System must record gross, tare, and net weights of incoming cotton trucks, measure moisture probe %, and automatically deduct excess water weight above the statutory $8.5\%$ standard.
- **BR-02.2:** System must maintain bale lot stacks in godown, transition lots from `Quarantine` to `Released`, and track blending recipe issues.
- **BR-02.3:** System must record yarn doffs, measure Lea Strength and Count, calculate Count Strength Product ($\text{CSP} = \text{Count} \times \text{Strength}$), and strictly block issue to knitting if $\text{CSP} < \text{Minimum Required}$ (Hard Gate G1).
- **BR-02.4:** System must reconcile spinning shift waste (Comber Noil, Card Fly, Pneumafil) and invisible moisture loss.

### TM03: Fabric & Roll Control
- **BR-03.1:** System must record individual fabric rolls upon arrival, verify scale weight against mill delivery challan, and flag weight variance exceeding $\pm 1.5\%$.
- **BR-03.2:** System must assign unique barcodes to every fabric roll, recording measured meters, finished GSM, cuttable width, and physical godown rack locations.
- **BR-03.3:** System must manage roll splitting and track remnant end-pieces $(> 2\text{m})$ returned to stores.

### TM04: Dyeing & Wet Processing
- **BR-04.1:** System must configure laboratory shade recipes per 100 kg fabric with liquor ratios (e.g. 1:6, 1:8) and chemical dosages. Only `Approved` recipes can be used in production.
- **BR-04.2:** System must create Dyeing Batch Cards linking specific greige rolls, validate machine vessel capacity (blocking $> 10\%$ overloading), and issue required chemicals.
- **BR-04.3:** System must log wet processing stages (Scour, Bleach, Dye, Wash, Soften, Unload) with timestamps, temperature, and pH.
- **BR-04.4:** System must record shade matching results against lab dip and rub/wash fastness ratings. Off-shade batches trigger a controlled re-dye chemical topping workflow.
- **BR-04.5:** System must record finished delivered roll weight, compute process yield / loss %, and update finished fabric inventory.

### TM05: Fabric Quality Inspection (4-Point System)
- **BR-05.1:** System must implement international ASTM D5430 4-point inspection, mapping visual defects (1, 2, 3, 4 points) by linear meter coordinates.
- **BR-05.2:** System must automatically compute Points per 100 Square Yards:
  $$\text{Points / } 100\text{ sq. yds} = \frac{\text{Total Penalty Points} \times 3600}{\text{Inspected Length (yds)} \times \text{Usable Width (inches)}}$$
- **BR-05.3:** System must auto-grade rolls: Grade A ($\le 28$ pts), Grade B ($29 - 40$ pts), and Reject ($> 40$ pts).
- **BR-05.4 (Hard Gate):** System must strictly prevent uninspected or rejected rolls from being issued to the cutting room table.

### TM06: Cutting Room Execution
- **BR-06.1:** System must track fabric relaxation logs, enforcing a minimum 24-hour resting timer for knitted rolls before cutting.
- **BR-06.2:** System must record lay planning, plies spread, and actual fabric roll kilograms consumed on the cutting table.
- **BR-06.3:** System must generate numbered Cut Bundles grouped by garment component (Front, Back, Sleeve, Collar) and ply range (e.g. 001–030), maintaining unbroken backward traceability to source fabric rolls.
- **BR-06.4:** System must weigh table trimmings, side cuts, and roll end-bits, debiting scrap warehouse and reconciling cutting mass balance.

### TM07: Sewing Floor Execution
- **BR-07.1:** System must maintain active sewing lines with assigned supervisors and daily capacity.
- **BR-07.2:** System must issue cut bundles to sewing lines with a mandatory trims checklist (Labels, Threads, Buttons, Zippers).
- **BR-07.3:** System must record operator-wise and bundle-wise production entries, maintaining real-time Sewing WIP by order, style, line, and operation.
- **BR-07.4:** System must track line rework and scrap, ensuring $\text{Input Qty} = \text{Good} + \text{Rework} + \text{Reject}$.

### TM08: Garment Quality & AQL
- **BR-08.1:** System must record 100% end-of-line checking, logging stitch defects, puckering, stains, and shade variance.
- **BR-08.2:** System must enforce an operational Quarantine Hold on sewing lines or bundle lots with defect rates $> 5\%$.
- **BR-08.3:** System must implement ISO 2859 / AQL 2.5 final pre-shipment carton audits, auto-determining sample pull size and max allowable defects based on total shipment pieces.
- **BR-08.4 (Hard Gate):** A failed AQL audit locks shipment packing release and triggers a mandatory CAPA ticket.

### TM09: Garment Finishing & Packing
- **BR-09.1:** System must record garment washing batch cycles (enzyme, silicone, bio-polish) and deduct chemical inventory.
- **BR-09.2:** System must track thread trimming, steam pressing, and price hangtag attachment.
- **BR-09.3:** System must manage carton packing ratios: solid size-color packs and assorted ratio pre-packs, updating packable inventory.

### TM10: Packing & Export Logistics
- **BR-10.1:** System must allocate packed export cartons to 20ft / 40ft container shipping lots against confirmed Sales Orders.
- **BR-10.2:** System must maintain an export document checklist (Commercial Invoice, Packing List, Bill of Lading, Certificate of Origin, REX Form) and block container dispatch if mandatory documents are missing.

### TM11: Style & PLM (Tech Pack)
- **BR-11.1:** System must maintain complete garment Tech Packs with sketch artwork, size scales, and Pantone colorways.
- **BR-11.2:** System must record graded measurement charts (POM) with base sizes and allowable plus/minus tolerances in cm/inches.
- **BR-11.3:** System must build multi-level Bill of Materials (BOM) calculating fabric and trim consumption per piece/dozen with wastage allowances.
- **BR-11.4 (Hard Gate G6):** System must block bulk cutting work orders until buyer Pre-Production (PP) sample approval is officially signed off.

### TM12: Costing & Budgeting
- **BR-12.1:** System must calculate garment stitching Standard Minute Value (SAM/SMV) through operation breakdown, computing tailor labor Cut & Make (CM) cost.
- **BR-12.2:** System must aggregate fabric, trims, CM labor, overheads, and profit margin into a Pre-Costing Sheet, blocking quotes with margins $< 15\%$.
- **BR-12.3:** System must lock confirmed Sales Order costing as an immutable Order Budget, preventing purchase officers from placing Purchase Orders that exceed budgeted material costs.

### TM13: Subcontracting Extension
- **BR-13.1:** System must maintain vendor job work rate cards and Service Level Agreements (SLA turnaround days) for printing, embroidery, and washing.
- **BR-13.2:** System must generate outward statutory job work challans, transferring cut panels from factory WIP to subcontractor WIP.
- **BR-13.3:** System must inspect incoming panels, calculate ruined panel value exceeding contractual loss caps, and automatically generate a Purchase Debit Note against vendor payables.

### TM14: Supplier Compliance & Certificate Management
- **BR-14.1:** System must maintain a centralized certificate repository for GOTS, GRS, OEKO-TEX, ZDHC, SMETA, and statutory licenses with document attachments.
- **BR-14.2:** System must run automated daily background cron jobs scanning validity dates, sending email warnings at 60, 30, and 7 days, and auto-marking expired certificates.
- **BR-14.3 (Hard Gate):** System must strictly block creating Purchase Orders or receiving goods from `Expired` or `Blocked` suppliers.
- **BR-14.4:** System must provide bidirectional traceability: tracing any garment barcode backward to raw cotton bale in $< 15$ seconds, or tracing contaminated dye lots forward to all affected cartons.

### TM15: Digital Product Passport (DPP)
- **BR-15.1:** System must consolidate product passport data required by EU ESPR (GTIN, style, fiber composition, country of origin, manufacturing facilities, chemical compliance, wash care instructions, durability, recyclability).
- **BR-15.2:** System must auto-populate $95\%$ of DPP attributes from upstream Work Orders and BOMs without manual re-entry.
- **BR-15.3:** System must validate 100% data completeness before generating a standard GS1 2D QR Code.
- **BR-15.4:** Scanning the QR code opens a mobile-optimized public web page displaying consumer sustainability facts while keeping internal factory costs and margins confidential.

---

## 4. Phased Delivery Roadmap

```
┌────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: FOUNDATION & MANUFACTURING EXECUTION (CORE MVP)               │
├────────────────────────────────────────────────────────────────────────┤
│ Target: Get the factory floor live with accurate inventory & ledger    │
│ • TM01: Textile Setup & Masters                                        │
│ • TM02: Fibre, Spinning & Yarn Control                                 │
│ • TM03: Fabric & Roll Control (Decoupled Inventory: Meters vs Kg)      │
│ • TM04: Dyeing & Wet Processing                                        │
│ • TM05: Fabric Quality Inspection (ASTM 4-Point Hard Gate)             │
│ • TM06: Cutting Room Execution (Spreading, Bundles, Scrap)             │
│ • TM07: Sewing Floor Execution (Line WIP, Bundle Entries)              │
│ • TM08: Garment Quality & AQL (Endline QC, AQL 2.5 Audit)              │
│ • TM09: Garment Finishing & Carton Packing                             │
│ • TM10: Packing & Export Logistics                                     │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: COMMERCIALS, SUBCONTRACTING & DIGITAL PRODUCT PASSPORT        │
├────────────────────────────────────────────────────────────────────────┤
│ Target: Advanced pre-production, costing, vendor governance, and DPP   │
│ • TM11: Style Master & PLM (Tech Pack, POM, PP Sample Gate G6)         │
│ • TM12: Costing & Budgeting (SAM/SMV, Pre-Costing, Order Budget Lock)  │
│ • TM13: Subcontracting Extension (Job Work Challans, Debit Notes)      │
│ • TM14: Supplier Compliance & Certificate Management (GOTS, Expiry)    │
│ • TM15: Digital Product Passport (EU ESPR Payload, GS1 2D QR Code)     │
└────────────────────────────────────────────────────────────────────────┘
```
