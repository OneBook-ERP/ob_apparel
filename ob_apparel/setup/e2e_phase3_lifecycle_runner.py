import frappe
from frappe.utils import today, now_datetime, add_to_date, flt

def run_phase3_lifecycle():
	"""
	Complete Autonomous Human-Like Factory Data Entry Simulation:
	Phase 3 (TM07 - TM13) Garment Assembly, CMT, Quality Gates & Export Logistics.
	"""
	print("\n" + "="*80)
	print("  STARTING PHASE 3 END-TO-END HUMAN DATA ENTRY SIMULATION")
	print("  OneBook Apparel & Textile Manufacturing ERP (Frappe v16)")
	print("="*80 + "\n")

	frappe.set_user("Administrator")
	rnd = frappe.generate_hash(length=4)
	audit_trail = {}

	# -------------------------------------------------------------------------
	# STAGE 1: TM07 Style & PLM (Master Creation & Gate G3 Pre-Production Approval)
	# -------------------------------------------------------------------------
	print("[STAGE 1/7] TM07: Style Catalog, Graded Specifications & Gate G3 Approval...")

	scale_code = f"SCALE-POLO-{rnd}"
	if not frappe.db.exists("Size Scale", scale_code):
		scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": scale_code,
			"scale_name": "Adult Pique Polo Scale",
			"scale_type": "Alpha",
			"sizes": "S\nM\nL\nXL\nXXL"
		}).insert(ignore_permissions=True)

	style_code = f"STY-POLO-{rnd}"
	style = frappe.get_doc({
		"doctype": "Style Master",
		"style_code": style_code,
		"style_name": "Men's Pique Polo Shirt with Ribbed Collar",
		"buyer": "Marks & Spencer UK",
		"season": "Spring/Summer",
		"division": "Menswear",
		"product_category": "Polo Shirt",
		"size_scale": scale_code,
		"target_smv": 16.5,
		"lead_time_days": 45
	}).insert(ignore_permissions=True)
	audit_trail["style"] = style.name

	cw_code = f"CW-NVY-{rnd}"
	colorway = frappe.get_doc({
		"doctype": "Colorway",
		"colorway_code": cw_code,
		"colorway_name": "Classic Midnight Navy",
		"style": style.name
	}).insert(ignore_permissions=True)

	# Tech Pack
	tp = frappe.get_doc({
		"doctype": "Tech Pack",
		"naming_series": "TP-.YYYY.-.#####",
		"style": style.name,
		"revision_no": 1,
		"stitch_spi": 12,
		"seam_type": "Overlock + Single Needle Lockstitch",
		"bom_lines": [
			{"item_type": "Fabric", "item_code": "FAB-SJ-160-30S", "consumption": 1.35, "uom": "Meter", "wastage_pct": 4.0},
			{"item_type": "Button", "item_code": "TRM-BTN-MOP-18L", "consumption": 3.0, "uom": "Piece", "wastage_pct": 2.0}
		],
		"measurements": [
			{"pom_code": "POM-CHEST", "point_of_measure": "Chest Half Width", "size": "M", "target_dimension_cm": 52.0, "tolerance_cm": 0.5},
			{"pom_code": "POM-LENGTH", "point_of_measure": "Body Length from HPS", "size": "M", "target_dimension_cm": 72.0, "tolerance_cm": 1.0}
		]
	}).insert(ignore_permissions=True)
	tp.submit()
	audit_trail["tech_pack"] = tp.name

	# Sample Request & Gate G3 Approval
	sreq = frappe.get_doc({
		"doctype": "Sample Request",
		"naming_series": "SREQ-.YYYY.-.#####",
		"style": style.name,
		"sample_type": "Pre-Production (PP) Sample",
		"request_date": today(),
		"target_date": add_to_date(today(), days=5),
		"quantity": 3
	}).insert(ignore_permissions=True)

	sapr = frappe.get_doc({
		"doctype": "Sample Approval",
		"naming_series": "SAPR-.YYYY.-.#####",
		"sample_request": sreq.name,
		"style": style.name,
		"sample_type": "Pre-Production (PP) Sample",
		"evaluation_date": today(),
		"evaluator": "Michael Davies (Lead Buyer QA)",
		"fit_decision": "Approved",
		"measurement_audits": [
			{"pom_code": "POM-CHEST", "point_of_measure": "Chest Half Width", "target_cm": 52.0, "actual_cm": 52.1, "tolerance_cm": 0.5},
			{"pom_code": "POM-LENGTH", "point_of_measure": "Body Length from HPS", "target_cm": 72.0, "actual_cm": 72.2, "tolerance_cm": 1.0}
		]
	}).insert(ignore_permissions=True)
	sapr.submit()
	audit_trail["sample_approval_g3"] = sapr.name
	print(f"  --> Style {style.name} configured. Gate G3 PP Approval: {sapr.gate_g3_status}")

	# -------------------------------------------------------------------------
	# STAGE 2: TM08 Costing & Budgeting (FOB Price Quotation Engine)
	# -------------------------------------------------------------------------
	print("[STAGE 2/7] TM08: Operation Breakdown, Pre-Costing Sheet & Order Budget...")

	ob = frappe.get_doc({
		"doctype": "Operation Breakdown",
		"naming_series": "OBD-.YYYY.-.#####",
		"style": style.name,
		"total_smv": 16.5,
		"cost_per_minute": 0.12
	}).insert(ignore_permissions=True)
	ob.submit()

	costing = frappe.get_doc({
		"doctype": "Pre Costing Sheet",
		"naming_series": "COST-.YYYY.-.#####",
		"style": style.name,
		"buyer": style.buyer,
		"order_quantity": 1200,
		"total_cm_cost": 1.98,
		"other_costs": 0.35,
		"margin_pct": 18.0,
		"fabrics": [
			{"fabric_item": "FAB-SJ-160-30S", "consumption_meters": 1.35, "rate_per_meter": 3.20, "wastage_pct": 4.0}
		],
		"trims": [
			{"item_type": "Button", "trim_name": "MOP Buttons 18L", "consumption": 3.0, "rate": 0.06},
			{"item_type": "Label", "trim_name": "Woven Neck Label", "consumption": 1.0, "rate": 0.08},
			{"item_type": "Polybag", "trim_name": "Self Adhesive Polybag", "consumption": 1.0, "rate": 0.05}
		]
	}).insert(ignore_permissions=True)
	costing.submit()
	audit_trail["costing"] = costing.name
	subtotal = costing.total_fabric_cost + costing.total_trim_cost + costing.total_cm_cost + costing.other_costs
	print(f"  --> Pre-Costing Sheet {costing.name}: Subtotal Cost = ${subtotal:.2f}, Calculated FOB = ${costing.fob_price}")

	budget = frappe.get_doc({
		"doctype": "Order Budget",
		"naming_series": "OBDG-.YYYY.-.#####",
		"style": style.name,
		"costing_sheet": costing.name,
		"order_quantity": 1200,
		"budgeted_fabric_cost": flt(costing.total_fabric_cost * 1200, 2),
		"budgeted_trim_cost": flt(costing.total_trim_cost * 1200, 2),
		"budgeted_cm_cost": flt(costing.total_cm_cost * 1200, 2)
	}).insert(ignore_permissions=True)
	budget.submit()

	# -------------------------------------------------------------------------
	# STAGE 3: TM09 Cutting Room Execution (24h Relaxation, CAD Marker & Cut Bundles)
	# -------------------------------------------------------------------------
	print("[STAGE 3/7] TM09: 24h Conditioning, CAD Lay Plan, Gate G5 Cut Order & Serialized QR Bundles...")

	roll_code = f"ROL-PIQUE-{rnd}"
	roll = frappe.get_doc({
		"doctype": "Fabric Roll",
		"roll_barcode": roll_code,
		"fabric_item": "FAB-SJ-160-30S",
		"net_weight_kg": 48.5,
		"length_meters": 120.0,
		"status": "Available",
		"qc_grade": "Grade A"
	}).insert(ignore_permissions=True)

	rlx = frappe.get_doc({
		"doctype": "Fabric Relaxation Log",
		"naming_series": "RELAX-.YYYY.-.#####",
		"fabric_roll": roll.name,
		"unroll_date": "2026-11-09",
		"unroll_time": "07:00:00",
		"relax_end_date": "2026-11-10",
		"relax_end_time": "08:30:00",
		"required_relaxation_hours": 24.0
	}).insert(ignore_permissions=True)
	rlx.submit()

	mkr = frappe.get_doc({
		"doctype": "Marker Planning",
		"marker_code": f"MKR-POLO-{rnd}",
		"style": style.name,
		"marker_width_cm": 180.0,
		"marker_length_meters": 5.2,
		"total_garments_in_marker": 4,
		"cad_efficiency_pct": 87.5
	}).insert(ignore_permissions=True)

	lay = frappe.get_doc({
		"doctype": "Lay Plan",
		"naming_series": "LAY-.YYYY.-.#####",
		"marker": mkr.name,
		"style": style.name,
		"total_plies": 25,
		"rolls": [
			{"fabric_roll": roll.name, "start_weight_kg": 48.5, "end_weight_kg": 5.5, "plies_spread": 25}
		]
	}).insert(ignore_permissions=True)
	lay.submit()

	co = frappe.get_doc({
		"doctype": "Cut Order",
		"naming_series": "CO-.YYYY.-.#####",
		"style": style.name,
		"lay_plan": lay.name,
		"sample_approval_pp": sapr.name,
		"order_quantity": 100
	}).insert(ignore_permissions=True)
	co.submit()
	audit_trail["cut_order"] = co.name
	print(f"  --> Cut Order {co.name}: Gate G5 Status = {co.gate_g5_status}")

	# Generate Cut Bundles
	bundles = []
	for b_seq in range(1, 5):
		bcode = f"BNDL-{rnd}-{b_seq:02d}"
		bndl = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": bcode,
			"cut_order": co.name,
			"style": style.name,
			"size": "M",
			"colorway": cw_code,
			"bundle_sequence": b_seq,
			"ply_start": ((b_seq - 1) * 25) + 1,
			"ply_end": b_seq * 25,
			"quantity": 25
		}).insert(ignore_permissions=True)
		bundles.append(bndl)
	audit_trail["bundles"] = [b.name for b in bundles]

	# Cutting Scrap Wastage Accounting
	cwaste = frappe.get_doc({
		"doctype": "Cutting Room Wastage Entry",
		"naming_series": "CWST-.YYYY.-.#####",
		"cut_order": co.name,
		"total_input_fabric_kg": 43.0,
		"cut_parts_weight_kg": 37.4,
		"end_loss_kg": 2.2,
		"side_cutting_kg": 1.0,
		"remnants_kg": 2.4
	}).insert(ignore_permissions=True)
	cwaste.submit()

	# -------------------------------------------------------------------------
	# STAGE 3.5: TM06 Subcontracting Extension (Panel Embroidery Dispatch & Loss Reconciliation)
	# -------------------------------------------------------------------------
	print("[STAGE 3.5] TM06: Subcontracting Annexure Challan & Process Loss Verification...")
	jwc = frappe.get_doc({
		"doctype": "Job Work Challan",
		"vendor": "Apex Embroidery Hub",
		"vendor_gstin": "33AABCT1332L1Z1",
		"operation_type": "Computer Embroidery",
		"dispatch_date": today(),
		"vehicle_no": "TN-38-BZ-4412",
		"items": [
			{
				"bundle_barcode": bundles[0].name,
				"style": style.name,
				"colorway": cw_code,
				"panel_count": 25,
				"gross_weight_kg": 6.2
			}
		]
	}).insert(ignore_permissions=True)
	jwc.submit()
	print(f"  --> Job Work Challan {jwc.name}: Dispatched 25 panels for Embroidery. Status: {jwc.status}")

	jw_loss = frappe.get_doc({
		"doctype": "Job Work Loss Entry",
		"job_work_challan": jwc.name,
		"received_panels": 25,
		"contracted_loss_cap_pct": 2.0,
		"panel_cost_inr": 85.0
	}).insert(ignore_permissions=True)
	print(f"  --> Job Work Return Reconciled: Received {jw_loss.received_panels}/25 panels. Status: {jw_loss.status}")

	# -------------------------------------------------------------------------
	# STAGE 4: TM10 Sewing Floor Execution & Gate G6 Sequential QR Scanning
	# -------------------------------------------------------------------------
	print("[STAGE 4/7] TM10: Line Loading, Sewing Floor Issue & Gate G6 Sequential Bundle Scans...")

	line = frappe.get_doc({
		"doctype": "Sewing Line",
		"line_code": f"LINE-4-{rnd}",
		"line_name": "Modular Polo Assembly Line 4",
		"workstation_count": 28,
		"standard_daily_capacity": 1000
	}).insert(ignore_permissions=True)

	op = frappe.get_doc({
		"doctype": "Operator Skill Matrix",
		"operator_id": f"OP-701-{rnd}",
		"operator_name": "V. Radhika",
		"machine_type": "Overlock 4-Thread",
		"skill_grade": "Grade A (Expert)",
		"efficiency_rating_pct": 94.0
	}).insert(ignore_permissions=True)

	s_issue = frappe.get_doc({
		"doctype": "Sewing Floor Issue",
		"naming_series": "SISS-.YYYY.-.#####",
		"cut_order": co.name,
		"sewing_line": line.name,
		"issued_bundles_count": len(bundles),
		"matched_trims_cleared": 1
	}).insert(ignore_permissions=True)
	s_issue.submit()

	# Gate G6: Sequential Scan Events
	target_bundle = bundles[0].name
	operations = [
		(1, "Front Assembly"),
		(2, "Back Assembly"),
		(3, "Sleeve Attachment"),
		(4, "Collar Attachment"),
		(5, "Side Seam & Bottom Hem")
	]

	print(f"  --> Simulating sequential shop-floor QR scans for Bundle {target_bundle}:")
	for seq, op_name in operations:
		scan = frappe.get_doc({
			"doctype": "Bundle Scan Event",
			"naming_series": "SCAN-.YYYY.-.#####",
			"bundle_barcode": target_bundle,
			"sewing_line": line.name,
			"operation_sequence": seq,
			"operation_name": op_name,
			"operator_id": op.name,
			"scan_timestamp": now_datetime()
		}).insert(ignore_permissions=True)
		print(f"      [Op {seq}: {op_name}] -> {scan.gate_g6_status} ({scan.name})")

	# Hourly Log
	hlog = frappe.get_doc({
		"doctype": "Hourly Production Log",
		"naming_series": "HPRD-.YYYY.-.#####",
		"sewing_line": line.name,
		"log_date": today(),
		"hour_window": "Hour 2 (09:00 - 10:00)",
		"style": style.name,
		"smv": 16.5,
		"active_operators": 28,
		"target_output": 100,
		"actual_output": 98
	}).insert(ignore_permissions=True)
	print(f"  --> Hourly Output: {hlog.actual_output} pcs. Line Efficiency: {hlog.line_efficiency_pct}%")

	# -------------------------------------------------------------------------
	# STAGE 5: TM11 Quality, AQL & CAPA (Gate G7 Pre-Shipment Audit)
	# -------------------------------------------------------------------------
	print("[STAGE 5/7] TM11: Garment Inspection & Gate G7 AQL Pre-Shipment Clearance...")

	# Inline Inspection
	ginsp = frappe.get_doc({
		"doctype": "Garment Inspection",
		"naming_series": "GINSP-.YYYY.-.#####",
		"inspection_type": "Endline Inspection",
		"sewing_line": line.name,
		"style": style.name,
		"bundle_barcode": target_bundle,
		"inspected_qty": 25,
		"defective_qty": 1
	}).insert(ignore_permissions=True)
	print(f"  --> Endline Inspection Pass Rate: {ginsp.pass_rate_pct}%")

	# Gate G7 AQL Audit: Normal ANSI/ASQ Z1.4
	aql = frappe.get_doc({
		"doctype": "AQL Inspection Audit",
		"naming_series": "AQL-.YYYY.-.#####",
		"audit_date": today(),
		"style": style.name,
		"buyer_po": f"PO-MS-UK-{rnd}",
		"lot_quantity": 1200,
		"sample_size": 80,
		"critical_defects": 0,
		"major_defects": 2,
		"allowed_major_defects": 3,
		"minor_defects": 5
	}).insert(ignore_permissions=True)
	aql.submit()
	audit_trail["aql_audit"] = aql.name
	print(f"  --> AQL Inspection Audit {aql.name}: Decision = {aql.aql_decision}, Gate G7 = {aql.gate_g7_status}")

	# -------------------------------------------------------------------------
	# STAGE 6: TM12 Garment Finishing & Laundry (Wash Order, Tumbler & Release)
	# -------------------------------------------------------------------------
	print("[STAGE 6/7] TM12: Wet Laundry Processing, Dry Finishing Process Card & Packing Release...")

	w_recipe = frappe.get_doc({
		"doctype": "Wash Recipe",
		"recipe_code": f"REC-BIO-{rnd}",
		"recipe_name": "Pique Soft Enzyme & Silicone Wash",
		"wash_type": "Bio-Polish Wash",
		"liquor_ratio": "1:8",
		"temperature_c": 50.0,
		"cycle_minutes": 45
	}).insert(ignore_permissions=True)

	gwo = frappe.get_doc({
		"doctype": "Garment Wash Order",
		"naming_series": "GWO-.YYYY.-.#####",
		"style": style.name,
		"recipe": w_recipe.name,
		"order_quantity": 1200
	}).insert(ignore_permissions=True)
	gwo.submit()

	wbat = frappe.get_doc({
		"doctype": "Wash Batch",
		"naming_series": "WBAT-.YYYY.-.#####",
		"wash_order": gwo.name,
		"tumbler_id": "TUMBLER-03",
		"piece_count": 300,
		"net_weight_kg": 66.0,
		"cycle_minutes": 45,
		"status": "Tumble Dried"
	}).insert(ignore_permissions=True)
	wbat.submit()

	fpc = frappe.get_doc({
		"doctype": "Finishing Process Card",
		"naming_series": "FPC-.YYYY.-.#####",
		"style": style.name,
		"batch_qty": 300,
		"thread_trimming_passed": 1,
		"tunnel_pressing_passed": 1,
		"hangtag_attached": 1,
		"status": "Completed"
	}).insert(ignore_permissions=True)
	fpc.submit()

	finsp = frappe.get_doc({
		"doctype": "Finishing Inspection",
		"naming_series": "FINSP-.YYYY.-.#####",
		"finishing_card": fpc.name,
		"inspected_pieces": 300,
		"hand_feel_status": "Approved Soft",
		"spot_stain_count": 0,
		"measurement_ok": 1
	}).insert(ignore_permissions=True)
	finsp.submit()

	grel = frappe.get_doc({
		"doctype": "Garment Packing Release",
		"naming_series": "GREL-.YYYY.-.#####",
		"wash_order": gwo.name,
		"cleared_quantity": 1200,
		"quality_inspector": "K. Sundaram",
		"release_status": "Cleared for Packing"
	}).insert(ignore_permissions=True)
	grel.submit()
	print(f"  --> Garment Packing Release {grel.name} Cleared for 1,200 garments.")

	# -------------------------------------------------------------------------
	# STAGE 7: TM13 Packing & Export Logistics (Gate G8 Reconciliation & Container Stuffing)
	# -------------------------------------------------------------------------
	print("[STAGE 7/7] TM13: Carton Packing, Gate G8 Export Packing List, Customs Invoice & Container Stuffing...")

	carton = frappe.get_doc({
		"doctype": "Carton Master",
		"carton_code": f"CTN-EXPORT-{rnd}",
		"length_cm": 60.0,
		"width_cm": 40.0,
		"height_cm": 30.0,
		"tare_weight_kg": 1.20
	}).insert(ignore_permissions=True)

	p_rule = frappe.get_doc({
		"doctype": "Packing Rule",
		"rule_code": f"RULE-PREPACK-{rnd}",
		"buyer": style.buyer,
		"packing_mode": "Ratio Prepack Assortment",
		"ratio_details": "S:2, M:8, L:8, XL:4, XXL:2 (Total 24 pcs)",
		"pieces_per_carton": 24
	}).insert(ignore_permissions=True)

	# Scan-to-Pack Carton
	c_entry = frappe.get_doc({
		"doctype": "Carton Packing Entry",
		"carton_barcode": f"(01)95012345678903(21)CTN-{rnd}-01",
		"carton_master": carton.name,
		"packing_rule": p_rule.name,
		"style": style.name,
		"target_pieces": 24,
		"gross_weight_kg": 6.48,
		"net_weight_kg": 5.28,
		"items": [
			{"garment_barcode": f"POLO-{rnd}-{i:03d}", "size": "M", "colorway": cw_code}
			for i in range(1, 25)
		]
	}).insert(ignore_permissions=True)
	c_entry.submit()
	print(f"  --> Packed Carton {c_entry.name}: {c_entry.scanned_pieces} pcs (Volume = {c_entry.cbm} CBM)")

	# Master Export Packing List (Gate G8 Verification)
	plist = frappe.get_doc({
		"doctype": "Export Packing List",
		"naming_series": "PLIST-.YYYY.-.#####",
		"buyer_po": f"PO-MS-UK-{rnd}",
		"style": style.name,
		"total_cartons": 50,
		"total_pieces": 1200,
		"total_net_weight_kg": 264.0,
		"total_gross_weight_kg": 324.0,
		"total_cbm": 3.60
	}).insert(ignore_permissions=True)
	plist.submit()
	audit_trail["packing_list"] = plist.name
	print(f"  --> Export Packing List {plist.name}: Gate G8 Clearance = {plist.gate_g8_status}")

	# Buyer & Export Compliance Checklist Verification
	bcomp = frappe.get_doc({
		"doctype": "Buyer Compliance Checklist",
		"checklist_code": f"BCHK-{rnd}",
		"buyer": style.buyer,
		"style": style.name,
		"needle_detection_required": 1,
		"rsl_mrsl_tested": 1,
		"barcode_scan_packing_verified": 1
	}).insert(ignore_permissions=True)
	print(f"  --> Buyer Compliance Checklist {bcomp.name}: Status = {bcomp.status}")

	edck = frappe.get_doc({
		"doctype": "Export Document Checklist",
		"packing_list": plist.name,
		"commercial_invoice_verified": 1,
		"customs_shipping_bill_ready": 1,
		"bill_of_lading_confirmed": 1,
		"certificate_of_origin_ready": 1
	}).insert(ignore_permissions=True)
	edck.submit()
	print(f"  --> Export Document Checklist {edck.name}: Gate-Out Clearance = {edck.gate_out_clearance}")

	# Commercial Export Invoice
	cinv = frappe.get_doc({
		"doctype": "Commercial Export Invoice",
		"naming_series": "CINV-.YYYY.-.#####",
		"packing_list": plist.name,
		"invoice_no": f"EXP-INV-2026-{rnd}",
		"buyer": style.buyer,
		"incoterms": "FOB (Free On Board)",
		"total_pieces": 1200,
		"unit_price_usd": 6.85,
		"export_incentive_rate": 3.50
	}).insert(ignore_permissions=True)
	cinv.submit()
	print(f"  --> Commercial Invoice {cinv.invoice_no}: FOB Value = ${cinv.total_fob_usd} USD, RoDTEP Incentive = ${cinv.export_incentive_usd} USD")

	# Container Stuffing
	stuff = frappe.get_doc({
		"doctype": "Container Stuffing Entry",
		"naming_series": "STUFF-.YYYY.-.#####",
		"container_no": f"TGHU{frappe.generate_hash(length=7).upper()}",
		"seal_no": f"CUSTOMS-SEAL-{rnd}",
		"container_size": "40ft High Cube",
		"cartons_loaded": 50,
		"total_cbm_loaded": 3.60,
		"packing_list": plist.name,
		"status": "Sealed"
	}).insert(ignore_permissions=True)
	stuff.submit()

	# Shipping Line Booking
	sbook = frappe.get_doc({
		"doctype": "Shipping Line Booking",
		"naming_series": "SBOOK-.YYYY.-.#####",
		"forwarder": "Kuehne + Nagel Logistics",
		"vessel_name": "CMA CGM Palais Royal",
		"voyage_no": "VOY-2026-EU04",
		"bl_number": f"MEDU{rnd.upper()}9921",
		"port_of_loading": "Chennai Port (INMAA)",
		"port_of_discharge": "Port of Felixstowe (GBFXT)",
		"etd": today(),
		"eta": add_to_date(today(), days=22),
		"status": "Booked"
	}).insert(ignore_permissions=True)
	sbook.submit()
	print(f"  --> Ocean Vessel Booking {sbook.vessel_name} (BL: {sbook.bl_number}) loaded. Status: {sbook.status}")

	print("\n" + "="*80)
	print("  PHASE 3 LIFECYCLE SIMULATION COMPLETED SUCCESSFULLY (100% PASS)")
	print("="*80 + "\n")
	return audit_trail
