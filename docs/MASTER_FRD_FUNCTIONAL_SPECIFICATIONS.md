# Master Functional Requirements Document (FRD)
## Textile & Apparel Manufacturing ERP (`ob_apparel`)
**Version:** 2.0 (Zero-Core Extension Layer for Frappe & ERPNext v15+)  
**Architectural Standard:** SOLID Principles, DeepWiki Patterns, Decoupled Inventory  
**Source of Truth:** `Fiber, Spinning and Yarn (2).xlsx`

---

## 1. Technical Architecture & Document Integration Schema

### 1.1 The Bridge Pattern: Connecting Textile Floor to ERPNext Core

```
       [ Textile Shopfloor Realities ]               [ ERPNext Standard Core ]
       
   Fibre Inward (Moisture Deduction)    ──► feeds ──► Purchase Receipt (Ledger Inward)
   Yarn Lot (Lea Strength & CSP Gate)   ──► links ──► Batch (Valuation & Kg Balance)
   Fabric Roll (Meters, GSM, Barcode)   ──► links ──► Serial No / Batch (Godown Stock)
   Dyeing Batch Card (Liquor Ratio)     ──► creates ──► Work Order & Stock Entry (Manufacture)
   Cut Order & Spreading (Plies 1-30)   ──► creates ──► Stock Entry (Material Transfer / Manuf)
   Cut Bundle (Front, Back, Sleeve)     ──► updates ──► Job Card (Operation Step Completion)
   AQL 2.5 Carton Audit (Pass / Fail)   ──► gates   ──► Delivery Note (Submission Lock)
   Shipment & Export Checklist          ──► gates   ──► Sales Invoice & Shipping Release
   Product DPP Record (2D QR Code)      ──► exports ──► GS1 Digital Link Web View
```

---

## 2. Detailed Functional Specifications by Module

### TM01: Textile Setup & Masters
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Yarn Count Master` | `count_name` (Data), `count_system` (Select: English Ne, Denier, Tex, Metric Nm), `count_value` (Float), `conversion_ne` (Float, Read-only). | `Item` (UOM / Specs) | Python utility in `utils/conversions.py` auto-computes equivalent English Count Ne, Denier, and Tex. Blocks `count_value <= 0`. |
| `Fabric Construction Master` | `construction_code` (Data), `fabric_type` (Select: Single Jersey, Rib, Pique, Twill), `target_gsm` (Float), `epi` (Int), `ppi` (Int). | `Item Master` | Auto-calculates theoretical GSM for woven cloth ($\text{GSM} \approx (\text{EPI}/\text{Ne} + \text{PPI}/\text{Ne}) \times 25.6$). |
| `Machine Master` | `machine_code` (Data), `machine_name` (Data), `department` (Select: Spinning, Dyeing, Cutting, Sewing), `daily_capacity` (Float), `power_rating_kw` (Float). | `Workstation` | Auto-capitalizes `machine_code` on save. Enforces uniqueness. Links to ERPNext `Workstation`. |
| `Shift Master` | `shift_name` (Data), `start_time` (Time), `end_time` (Time), `break_minutes` (Int), `net_hours` (Float, Read-only). | `Company` | Computes net production hours ($\text{End Time} - \text{Start Time} - \text{Break Mins}$). Validates $\text{start} < \text{end}$. |

---

### TM02: Fibre, Spinning & Yarn
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Fibre Inward` | `inward_id` (Naming Series), `purchase_receipt` (Link), `supplier` (Link), `gross_weight` (Float), `tare_weight` (Float), `net_weight` (Float), `moisture_pct` (Float), `commercial_weight` (Float). | `Purchase Receipt`, `Batch` | If `moisture_pct > 8.5%`: $\text{Commercial Wt} = \text{Net Wt} \times \frac{100 + 8.5}{100 + \text{Moisture \%}}$. Automatically updates accepted quantity on ERPNext `Purchase Receipt`. |
| `Fibre Lot` | `lot_no` (Data, Unique), `warehouse` (Link), `cotton_origin` (Data), `total_bales` (Int), `net_weight_kg` (Float), `status` (Select: Quarantine Hold, Released, Rejected). | `Batch`, `Warehouse` | Starts in `Quarantine Hold`. Once lab fiber testing passes, status updates to `Released`. Blocks mixing issue if not `Released`. |
| `Yarn Lot` | `yarn_lot_no` (Data), `work_order` (Link), `item_code` (Link), `yarn_count` (Link), `measured_count` (Float), `lea_strength_lbs` (Float), `csp_value` (Float, Read-only), `min_required_csp` (Float), `status` (Select: Quarantine, Approved, Rejected). | `Work Order`, `Batch`, `Stock Entry` | Computes $\text{CSP} = \text{Measured Count} \times \text{Lea Strength}$. **Hard Gate G1:** If $\text{CSP} < \text{Min Required CSP}$, status locks as `Rejected`, preventing selection in `Stock Entry (Issue to Knitting)`. |

---

### TM03: Fabric & Roll Control
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Fabric Inward Truck` | `truck_no` (Data), `supplier` (Link), `purchase_order` (Link), `invoiced_weight_kg` (Float), `weighbridge_net_kg` (Float), `variance_pct` (Float, Read-only). | `Purchase Receipt` | Flags yellow alert if weight variance is between $1.0\% - 2.0\%$; blocks inward if variance $> 2.0\%$ without supervisor authorization. |
| `Fabric Roll Master` | `roll_no` (Data, Unique Barcode), `batch_id` (Link: ERPNext Batch), `item_code` (Link), `gross_weight` (Float), `net_weight` (Float), `roll_meters` (Float), `measured_gsm` (Float), `cuttable_width_inch` (Float), `rack_location` (Link), `qc_status` (Select: Pending, Approved, Second Quality, Rejected). | `Batch`, `Serial No`, `Warehouse` | Maintains physical roll dimensions. Links 1:1 to ERPNext `Batch` (which tracks total Kg for GL accounting). Generates printable QR/barcode. |
| `Roll Split Entry` | `source_roll` (Link), `original_weight` (Float), child table `child_rolls` (`new_roll_no`, `meters`, `weight`), `status` (Submitted). | `Stock Entry (Repack)` | Validates $\sum \text{Child Roll Weights} = \text{Original Weight} \pm 0.5\%$. Retires source roll and generates new child roll barcodes. |

---

### TM04: Dyeing & Wet Processing
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Dyeing Recipe` | `recipe_code` (Data), `shade_name` (Data), `customer` (Link), `fabric_type` (Select), `liquor_ratio` (Select: 1:6, 1:8, 1:10), child table `chemicals` (`item_code`, `dosage_pct_or_gpl`, `unit`, `stage`), `status` (Select: Draft, Trial, Approved). | `Item Master`, `BOM` | Only `Approved` recipes can be selected in Dyeing Batch Cards. Read-only locks applied once approved. |
| `Dyeing Batch Card` | `batch_no` (Naming Series), `machine_id` (Link: `Machine Master`), `machine_capacity_kg` (Float), `recipe` (Link), child table `allocated_rolls` (`roll_no`, `net_weight`), `total_batch_weight` (Float), `status` (Loaded, In Process, Completed). | `Work Order`, `Stock Entry` | Sums net weights into `total_batch_weight`. Throws `ValidationError` if `total_batch_weight > machine_capacity_kg * 1.10`. Prevents allocating rolls currently in another active batch. |
| `Dye Chemical Issue` | `issue_id` (Naming Series), `batch_no` (Link), child table `chemicals` (`item_code`, `standard_qty`, `actual_issued_qty`, `source_warehouse`, `target_warehouse`). | `Stock Entry (Material Transfer)` | Auto-calculates required chemicals: $\text{Req Qty} = \frac{\text{Batch Wt} \times \text{Dosage \%}}{100}$. On submit, executes ERPNext `Stock Entry` transferring chemicals from Stores to Dyeing Floor WIP. |
| `Dyeing Quality Inspection` | `inspection_id` (Naming Series), `batch_no` (Link), `shade_result` (Select: Pass, Re-dye, Reject), `wash_fastness_grade` (Int: 1-5), `rubbing_fastness_dry` (Int), `measured_finished_gsm` (Float), `measured_finished_width` (Float). | `Quality Inspection` | If `shade_result == 'Re-dye'`, unlocks supplementary chemical issue for color topping. If `shade_result != 'Pass'`, blocks finished fabric receipt. |
| `Dyed Fabric Receipt` | `receipt_id` (Naming Series), `batch_no` (Link), child table `finished_rolls` (`roll_no`, `color`, `weight`, `gsm`, `width`), `total_greige_in` (Float), `total_dyed_out` (Float), `process_yield_pct` (Float, Read-only). | `Stock Entry (Manufacture)` | Auto-calculates $\text{Yield \%} = (\text{Dyed Out} / \text{Greige In}) \times 100$. Submitting creates ERPNext `Stock Entry (Manufacture)` moving stock from Dyeing WIP to Finished Fabric Stores at fully absorbed valuation. |

---

### TM05: Fabric Quality Inspection (4-Point System)
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Fabric Roll Inspection` | `inspection_id` (Naming Series), `roll_no` (Link: `Fabric Roll Master`), `inspected_length_yds` (Float), `usable_width_inch` (Float), child table `defects` (`meter_mark`, `defect_type`, `defect_length_inch`, `points_assigned`), `total_points` (Int), `points_per_100_sq_yds` (Float, Read-only), `roll_grade` (Select: Grade A, Grade B, Reject). | `Quality Inspection`, `Fabric Roll Master` | Auto-assigns points: $\le 3" = 1\text{ pt}, 3"-6" = 2\text{ pts}, 6"-9" = 3\text{ pts}, > 9" \text{ or holes} = 4\text{ pts}$. Calculates $\text{Score} = \frac{\text{Total Points} \times 3600}{\text{Length (yds)} \times \text{Width (in)}}$. Grades: $\le 28 = \text{Grade A}, 29-40 = \text{Grade B}, > 40 = \text{Reject}$. Submitting updates `Fabric Roll Master` QC status. **Hard Gate:** Blocks cutting issue if Reject. |

---

### TM06: Cutting Room Execution
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Fabric Relaxation Log` | `log_id` (Naming Series), `roll_no` (Link), `unroll_timestamp` (Datetime), `relaxation_hours_required` (Int, Default 24), `release_timestamp` (Datetime), `status` (Select: Relaxing, Released). | `Fabric Roll Master` | **Hard Gate G5:** Prevents selecting fabric roll in `Lay Spreading Log` until $\text{Elapsed Time} \ge 24\text{ hours}$. |
| `Cut Order` | `cut_order_id` (Naming Series), `work_order` (Link: ERPNext Work Order), `style` (Link), `color` (Data), child table `size_breakdown` (`size`, `order_qty`, `planned_cut_qty`), `total_garments_to_cut` (Int). | `Work Order`, `BOM` | Anchors directly to ERPNext `Work Order`. Pulls standard BOM fabric consumption per piece. Authorizes fabric requisition from finished stores. |
| `Lay Spreading Log` | `lay_id` (Naming Series), `cut_order` (Link), `table_no` (Data), `plies_count` (Int), `lay_length_meters` (Float), child table `consumed_rolls` (`roll_no`, `consumed_weight_kg`, `remnant_weight_kg`), `total_fabric_consumed_kg` (Float). | `Stock Entry (Material Consumption)` | Records actual table consumption. Unused balance $> 2\text{m}$ auto-generates a serialized remnant roll returned to fabric stores. Submitting updates ERPNext `Work Order` actual consumption. |
| `Cut Bundle` | `bundle_no` (Data, Unique Barcode), `cut_order` (Link), `style` (Link), `color` (Data), `size` (Data), `component` (Select: Front, Back, Sleeve, Collar, Cuff, Pocket), `lay_no` (Int), `ply_from` (Int), `ply_to` (Int), `bundle_qty` (Int), `status` (Select: Created, Issued, In Sewing, Completed). | `Work Order`, `Job Card` | Automatically generated from Lay Plan. Each bundle represents exact physical panels with ply range tickets (e.g. 001–030) and roll traceability link. |
| `Cutting Wastage Entry` | `entry_id` (Naming Series), `cut_order` (Link), `table_trimmings_kg` (Float), `end_bits_kg` (Float), `damaged_panels_kg` (Float), `total_scrap_kg` (Float). | `Stock Entry (Manufacture - Scrap)` | On submit, creates ERPNext `Stock Entry` transferring scrap weight from Cutting Floor WIP to Scrap Warehouse at nominal valuation. |

---

### TM07: Sewing Floor Execution
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Sewing Line Master` | `line_code` (Data, Unique), `line_name` (Data), `factory_unit` (Link), `supervisor` (Link), `daily_target_capacity` (Int), `status` (Active / Inactive). | `Workstation` | Only `Active` lines can be selected in production documents. Links to ERPNext `Workstation`. |
| `Sewing Issue` | `issue_no` (Naming Series), `sewing_line` (Link), `cut_bundle` (Link), child table `trims_checklist` (`trim_item`, `is_mandatory`, `verified`), `issued_by` (Link), `received_by` (Link), `status` (Submitted). | `Job Card` | Validates bundle status is `Created`. Displays warning if mandatory trims are unchecked. On submit, updates `Cut Bundle` status to `In Sewing`. |
| `Sewing Production Entry` | `entry_no` (Naming Series), `shift` (Link), `sewing_line` (Link), `cut_bundle` (Link), `operation` (Link), `operator` (Link: Employee), `input_qty` (Int), `good_qty` (Int), `rework_qty` (Int), `reject_qty` (Int). | `Job Card`, `Work Order` | Validates $\text{Input Qty} = \text{Good} + \text{Rework} + \text{Reject}$. Updates bundle progress. Completes linked ERPNext `Job Card` operation. |

---

### TM08: Garment Quality & AQL
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Garment Inspection` | `inspection_id` (Naming Series), `sewing_line` (Link), `style` (Link), `cut_bundle` (Link), child table `defects` (`defect_type`, `defect_count`, `severity`), `total_checked` (Int), `pass_qty` (Int), `rework_qty` (Int), `reject_qty` (Int). | `Quality Inspection` | Validates $\text{Total Checked} = \text{Pass} + \text{Rework} + \text{Reject}$. If defect rate $> 5\%$, automatically creates `Inspection Hold` record. |
| `Inspection Hold` | `hold_id` (Naming Series), `sewing_line` (Link), `style` (Link), `bundle_lot` (Data), `defect_reason` (Small Text), `hold_status` (Active / Released), `released_by` (Link). | `Work Order`, `Delivery Note` | **Hard Gate:** Blocks packing carton entry for any bundle lot under active hold. Requires QA supervisor sign-off to release. |
| `AQL Inspection Audit` | `audit_id` (Naming Series), `shipment_order` (Link), `total_order_qty` (Int), `aql_level` (Select: AQL 1.5, AQL 2.5, AQL 4.0), `sample_size` (Int, Read-only), `critical_defects` (Int), `major_defects` (Int), `minor_defects` (Int), `audit_result` (Select: Pass, Fail). | `Quality Inspection`, `Delivery Note` | Auto-looks up sample pull size and max allowed defects from ISO 2859 table based on order quantity. If defects exceed limit, locks status as `Fail`. **Hard Gate:** Blocks ERPNext `Delivery Note` submission if audit fails. |

---

### TM09: Garment Finishing & Packing
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Garment Wash Batch` | `batch_id` (Naming Series), `style` (Link), `wash_recipe` (Link), `machine_no` (Link), `garment_qty` (Int), `cycle_duration_mins` (Int), `water_temp_c` (Float), `status` (Submitted). | `Stock Entry (Material Issue)` | Tracks garment wash cycles and deducts laundry chemicals from inventory on submit. |
| `Finishing Process Card` | `card_id` (Naming Series), `style` (Link), `cut_order` (Link), `process_type` (Select: Trimming, Ironing, Tagging), `input_qty` (Int), `finished_qty` (Int), `operator` (Link). | `Job Card` | Validates $\text{Finished Qty} \le \text{Input Qty}$. Updates finishing floor WIP and piece-rate wage calculation. |
| `Packing Carton` | `carton_no` (Data, Unique Barcode), `sales_order` (Link), `style` (Link), `color` (Data), `packing_type` (Select: Solid Size-Color, Assorted Ratio), child table `carton_items` (`size`, `qty`), `total_carton_qty` (Int), `box_weight_kg` (Float). | `Stock Entry (Repack)`, `Delivery Note` | Only garments with passed QC status can be boxed. On submit, updates ERPNext finished goods packable balance and marks cartons ready for container stuffing. |

---

### TM10: Packing & Export Logistics
| Custom DocType | Key Fields & Types | Linked ERPNext Core | Validation & Business Logic |
|---|---|---|---|
| `Shipment Container` | `shipment_id` (Naming Series), `sales_order` (Link), `delivery_note` (Link: ERPNext Delivery Note), `container_no` (Data), `container_size` (Select: 20ft, 40ft, 40ft HC), child table `cartons` (`carton_no`, `qty`), `total_cartons` (Int), `total_pcs` (Int), child table `document_checklist` (`document_name`, `is_mandatory`, `verified`, `attachment`), `shipping_status` (Select: Draft, Ready, Shipped). | `Delivery Note`, `Sales Invoice` | Auto-sums packed cartons and pieces. **Hard Gate:** Blocks changing status to `Ready` or `Shipped` if any mandatory export document (Commercial Invoice, Packing List, Bill of Lading, Certificate of Origin) is unverified. |

---

### TM11 to TM15: Phase 2 Modules (PLM, Costing, Subcontracting, Compliance, DPP)
- Detailed in Section 2 Fit-Gap Matrix. All Phase 2 models seamlessly inherit data from Phase 1 manufacturing transactions without duplicate data entry.
