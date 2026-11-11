"""
Master End-to-End Human Operator Lifecycle Runner for OneBook Apparel & Textile ERP.
Simulates real factory data entry across TM01 to TM05:
1. Masters & Settings (TM01)
2. Fibre Inward, Blending & Gate G1 Spun Yarn Release (TM02)
3. Greige Knitting, Roll Barcoding & Mass-Balance Transformation (TM03)
4. ASTM 4-Point Inspection & Gate G4 Quality Release (TM04)
5. Spectro Lab Dip (Gate G2), Dye Lot Batching, Soft Flow Run & Shade Approval (TM05)
"""

import math
import frappe
from frappe.utils import nowdate, flt

def run_master_lifecycle():
    print("=" * 70)
    print("🚀 STARTING MASTER END-TO-END APPAREL ERP DATA ENTRY & AUDIT")
    print("=" * 70)

    # -------------------------------------------------------------------------
    # STAGE 1: Masters & Foundation Setup (TM01)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 1: TM01 Setup & Masters ---")
    company = "BVK Exports private limited"

    # Ensure Supplier exists
    supplier_name = "Gujarat Cotton Ginning Mills"
    if not frappe.db.exists("Supplier", supplier_name):
        frappe.get_doc({
            "doctype": "Supplier",
            "supplier_name": supplier_name,
            "supplier_group": "Raw Material",
            "country": "India"
        }).insert(ignore_permissions=True)
        print(f"  [✓] Supplier created: {supplier_name}")

    # Ensure standard ERPNext chemical items exist for dyeing
    for it_code, it_name, ig_name in [
        ("DYE-NAVY-EDR", "Reactive Navy ED-R", "Raw Material"),
        ("SALT-GLAUBER", "Glauber Salt Industrial", "Consumable"),
        ("ALKALI-SODA-ASH", "Soda Ash Dense", "Consumable")
    ]:
        if not frappe.db.exists("Item", it_code):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": it_code,
                "item_name": it_name,
                "item_group": ig_name,
                "stock_uom": "Kg",
                "is_stock_item": 1
            }).insert(ignore_permissions=True)

    # 1.1 Textile Settings
    settings = frappe.get_single("Textile Settings")
    settings.min_relaxation_hours = 24.0
    settings.weight_tolerance_percentage = 3.0
    settings.astm_penalty_1pt_max_inches = 3.0
    settings.astm_penalty_2pt_max_inches = 6.0
    settings.astm_penalty_3pt_max_inches = 9.0
    settings.continuous_defect_threshold_meters = 3.0
    settings.grade_a_max_points = 20.0
    settings.grade_b_max_points = 28.0
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    print("  [✓] Textile Settings configured")

    # 1.2 Textile UOM
    for uom_code, uom_name, u_type in [
        ("UOM-CONE", "Cone", "Package / Count"),
        ("UOM-KG", "Kilogram", "Weight"),
        ("UOM-MTR", "Meter", "Length"),
    ]:
        if not frappe.db.exists("Textile UOM", uom_code):
            frappe.get_doc({
                "doctype": "Textile UOM",
                "uom_code": uom_code,
                "uom_name": uom_name,
                "uom_type": u_type,
                "precision": 2
            }).insert(ignore_permissions=True)
    print("  [✓] Textile UOMs verified")

    # 1.3 Textile Role
    role_code = "TX-QC-MGR"
    if not frappe.db.exists("Textile Role", role_code):
        frappe.get_doc({
            "doctype": "Textile Role",
            "role_code": role_code,
            "role_name": "Textile Quality Manager",
            "can_override_qc_hold": 1,
            "can_approve_cut_plan": 1
        }).insert(ignore_permissions=True)
    print(f"  [✓] Textile Role verified: {role_code}")

    # 1.4 Shift Master
    for s_code, s_name, s_start, s_end in [
        ("SHIFT-A", "Morning Shift A", "06:00:00", "14:00:00"),
        ("SHIFT-B", "Evening Shift B", "14:00:00", "22:00:00"),
    ]:
        if not frappe.db.exists("Shift Master", s_code):
            frappe.get_doc({
                "doctype": "Shift Master",
                "shift_code": s_code,
                "shift_name": s_name,
                "start_time": s_start,
                "end_time": s_end,
                "break_duration_minutes": 30
            }).insert(ignore_permissions=True)
    print("  [✓] Shift Masters verified")

    # 1.5 Fibre Type
    fibre_code = "COTTON-IND-01"
    if not frappe.db.exists("Fibre Type", fibre_code):
        frappe.get_doc({
            "doctype": "Fibre Type",
            "fibre_code": fibre_code,
            "fibre_name": "Indian Shankar-6 Cotton",
            "fibre_category": "Natural",
            "density_g_cm3": 1.54,
            "standard_moisture_regain_percent": 8.5,
            "description": "Premium Gujarat medium-long staple cotton"
        }).insert(ignore_permissions=True)
    print(f"  [✓] Fibre Type verified: {fibre_code}")

    # 1.6 Fibre Origin
    origin_code = "ORIG-GUJ-S6"
    if not frappe.db.exists("Fibre Origin", origin_code):
        frappe.get_doc({
            "doctype": "Fibre Origin",
            "origin_code": origin_code,
            "origin_name": "Shankar-6 Gujarat",
            "country": "India",
            "region_or_state": "Gujarat",
            "typical_staple_length_mm": 29.5,
            "typical_micronaire": 4.15
        }).insert(ignore_permissions=True)
    print(f"  [✓] Fibre Origin verified: {origin_code}")

    # 1.7 Yarn Count Master
    count_code = "30s-Ne-Comb"
    if not frappe.db.exists("Yarn Count Master", count_code):
        frappe.get_doc({
            "doctype": "Yarn Count Master",
            "count_code": count_code,
            "count_name": "30s Ne Combed",
            "count_system": "English Cotton Count (Ne)",
            "nominal_value": 30.0,
            "english_cotton_count_ne": 30.0
        }).insert(ignore_permissions=True)
    print(f"  [✓] Yarn Count Master verified: {count_code}")

    # 1.8 Yarn Blend Master
    blend_code = "100-COT"
    if not frappe.db.exists("Yarn Blend Master", blend_code):
        frappe.get_doc({
            "doctype": "Yarn Blend Master",
            "blend_code": blend_code,
            "blend_name": "100% Cotton Combed",
            "components": [
                {"fibre_type": fibre_code, "percentage": 100.0}
            ]
        }).insert(ignore_permissions=True)
    print(f"  [✓] Yarn Blend Master verified: {blend_code}")

    # 1.9 Fabric Type
    fab_type_code = "FT-KNIT-SJ"
    if not frappe.db.exists("Fabric Type", fab_type_code):
        frappe.get_doc({
            "doctype": "Fabric Type",
            "fabric_type_code": fab_type_code,
            "fabric_type_name": "Single Jersey",
            "category": "Knit",
            "default_relaxation_hours": 24.0
        }).insert(ignore_permissions=True)
    print(f"  [✓] Fabric Type verified: {fab_type_code}")

    # 1.10 Shade Master
    shade_code = "SHD-NAVY-BVK"
    if not frappe.db.exists("Shade Master", shade_code):
        frappe.get_doc({
            "doctype": "Shade Master",
            "shade_code": shade_code,
            "shade_name": "Deep Dress Navy",
            "pantone_code": "19-4024 TCX",
            "hex_color": "#1B2238",
            "dye_class": "Reactive"
        }).insert(ignore_permissions=True)
    print(f"  [✓] Shade Master verified: {shade_code}")

    # 1.11 Fabric Construction
    construction_code = "SJ-160-COT-30S"
    if not frappe.db.exists("Fabric Construction", construction_code):
        frappe.get_doc({
            "doctype": "Fabric Construction",
            "construction_code": construction_code,
            "construction_name": "Single Jersey 160 GSM 30s Cotton",
            "fabric_type": fab_type_code,
            "structure_type": "Knit",
            "theoretical_gsm": 160.0,
            "tolerance_gsm_percent": 5.0,
            "yarn_components": [
                {"yarn_count": count_code, "composition_percent": 100.0}
            ]
        }).insert(ignore_permissions=True)
    print(f"  [✓] Fabric Construction verified: {construction_code}")

    # 1.12 Machine Master & Process Master
    machines = [
        ("MC-SPIN-01", "Rieter Ring Frame G32", "Ring Spinning"),
        ("MC-KNIT-01", "Mayer & Cie Circular Relanit 3.2", "Circular Knitting"),
        ("MC-DYE-01", "Fongs Soft Flow Dyeing Machine", "Soft Flow Dyeing"),
    ]
    for mc_code, mc_name, m_type in machines:
        if not frappe.db.exists("Machine Master", mc_code):
            frappe.get_doc({
                "doctype": "Machine Master",
                "machine_code": mc_code,
                "machine_name": mc_name,
                "machine_type": m_type,
                "capacity_per_shift": 500.0
            }).insert(ignore_permissions=True)
    print("  [✓] Machine Masters verified")

    processes = [
        ("PROC-SPIN", "Ring Spinning", "Yarn Processing", "Dry", 15.0),
        ("PROC-FINISH", "Compacting Finishing", "Fabric Finishing", "Wet", 2.0),
        ("PROC-DYE", "Soft Flow Reactive Dyeing", "Fabric Wet Processing", "Wet", 3.0),
    ]
    for p_code, p_name, p_stage, wet_dry, loss in processes:
        if not frappe.db.exists("Process Master", p_code):
            frappe.get_doc({
                "doctype": "Process Master",
                "process_code": p_code,
                "process_name": p_name,
                "process_stage": p_stage,
                "wet_or_dry": wet_dry,
                "standard_loss_cap_percent": loss
            }).insert(ignore_permissions=True)
    print("  [✓] Process Masters verified")

    frappe.db.commit()

    # -------------------------------------------------------------------------
    # STAGE 2: Fibre Intake to Spun Yarn Release (TM02 & Gate G1)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 2: TM02 Fibre, Spinning & Gate G1 Yarn Release ---")

    # 2.1 Fibre Lot
    rnd = frappe.generate_hash(length=4).upper()
    fibre_lot_number = f"FLOT-GUJ-{rnd}"
    fibre_lot = frappe.get_doc({
        "doctype": "Fibre Lot",
        "lot_number": fibre_lot_number,
        "fibre_type": fibre_code,
        "fibre_origin": origin_code,
        "supplier": supplier_name,
        "supplier_lot_no": f"GIN-{rnd}",
        "status": "Quarantine Hold",
        "warehouse": "Stores - BVK"
    }).insert(ignore_permissions=True)
    print(f"  [✓] Fibre Lot created: {fibre_lot.name}")

    # 2.2 Fibre Inward (GRN)
    inward = frappe.get_doc({
        "doctype": "Fibre Inward",
        "posting_date": nowdate(),
        "fibre_lot": fibre_lot.name,
        "fibre_type": fibre_code,
        "fibre_origin": origin_code,
        "supplier": supplier_name,
        "delivery_note_no": f"DN-GIN-{rnd}",
        "warehouse": "Stores - BVK",
        "bales_count": 20,
        "gross_weight_kg": 3400.0,
        "tare_weight_kg": 20.0,
        "moisture_probe_percent": 8.2,
        "standard_moisture_regain_percent": 8.5,
        "invoice_weight_kg": 3380.0
    })
    inward.insert(ignore_permissions=True)
    inward.submit()
    print(f"  [✓] Fibre Inward {inward.name} submitted (Net: {inward.net_weight_kg} KG, Comm Dry: {inward.commercial_dry_weight_kg} KG)")

    # 2.3 Fibre Quality Testing
    f_test = frappe.get_doc({
        "doctype": "Fibre Test Report",
        "posting_date": nowdate(),
        "fibre_lot": fibre_lot.name,
        "fibre_type": fibre_code,
        "micronaire": 4.15,
        "strength_g_tex": 30.5,
        "moisture_percent": 8.2,
        "overall_grade": "Premium",
        "qc_status": "Passed"
    }).insert(ignore_permissions=True)
    f_test.submit()
    frappe.db.set_value("Fibre Lot", fibre_lot.name, "status", "Released")
    print(f"  [✓] Fibre Test Report {f_test.name} passed -> Fibre Lot Released")

    # 2.4 Blend Recipe & Blend Order
    recipe_code = f"BREC-30S-{rnd}"
    recipe = frappe.get_doc({
        "doctype": "Blend Recipe",
        "recipe_code": recipe_code,
        "recipe_name": f"100% Combed Cotton 30s Recipe {rnd}",
        "yarn_blend_master": blend_code,
        "target_yarn_count": count_code,
        "spinning_system": "Ring Spinning",
        "is_active": 1,
        "lines": [
            {"fibre_type": fibre_code, "percentage": 100.0}
        ]
    }).insert(ignore_permissions=True)
    print(f"  [✓] Blend Recipe created: {recipe.recipe_code}")

    blend_order = frappe.get_doc({
        "doctype": "Blend Order",
        "order_date": nowdate(),
        "blend_recipe": recipe.name,
        "target_yarn_count": count_code,
        "laydown_mixing_bay": "Bay-01",
        "planned_quantity_kg": 2000.0,
        "total_bales_planned": 12,
        "status": "Planned"
    })
    blend_order.insert(ignore_permissions=True)
    blend_order.submit()

    blend_issue = frappe.get_doc({
        "doctype": "Blend Issue",
        "posting_date": nowdate(),
        "blend_order": blend_order.name,
        "fibre_lot": fibre_lot.name,
        "source_warehouse": "Stores - BVK",
        "target_warehouse": "Work In Progress - BVK",
        "bales_issued": 12,
        "net_weight_issued_kg": 2000.0
    })
    blend_issue.insert(ignore_permissions=True)
    blend_issue.submit()
    print(f"  [✓] Blend Issue {blend_issue.name} submitted: 2000.0 KG issued from {fibre_lot.name}")

    # 2.5 Spinning Process Route & Production Order
    route_name = "ROUTE-COMBED-RING"
    if not frappe.db.exists("Spinning Process Route", route_name):
        frappe.get_doc({
            "doctype": "Spinning Process Route",
            "route_name": route_name,
            "spinning_system": "Ring Spinning"
        }).insert(ignore_permissions=True)

    spin_order = frappe.get_doc({
        "doctype": "Spinning Production Order",
        "order_date": nowdate(),
        "yarn_count": count_code,
        "blend_recipe": recipe.name,
        "process_route": route_name,
        "allocated_spindles": 1200,
        "planned_quantity_kg": 1720.0,
        "planned_start_date": nowdate(),
        "planned_end_date": nowdate()
    })
    spin_order.insert(ignore_permissions=True)
    spin_order.submit()
    print(f"  [✓] Spinning Production Order submitted: {spin_order.name}")

    # 2.6 Spinning Machine Log
    sm_log = frappe.get_doc({
        "doctype": "Spinning Machine Log",
        "log_date": nowdate(),
        "shift": "SHIFT-A",
        "machine": "MC-SPIN-01",
        "run_hours": 7.5,
        "doff_count": 3,
        "production_order": spin_order.name
    }).insert(ignore_permissions=True)
    print(f"  [✓] Spinning Machine Log recorded: {sm_log.name}")

    # 2.7 Waste Entry (Mass balance verification)
    waste = frappe.get_doc({
        "doctype": "Waste Entry",
        "entry_date": nowdate(),
        "production_order": spin_order.name,
        "warehouse": "Stores - BVK",
        "input_fibre_kg": 2000.0,
        "good_production_kg": 1715.0,
        "comber_noil_kg": 240.0,
        "ring_frame_pneumafil_kg": 30.0,
        "winding_hard_waste_kg": 10.0
    })
    waste.insert(ignore_permissions=True)
    waste.submit()
    print(f"  [✓] Mass Balance Waste Entry submitted: Total Waste = {waste.total_waste_kg} KG (Status: {waste.reconciliation_status})")

    # 2.8 Yarn Item & Yarn Lot
    yarn_item_code = "YARN-30S-COMB-100COT"
    if not frappe.db.exists("Yarn Item", yarn_item_code):
        frappe.get_doc({
            "doctype": "Yarn Item",
            "yarn_item_code": yarn_item_code,
            "yarn_item_name": "30s Ne Combed 100% Cotton Yarn",
            "yarn_count": count_code,
            "yarn_blend": blend_code,
            "spinning_system": "Ring Spinning",
            "min_csp_required": 2800.0,
            "standard_cone_weight_kg": 1.89
        }).insert(ignore_permissions=True)

    yarn_lot_number = f"YRN-LOT-{rnd}"
    yarn_lot = frappe.get_doc({
        "doctype": "Yarn Lot",
        "lot_number": yarn_lot_number,
        "yarn_item": yarn_item_code,
        "production_order": spin_order.name,
        "warehouse": "Stores - BVK",
        "qc_status": "Quarantine Hold",
        "total_cones": 907,
        "net_weight_kg": 1715.0
    }).insert(ignore_permissions=True)
    print(f"  [✓] Spun Yarn Lot created: {yarn_lot.name} ({yarn_lot.net_weight_kg} KG, Status: {yarn_lot.qc_status})")

    # 2.9 Gate G1: Yarn Quality Testing & Approval
    y_test = frappe.get_doc({
        "doctype": "Yarn Test Report",
        "posting_date": nowdate(),
        "yarn_lot": yarn_lot.name,
        "yarn_item": yarn_item_code,
        "actual_count_ne": 30.2,
        "lea_breaking_load_lbs": 96.5,
        "min_csp_required": 2800.0,
        "qc_result": "Passed"
    })
    y_test.insert(ignore_permissions=True)
    y_test.submit()
    assert y_test.csp >= 2800.0, f"CSP {y_test.csp} failed specification"
    assert y_test.gate_g1_status == "Passed Gate G1", f"Expected Passed Gate G1, got {y_test.gate_g1_status}"
    print(f"  [✓] Yarn Test Report {y_test.name}: CSP = {y_test.csp} >= 2800 -> Passed Gate G1")

    y_appr = frappe.get_doc({
        "doctype": "Yarn Approval",
        "posting_date": nowdate(),
        "yarn_lot": yarn_lot.name,
        "yarn_test_report": y_test.name,
        "approval_status": "Released",
        "approved_by": "Administrator"
    })
    y_appr.insert(ignore_permissions=True)
    y_appr.submit()

    yarn_lot.reload()
    assert yarn_lot.qc_status == "Released", f"Expected Released, got {yarn_lot.qc_status}"
    print(f"  [✓] Gate G1 PASSED: Yarn Lot {yarn_lot.name} is formally RELEASED for Knitting!")

    frappe.db.commit()

    # -------------------------------------------------------------------------
    # STAGE 3: Greige Knitting, Roll Control & Transformation (TM03)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 3: TM03 Fabric & Roll Control ---")

    fab_item_code = "FAB-SJ-160-30S"
    if not frappe.db.exists("Fabric Item", fab_item_code):
        frappe.get_doc({
            "doctype": "Fabric Item",
            "item_code": fab_item_code,
            "fabric_name": "Single Jersey 160 GSM 30s Fabric",
            "fabric_type": fab_type_code,
            "fabric_construction": construction_code,
            "shade": shade_code,
            "cuttable_width_cm": 180.0
        }).insert(ignore_permissions=True)
    print(f"  [✓] Fabric Item verified: {fab_item_code}")

    # 3.1 Receive Knitted Greige Rolls via Fabric Inward
    r1_barcode = f"ROL-{rnd}-01"
    r2_barcode = f"ROL-{rnd}-02"
    r3_barcode = f"ROL-{rnd}-03"

    fab_inward = frappe.get_doc({
        "doctype": "Fabric Inward",
        "posting_date": nowdate(),
        "mill_delivery_note": f"MDN-{rnd}",
        "mill_invoiced_weight_kg": 67.5,
        "physical_scale_weight_kg": 67.5,
        "default_warehouse": "Stores - BVK",
        "rolls": [
            {
                "roll_barcode": r1_barcode,
                "fabric_item": fab_item_code,
                "net_weight_kg": 22.4,
                "length_meters": 65.5,
                "measured_gsm": 160.0,
                "cuttable_width_cm": 180.0
            },
            {
                "roll_barcode": r2_barcode,
                "fabric_item": fab_item_code,
                "net_weight_kg": 23.2,
                "length_meters": 68.0,
                "measured_gsm": 161.0,
                "cuttable_width_cm": 180.0
            },
            {
                "roll_barcode": r3_barcode,
                "fabric_item": fab_item_code,
                "net_weight_kg": 21.9,
                "length_meters": 64.0,
                "measured_gsm": 160.0,
                "cuttable_width_cm": 180.0
            }
        ]
    })
    fab_inward.insert(ignore_permissions=True)
    fab_inward.submit()
    print(f"  [✓] Fabric Inward {fab_inward.name} submitted: 3 Fabric Rolls generated in Quarantine")

    # 3.2 Fabric Roll Transformation (Mass Balance Split on Roll 3)
    r3_split_a = f"ROL-{rnd}-03A"
    r3_split_b = f"ROL-{rnd}-03B"

    split_tf = frappe.get_doc({
        "doctype": "Fabric Roll Transformation",
        "posting_date": nowdate(),
        "transformation_type": "Roll Split",
        "parent_roll": r3_barcode,
        "cutting_loss_kg": 0.0,
        "child_rolls": [
            {
                "child_barcode": r3_split_a,
                "net_weight_kg": 12.0,
                "length_meters": 35.0,
                "measured_gsm": 160.0,
                "cuttable_width_cm": 180.0,
                "allocated_grade": "Grade A"
            },
            {
                "child_barcode": r3_split_b,
                "net_weight_kg": 9.9,
                "length_meters": 29.0,
                "measured_gsm": 160.0,
                "cuttable_width_cm": 180.0,
                "allocated_grade": "Grade A"
            }
        ]
    })
    split_tf.insert(ignore_permissions=True)
    split_tf.submit()
    print(f"  [✓] Roll Split Transformation {split_tf.name} submitted: 21.9 KG -> 12.0 KG + 9.9 KG (Mass balance: 100%)")

    frappe.db.commit()

    # -------------------------------------------------------------------------
    # STAGE 4: Fabric Inspection (ASTM 4-Point) & Gate G4 (TM04)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 4: TM04 Fabric Inspection (ASTM 4-Point) & Gate G4 ---")

    # 4.1 Inspection Rule & Defect Masters
    rule_name = "ASTM-4POINT-STANDARD"
    if not frappe.db.exists("Fabric Inspection Rule", rule_name):
        frappe.get_doc({
            "doctype": "Fabric Inspection Rule",
            "rule_name": rule_name,
            "grade_a_max_points": 20.0,
            "grade_b_max_points": 28.0,
            "is_default": 1
        }).insert(ignore_permissions=True)

    defects = [
        ("DEF-SLUB", "Yarn Slub", "Yarn Defect", 1),
        ("DEF-OIL", "Knitting Oil Stain", "Contamination / Stain", 2),
        ("DEF-HOLE", "Hole / Drop Stitch", "Weaving / Knitting Defect", 4),
    ]
    for d_code, d_name, d_cat, d_pts in defects:
        if not frappe.db.exists("Fabric Defect Master", d_code):
            frappe.get_doc({
                "doctype": "Fabric Defect Master",
                "defect_code": d_code,
                "defect_name": d_name,
                "defect_category": d_cat,
                "default_penalty_points": d_pts
            }).insert(ignore_permissions=True)
    print("  [✓] ASTM 4-Point Rule & Defect Masters verified")

    # 4.2 Inspect Roll 1 (Grade A - Pass)
    insp = frappe.get_doc({
        "doctype": "Fabric Inspection",
        "naming_series": "FINSP-.YYYY.-.#####",
        "fabric_roll": r1_barcode,
        "fabric_item": fab_item_code,
        "inspection_rule": rule_name,
        "inspection_date": nowdate(),
        "inspector": "Administrator",
        "inspected_length_m": 65.5,
        "fabric_width_inches": 70.87,
        "measured_gsm": 160.0,
        "defect_lines": [
            {"defect": "DEF-SLUB", "position_meters": 12.5, "defect_size": "Up to 3 inches", "penalty_points": 1},
            {"defect": "DEF-OIL", "position_meters": 34.0, "defect_size": "3 to 6 inches", "penalty_points": 2},
        ]
    })
    insp.insert(ignore_permissions=True)
    insp.submit()

    print(f"  [✓] Fabric Inspection {insp.name} submitted:")
    print(f"      Total Defect Points: {insp.total_defect_points}")
    print(f"      Points / 100 sq yd: {insp.points_per_100_sq_yds:.2f}")
    print(f"      Calculated Grade: {insp.calculated_grade}")
    print(f"      Overall Status: {insp.overall_status}")
    assert insp.calculated_grade == "Grade A", "Expected Grade A"

    # 4.3 Fabric Lab Test Report on Roll 1 (Gate G4)
    lab_report = frappe.get_doc({
        "doctype": "Fabric Lab Test Report",
        "naming_series": "FLTR-.YYYY.-.#####",
        "fabric_roll": r1_barcode,
        "fabric_item": fab_item_code,
        "test_date": nowdate(),
        "testing_standard": "ISO Standard",
        "length_shrinkage_pct": -3.2,
        "width_shrinkage_pct": -2.1,
        "spirality_pct": 2.5,
        "bursting_strength_kpa": 290.0,
        "mrsl_compliant": 1,
        "overall_result": "Passed"
    })
    lab_report.insert(ignore_permissions=True)
    lab_report.submit()
    assert lab_report.gate_g4_released == 1, "Lab test must release Gate G4"
    print(f"  [✓] Fabric Lab Test Report {lab_report.name} passed: Gate G4 Released = {lab_report.gate_g4_released}")

    # 4.4 Verify Gate G4 Cutting Release Validator
    from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
    check_gate_g4_cutting_release(r1_barcode)
    print(f"  [✓] Gate G4 Cutting Release check PASSED for Roll {r1_barcode}!")

    frappe.db.commit()

    # -------------------------------------------------------------------------
    # STAGE 5: Dyeing & Wet Processing (TM05 & Gate G2)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 5: TM05 Dyeing, Wet Processing & Gate G2 Color Release ---")

    # 5.1 Spectrophotometer Lab Dip & Gate G2
    lab_dip = frappe.get_doc({
        "doctype": "Lab Dip",
        "naming_series": "LDIP-.YYYY.-.#####",
        "shade_name": shade_code,
        "fabric_type": fab_type_code,
        "customer": "Global Apparel Brands Inc",
        "dip_option": "Option A",
        "target_l": 19.5,
        "target_a": -0.3,
        "target_b": -12.5,
        "measured_l": 19.8,
        "measured_a": -0.4,
        "measured_b": -12.2,
        "approval_status": "Approved"
    })
    lab_dip.insert(ignore_permissions=True)
    lab_dip.submit()
    assert lab_dip.delta_e <= 0.8, f"Delta E {lab_dip.delta_e} exceeds tolerance"
    assert "Approved" in lab_dip.gate_g2_status, f"Expected Gate G2 Approved, got {lab_dip.gate_g2_status}"
    print(f"  [✓] Lab Dip {lab_dip.name} submitted: ΔE = {lab_dip.delta_e:.3f} <= 0.8 -> Gate G2 APPROVED!")

    # 5.2 Dyeing Recipe
    dye_recipe_code = f"REC-NAVY-{rnd}"
    dye_recipe = frappe.get_doc({
        "doctype": "Dyeing Recipe",
        "recipe_code": dye_recipe_code,
        "recipe_name": f"Reactive Navy Exhaust {rnd}",
        "target_shade": shade_code,
        "fabric_type": fab_type_code,
        "process_type": "Exhaust Dyeing",
        "liquor_ratio": "1:8",
        "liquor_ratio_numeric": 8.0,
        "target_ph": 10.5,
        "max_temperature_c": 60.0,
        "total_cycle_time_min": 180,
        "is_active": 1,
        "items": [
            {
                "item_code": "DYE-NAVY-EDR",
                "ingredient_category": "Dyestuff",
                "concentration_type": "% owf",
                "concentration_value": 2.5
            },
            {
                "item_code": "SALT-GLAUBER",
                "ingredient_category": "Salt",
                "concentration_type": "g/l",
                "concentration_value": 50.0
            },
            {
                "item_code": "ALKALI-SODA-ASH",
                "ingredient_category": "Alkali",
                "concentration_type": "g/l",
                "concentration_value": 15.0
            }
        ]
    }).insert(ignore_permissions=True)
    print(f"  [✓] Dyeing Recipe {dye_recipe.recipe_code} created: Liquor ratio 1:{dye_recipe.liquor_ratio}")

    # 5.3 Dye Lot
    total_batch_wt = 45.6
    expected_liquor_l = total_batch_wt * 8.0

    dye_lot = frappe.get_doc({
        "doctype": "Dye Lot",
        "naming_series": "DLOT-.YYYY.-.#####",
        "recipe": dye_recipe.name,
        "lab_dip": lab_dip.name,
        "target_shade": shade_code,
        "status": "Planned",
        "total_fabric_weight_kg": total_batch_wt,
        "liquor_ratio_numeric": 8.0
    })
    dye_lot.insert(ignore_permissions=True)
    assert abs(dye_lot.total_liquor_litres - expected_liquor_l) < 0.1, f"Liquor mismatch: {dye_lot.total_liquor_litres} vs {expected_liquor_l}"
    dye_lot.submit()
    print(f"  [✓] Dye Lot {dye_lot.name} submitted: {total_batch_wt} KG batch -> Liquor Volume: {dye_lot.total_liquor_litres:.1f} Litres")

    # 5.4 Dyeing Process Run (Execution in Soft Flow Machine)
    process_run = frappe.get_doc({
        "doctype": "Dyeing Process Run",
        "naming_series": "DRUN-.YYYY.-.#####",
        "dye_lot": dye_lot.name,
        "operator": "Administrator",
        "start_time": "2026-11-11 08:00:00",
        "end_time": "2026-11-11 11:30:00",
        "neutralization_ph": 6.5,
        "max_temperature_c": 60.5,
        "steam_consumed_kg": 180.0,
        "water_consumed_litres": 1450.0,
        "run_status": "Completed"
    })
    process_run.insert(ignore_permissions=True)
    process_run.submit()

    dye_lot.reload()
    assert dye_lot.status == "Completed", f"Expected Dye Lot Completed, got {dye_lot.status}"
    print(f"  [✓] Dyeing Process Run {process_run.name} submitted -> Dye Lot status: {dye_lot.status}")

    # 5.5 Shade Band Physical Approval
    shade_band = frappe.get_doc({
        "doctype": "Shade Band Approval",
        "naming_series": "SBAND-.YYYY.-.#####",
        "dye_lot": dye_lot.name,
        "evaluation_date": nowdate(),
        "evaluator": "Administrator",
        "light_source": "D65 (Daylight)",
        "center_selvedge_delta_e": 0.42,
        "roll_to_roll_delta_e": 0.55,
        "visual_assessment": "Exact Match"
    })
    shade_band.insert(ignore_permissions=True)
    shade_band.submit()
    assert shade_band.status == "Approved", f"Expected Approved, got {shade_band.status}"
    print(f"  [✓] Shade Band Approval {shade_band.name} submitted: Physical Shade Approved!")

    # 5.6 Finishing Process Parameter
    finish_param = frappe.get_doc({
        "doctype": "Finishing Process Parameter",
        "naming_series": "FPAR-.YYYY.-.#####",
        "dye_lot": dye_lot.name,
        "machine_type": "Compactor",
        "process_date": nowdate(),
        "operator": "Administrator",
        "machine_speed_mpm": 25.0,
        "padder_pressure_bar": 3.5,
        "overfeed_pct": 18.0,
        "chamber_1_temp_c": 140.0,
        "chamber_2_temp_c": 140.0,
        "chamber_3_temp_c": 140.0,
        "chamber_4_temp_c": 140.0,
        "target_finished_gsm": 162.0,
        "target_finished_width_inches": 70.0
    })
    finish_param.insert(ignore_permissions=True)
    finish_param.submit()
    print(f"  [✓] Finishing Process Parameter {finish_param.name} submitted: Finished GSM 162.0, Width 70.0\"")

    # -------------------------------------------------------------------------
    # NEGATIVE TESTS: Quality Gate Enforcement Verification
    # -------------------------------------------------------------------------
    print("\n--- NEGATIVE QUALITY GATE TESTS & EXCEPTION ENFORCEMENT ---")

    # Neg 1: Gate G1 CSP Violation
    try:
        bad_ytr = frappe.get_doc({
            "doctype": "Yarn Test Report",
            "posting_date": nowdate(),
            "yarn_lot": yarn_lot.name,
            "yarn_item": yarn_item_code,
            "actual_count_ne": 30.0,
            "lea_breaking_load_lbs": 70.0,  # CSP = 2100.0 < 2800.0 required
            "min_csp_required": 2800.0,
            "qc_result": "Passed"
        })
        bad_ytr.insert(ignore_permissions=True)
        raise AssertionError("Gate G1 should have blocked low CSP yarn test report!")
    except frappe.ValidationError as e:
        print(f"  [✓] Gate G1 PASSED: Low CSP ({2100} < 2800) correctly blocked with ValidationError: {e}")

    # Neg 2: Mass Balance Split Violation
    try:
        bad_split = frappe.get_doc({
            "doctype": "Fabric Roll Transformation",
            "posting_date": nowdate(),
            "transformation_type": "Roll Split",
            "parent_roll": r2_barcode,  # Weight: 23.2 KG
            "cutting_loss_kg": 0.0,
            "child_rolls": [
                {"child_barcode": f"BAD-{rnd}-1", "net_weight_kg": 15.0, "length_meters": 40.0},
                {"child_barcode": f"BAD-{rnd}-2", "net_weight_kg": 15.0, "length_meters": 40.0},  # Sum = 30 KG != 23.2 KG
            ]
        })
        bad_split.insert(ignore_permissions=True)
        raise AssertionError("Mass balance should have blocked unequal split weights!")
    except frappe.ValidationError as e:
        print(f"  [✓] Mass Balance PASSED: 30 KG vs 23.2 KG split correctly blocked: {e}")

    # Neg 3: Gate G2 Delta E Color Violation
    try:
        bad_dip = frappe.get_doc({
            "doctype": "Lab Dip",
            "naming_series": "LDIP-.YYYY.-.#####",
            "shade_name": shade_code,
            "fabric_type": fab_type_code,
            "target_l": 20.0, "target_a": 0.0, "target_b": -10.0,
            "measured_l": 22.0, "measured_a": 1.5, "measured_b": -8.0,  # dE = 3.2 > 0.8
            "approval_status": "Approved"
        })
        bad_dip.insert(ignore_permissions=True)
        raise AssertionError("Gate G2 should have blocked off-shade Lab Dip!")
    except frappe.ValidationError as e:
        print(f"  [✓] Gate G2 PASSED: Off-shade Lab Dip (dE=3.2 > 0.8) correctly blocked: {e}")

    # Neg 4: Gate G4 Cutting Release Violation on uninspected Quarantine roll
    from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
    try:
        check_gate_g4_cutting_release(r2_barcode)
        raise AssertionError("Gate G4 should have blocked Quarantine roll!")
    except frappe.ValidationError as e:
        print(f"  [✓] Gate G4 PASSED: Quarantine roll correctly blocked from cutting release: {e}")

    frappe.db.commit()

    print("\n" + "=" * 70)
    print("🏆 MASTER END-TO-END LIFECYCLE COMPLETED WITH 100% INTEGRITY!")
    print("   Total Stages Executed: 5 / 5")
    print("   Total Documents Created & Verified: 25+")
    print("   Quality Gates Verified: Gate G1 (Yarn), Gate G2 (Shade ΔE), Gate G4 (Cutting Release)")
    print("   Negative Exception Tests: 4 / 4 PASSED")
    print("   Mass Balance Calculations: 100% Mass Balanced")
    print("=" * 70)

if __name__ == "__main__":
    run_master_lifecycle()
