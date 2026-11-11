import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime, flt, today

class TestPhase3SewingExport(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.style = self._get_or_create_style()
		self.bundle = self._get_or_create_cut_bundle()

	def test_01_unit_pitch_time_and_line_efficiency(self):
		line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"LINE-UNIT-{frappe.generate_hash(length=4)}",
			"line_name": "Unit Test Line 1",
			"workstation_count": 25,
			"standard_daily_capacity": 1000
		}).insert(ignore_permissions=True)

		plan = frappe.get_doc({
			"doctype": "Line Loading Plan",
			"sewing_line": line.name,
			"style": self.style.name,
			"plan_date": today(),
			"planned_operators": 20,
			"target_smv": 15.0,
			"daily_target_pieces": 800
		}).insert(ignore_permissions=True)

		# Pitch time = (15.0 * 60) / 20 = 45.0 seconds
		self.assertEqual(plan.pitch_time_sec, 45.0)

		log = frappe.get_doc({
			"doctype": "Hourly Production Log",
			"sewing_line": line.name,
			"log_date": today(),
			"hour_window": "Hour 1 (08:00 - 09:00)",
			"style": self.style.name,
			"smv": 15.0,
			"active_operators": 20,
			"target_output": 100,
			"actual_output": 80
		}).insert(ignore_permissions=True)

		# Efficiency = (80 * 15) / (20 * 60) * 100 = 1200 / 1200 * 100 = 100.0%
		self.assertEqual(log.line_efficiency_pct, 100.0)

	def test_02_unit_operator_efficiency_and_piece_rate(self):
		op = frappe.get_doc({
			"doctype": "Operator Skill Matrix",
			"operator_id": f"OP-UNIT-{frappe.generate_hash(length=4)}",
			"operator_name": "Kavitha Raman",
			"machine_type": "Single Needle Lockstitch",
			"skill_grade": "Grade A (Expert)",
			"efficiency_rating_pct": 95.0
		}).insert(ignore_permissions=True)

		self.assertEqual(op.efficiency_rating_pct, 95.0)

		prate = frappe.get_doc({
			"doctype": "Piece Rate Log",
			"operator_id": op.name,
			"work_date": today(),
			"total_pieces": 250,
			"piece_rate": 3.0
		}).insert(ignore_permissions=True)

		# Gross earnings = 250 * 3.0 = 750.0
		self.assertEqual(prate.gross_earnings, 750.0)

	def test_03_unit_aql_ansi_asq_z14_decision(self):
		# 1. Pass scenario: 0 Critical, Major <= Allowed
		audit_pass = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": today(),
			"style": self.style.name,
			"buyer_po": "PO-TEST-001",
			"lot_quantity": 3200,
			"sample_size": 125,
			"critical_defects": 0,
			"major_defects": 4,
			"allowed_major_defects": 5,
			"minor_defects": 8
		}).insert(ignore_permissions=True)

		self.assertEqual(audit_pass.aql_decision, "Pass")
		self.assertEqual(audit_pass.gate_g7_status, "Gate G7 Cleared")

		# 2. Fail scenario: 1 Critical defect
		audit_fail = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": today(),
			"style": self.style.name,
			"buyer_po": "PO-TEST-002",
			"lot_quantity": 3200,
			"sample_size": 125,
			"critical_defects": 1,
			"major_defects": 2,
			"allowed_major_defects": 5,
			"minor_defects": 3
		}).insert(ignore_permissions=True)

		self.assertEqual(audit_fail.aql_decision, "Fail")
		self.assertEqual(audit_fail.gate_g7_status, "Gate G7 Rejected")

	def test_04_unit_carton_cbm_volume_calculation(self):
		carton = frappe.get_doc({
			"doctype": "Carton Master",
			"carton_code": f"CTN-UNIT-{frappe.generate_hash(length=4)}",
			"length_cm": 60.0,
			"width_cm": 40.0,
			"height_cm": 30.0,
			"tare_weight_kg": 1.2
		}).insert(ignore_permissions=True)

		# CBM = (60 * 40 * 30) / 1,000,000 = 72,000 / 1,000,000 = 0.0720
		self.assertAlmostEqual(carton.cbm, 0.0720, places=4)

	def test_05_unit_commercial_invoice_fob_and_rodtep(self):
		plist = frappe.get_doc({
			"doctype": "Export Packing List",
			"buyer_po": "PO-EXPORT-TEST",
			"style": self.style.name,
			"total_cartons": 50,
			"total_pieces": 1200,
			"total_net_weight_kg": 240.0,
			"total_gross_weight_kg": 300.0,
			"total_cbm": 3.6
		}).insert(ignore_permissions=True)

		inv = frappe.get_doc({
			"doctype": "Commercial Export Invoice",
			"packing_list": plist.name,
			"invoice_no": f"INV-{frappe.generate_hash(length=5)}",
			"buyer": "Target Global Sourcing",
			"incoterms": "FOB (Free On Board)",
			"total_pieces": 1200,
			"unit_price_usd": 7.50,
			"export_incentive_rate": 3.5
		}).insert(ignore_permissions=True)

		# Total FOB = 1200 * 7.50 = 9000.0 USD
		self.assertEqual(inv.total_fob_usd, 9000.0)
		# Incentive = 9000.0 * 3.5% = 315.0 USD
		self.assertEqual(inv.export_incentive_usd, 315.0)

	def test_06_integration_gate_g6_sequential_bundle_scan(self):
		line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"LINE-G6-{frappe.generate_hash(length=4)}",
			"line_name": "G6 Test Line",
			"workstation_count": 30,
			"standard_daily_capacity": 1000
		}).insert(ignore_permissions=True)

		op = frappe.get_doc({
			"doctype": "Operator Skill Matrix",
			"operator_id": f"OP-G6-{frappe.generate_hash(length=4)}",
			"operator_name": "Muthu Kumar",
			"machine_type": "Single Needle Lockstitch",
			"efficiency_rating_pct": 88.0
		}).insert(ignore_permissions=True)

		bundle_code = self.bundle.name

		# Attempt to scan sequence 2 before sequence 1 -> MUST FAIL Gate G6
		with self.assertRaises(frappe.ValidationError) as cm:
			frappe.get_doc({
				"doctype": "Bundle Scan Event",
				"bundle_barcode": bundle_code,
				"sewing_line": line.name,
				"operation_sequence": 2,
				"operation_name": "Back Assembly",
				"operator_id": op.name,
				"scan_timestamp": now_datetime()
			}).insert(ignore_permissions=True)
		self.assertIn("Gate G6 Violation", str(cm.exception))

		# Now scan sequence 1 first -> Must Succeed
		scan1 = frappe.get_doc({
			"doctype": "Bundle Scan Event",
			"bundle_barcode": bundle_code,
			"sewing_line": line.name,
			"operation_sequence": 1,
			"operation_name": "Front Assembly",
			"operator_id": op.name,
			"scan_timestamp": now_datetime()
		}).insert(ignore_permissions=True)
		self.assertEqual(scan1.gate_g6_status, "Gate G6 Verified")

		# Now scan sequence 2 -> Must Succeed
		scan2 = frappe.get_doc({
			"doctype": "Bundle Scan Event",
			"bundle_barcode": bundle_code,
			"sewing_line": line.name,
			"operation_sequence": 2,
			"operation_name": "Back Assembly",
			"operator_id": op.name,
			"scan_timestamp": now_datetime()
		}).insert(ignore_permissions=True)
		self.assertEqual(scan2.gate_g6_status, "Gate G6 Verified")

		# Attempt duplicate scan for sequence 2 -> Must Fail
		with self.assertRaises(frappe.ValidationError) as cm_dup:
			frappe.get_doc({
				"doctype": "Bundle Scan Event",
				"bundle_barcode": bundle_code,
				"sewing_line": line.name,
				"operation_sequence": 2,
				"operation_name": "Back Assembly",
				"operator_id": op.name,
				"scan_timestamp": now_datetime()
			}).insert(ignore_permissions=True)
		self.assertIn("Duplicate Scan", str(cm_dup.exception))

	def test_07_integration_gate_g7_rejection_triggers_capa(self):
		audit = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": today(),
			"style": self.style.name,
			"buyer_po": "PO-CAPA-TEST",
			"lot_quantity": 2500,
			"sample_size": 125,
			"critical_defects": 2,
			"major_defects": 3,
			"allowed_major_defects": 5
		}).insert(ignore_permissions=True)

		self.assertEqual(audit.gate_g7_status, "Gate G7 Rejected")
		audit.submit()

		# Verify CAPA record was automatically created
		self.assertTrue(audit.auto_created_capa)
		capa = frappe.get_doc("CAPA", audit.auto_created_capa)
		self.assertEqual(capa.source_audit, audit.name)
		self.assertEqual(capa.department, "Sewing Floor")
		self.assertEqual(capa.status, "Open")

	def test_08_integration_gate_g8_packing_list_mass_validation(self):
		# Gross weight <= Net weight must fail Gate G8
		with self.assertRaises(frappe.ValidationError) as cm:
			frappe.get_doc({
				"doctype": "Export Packing List",
				"buyer_po": "PO-GATE8-FAIL",
				"style": self.style.name,
				"total_cartons": 10,
				"total_pieces": 240,
				"total_net_weight_kg": 50.0,
				"total_gross_weight_kg": 48.0,
				"total_cbm": 0.72
			}).insert(ignore_permissions=True)
		self.assertIn("Gate G8 Violation", str(cm.exception))

		# Valid packing list
		plist = frappe.get_doc({
			"doctype": "Export Packing List",
			"buyer_po": "PO-GATE8-PASS",
			"style": self.style.name,
			"total_cartons": 10,
			"total_pieces": 240,
			"total_net_weight_kg": 50.0,
			"total_gross_weight_kg": 62.0,
			"total_cbm": 0.72
		}).insert(ignore_permissions=True)
		self.assertEqual(plist.gate_g8_status, "Gate G8 Cleared")

	def test_09_e2e_bundle_to_sewing_to_aql_to_carton_export(self):
		# 1. Setup Line and Issue bundles
		line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"LINE-E2E-{frappe.generate_hash(length=4)}",
			"line_name": "E2E Modular Line",
			"workstation_count": 28,
			"standard_daily_capacity": 1200
		}).insert(ignore_permissions=True)

		op = frappe.get_doc({
			"doctype": "Operator Skill Matrix",
			"operator_id": f"OP-E2E-{frappe.generate_hash(length=4)}",
			"operator_name": "Sangeetha P",
			"machine_type": "Overlock 4-Thread",
			"efficiency_rating_pct": 92.0
		}).insert(ignore_permissions=True)

		# 2. Sewing floor issue
		issue = frappe.get_doc({
			"doctype": "Sewing Floor Issue",
			"cut_order": self.bundle.cut_order,
			"sewing_line": line.name,
			"issued_bundles_count": 10,
			"matched_trims_cleared": 1
		}).insert(ignore_permissions=True)
		issue.submit()
		self.assertEqual(issue.status, "Issued")

		# 3. Garment Finishing & Laundry
		recipe = frappe.get_doc({
			"doctype": "Wash Recipe",
			"recipe_code": f"RECIPE-E2E-{frappe.generate_hash(length=4)}",
			"recipe_name": "Bio-Polish Enzyme Wash",
			"wash_type": "Bio-Polish Wash",
			"liquor_ratio": "1:8",
			"temperature_c": 55.0,
			"cycle_minutes": 50
		}).insert(ignore_permissions=True)

		wash_order = frappe.get_doc({
			"doctype": "Garment Wash Order",
			"style": self.style.name,
			"recipe": recipe.name,
			"order_quantity": 240
		}).insert(ignore_permissions=True)
		wash_order.submit()

		# 4. Finishing inspection & Packing Release
		card = frappe.get_doc({
			"doctype": "Finishing Process Card",
			"style": self.style.name,
			"batch_qty": 240,
			"thread_trimming_passed": 1,
			"tunnel_pressing_passed": 1,
			"hangtag_attached": 1
		}).insert(ignore_permissions=True)
		card.submit()

		fin_insp = frappe.get_doc({
			"doctype": "Finishing Inspection",
			"finishing_card": card.name,
			"inspected_pieces": 240,
			"hand_feel_status": "Approved Soft",
			"spot_stain_count": 0,
			"measurement_ok": 1
		}).insert(ignore_permissions=True)
		self.assertEqual(fin_insp.status, "Passed")
		fin_insp.submit()

		# 5. AQL Audit (Gate G7 Clearance)
		aql = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": today(),
			"style": self.style.name,
			"buyer_po": "PO-E2E-EXPORT-01",
			"lot_quantity": 240,
			"sample_size": 32,
			"critical_defects": 0,
			"major_defects": 1,
			"allowed_major_defects": 2
		}).insert(ignore_permissions=True)
		self.assertEqual(aql.gate_g7_status, "Gate G7 Cleared")
		aql.submit()

		# 6. Carton Master & Packing
		carton = frappe.get_doc({
			"doctype": "Carton Master",
			"carton_code": f"CTN-E2E-{frappe.generate_hash(length=4)}",
			"length_cm": 60.0,
			"width_cm": 40.0,
			"height_cm": 30.0,
			"tare_weight_kg": 1.2
		}).insert(ignore_permissions=True)

		rule = frappe.get_doc({
			"doctype": "Packing Rule",
			"rule_code": f"RULE-E2E-{frappe.generate_hash(length=4)}",
			"packing_mode": "Solid Size Solid Color",
			"pieces_per_carton": 24
		}).insert(ignore_permissions=True)

		ctn_entry = frappe.get_doc({
			"doctype": "Carton Packing Entry",
			"carton_barcode": f"(01)98765432101234(21)CTN-{frappe.generate_hash(length=4)}",
			"carton_master": carton.name,
			"packing_rule": rule.name,
			"style": self.style.name,
			"target_pieces": 24,
			"gross_weight_kg": 6.2,
			"net_weight_kg": 5.0,
			"items": [
				{"garment_barcode": f"GAR-{i:03d}", "size": "M", "colorway": "Navy"}
				for i in range(1, 25)
			]
		}).insert(ignore_permissions=True)
		self.assertEqual(ctn_entry.scanned_pieces, 24)
		ctn_entry.submit()
		self.assertEqual(ctn_entry.status, "Closed")

		# 7. Export Packing List & Commercial Invoice (Gate G8)
		plist = frappe.get_doc({
			"doctype": "Export Packing List",
			"buyer_po": "PO-E2E-EXPORT-01",
			"style": self.style.name,
			"total_cartons": 10,
			"total_pieces": 240,
			"total_net_weight_kg": 50.0,
			"total_gross_weight_kg": 62.0,
			"total_cbm": 0.72
		}).insert(ignore_permissions=True)
		self.assertEqual(plist.gate_g8_status, "Gate G8 Cleared")
		plist.submit()

		inv = frappe.get_doc({
			"doctype": "Commercial Export Invoice",
			"packing_list": plist.name,
			"invoice_no": f"INV-E2E-{frappe.generate_hash(length=4)}",
			"buyer": "Target Global Sourcing",
			"incoterms": "FOB (Free On Board)",
			"total_pieces": 240,
			"unit_price_usd": 6.50,
			"export_incentive_rate": 3.5
		}).insert(ignore_permissions=True)
		self.assertEqual(inv.total_fob_usd, 1560.0)
		self.assertEqual(inv.export_incentive_usd, 54.6)
		inv.submit()

		# 8. Container Stuffing Entry
		stuff = frappe.get_doc({
			"doctype": "Container Stuffing Entry",
			"container_no": f"MSKU{frappe.generate_hash(length=7).upper()}",
			"seal_no": f"SL-{frappe.generate_hash(length=6).upper()}",
			"container_size": "40ft High Cube",
			"cartons_loaded": 10,
			"total_cbm_loaded": 0.72,
			"packing_list": plist.name
		}).insert(ignore_permissions=True)
		stuff.submit()
		self.assertEqual(stuff.docstatus, 1)

	def test_10_gravitas_zero_core_integrity(self):
		for repo_path in ["/home/pavithran/frappe-bench/apps/frappe", "/home/pavithran/frappe-bench/apps/erpnext"]:
			status = subprocess.check_output(["git", "status", "--porcelain"], cwd=repo_path).decode().strip()
			self.assertEqual(status, "", f"Zero-Core violation: Untracked changes detected in {repo_path}")

	# Helpers
	def _get_or_create_style(self):
		code = "STY-TEST-SEW"
		if not frappe.db.exists("Style Master", code):
			if not frappe.db.exists("Size Scale", "SCALE-TEST"):
				frappe.get_doc({
					"doctype": "Size Scale",
					"scale_code": "SCALE-TEST",
					"scale_name": "Test Sizing",
					"sizes": "S, M, L, XL"
				}).insert(ignore_permissions=True)
			frappe.get_doc({
				"doctype": "Style Master",
				"style_code": code,
				"style_name": "Test Sewing Crew Tee",
				"buyer": "Target USA",
				"size_scale": "SCALE-TEST",
				"target_smv": 15.0
			}).insert(ignore_permissions=True)
		return frappe.get_doc("Style Master", code)

	def _get_or_create_cut_bundle(self):
		bundle_code = "BNDL-TEST-0001"
		if not frappe.db.exists("Cut Bundle", bundle_code):
			sreq = frappe.get_doc({
				"doctype": "Sample Request",
				"naming_series": "SREQ-.YYYY.-.#####",
				"style": self.style.name,
				"sample_type": "Pre-Production (PP) Sample",
				"request_date": today(),
				"target_date": today(),
				"quantity": 3
			}).insert(ignore_permissions=True)

			sapr = frappe.get_doc({
				"doctype": "Sample Approval",
				"naming_series": "SAPR-.YYYY.-.#####",
				"sample_request": sreq.name,
				"style": self.style.name,
				"sample_type": "Pre-Production (PP) Sample",
				"evaluation_date": today(),
				"evaluator": "Lead QA Inspector",
				"fit_decision": "Approved",
				"measurement_audits": [
					{"pom_code": "POM-CHEST", "point_of_measure": "Chest", "target_cm": 52.0, "actual_cm": 52.1, "tolerance_cm": 0.5}
				]
			}).insert(ignore_permissions=True)
			sapr.submit()

			# Roll & Relaxation
			rnd = frappe.generate_hash(length=4)
			roll = frappe.get_doc({
				"doctype": "Fabric Roll",
				"roll_barcode": f"ROL-SEW-{rnd}",
				"fabric_item": "FAB-SJ-160-30S",
				"net_weight_kg": 25.0,
				"length_meters": 70.0,
				"status": "Available",
				"qc_grade": "Grade A"
			}).insert(ignore_permissions=True)

			rlx = frappe.get_doc({
				"doctype": "Fabric Relaxation Log",
				"naming_series": "RELAX-.YYYY.-.#####",
				"fabric_roll": roll.name,
				"unroll_date": "2026-11-09",
				"unroll_time": "08:00:00",
				"relax_end_date": "2026-11-10",
				"relax_end_time": "09:00:00",
				"required_relaxation_hours": 24.0
			})
			rlx.insert(ignore_permissions=True)
			rlx.submit()

			mkr = frappe.get_doc({
				"doctype": "Marker Planning",
				"marker_code": f"MKR-SEW-{rnd}",
				"style": self.style.name,
				"marker_width_cm": 180.0,
				"marker_length_meters": 4.5,
				"total_garments_in_marker": 4,
				"cad_efficiency_pct": 85.0
			}).insert(ignore_permissions=True)

			lay = frappe.get_doc({
				"doctype": "Lay Plan",
				"naming_series": "LAY-.YYYY.-.#####",
				"marker": mkr.name,
				"style": self.style.name,
				"total_plies": 25,
				"rolls": [
					{"fabric_roll": roll.name, "start_weight_kg": 25.0, "end_weight_kg": 3.0, "plies_spread": 25}
				]
			})
			lay.insert(ignore_permissions=True)
			lay.submit()

			co = frappe.get_doc({
				"doctype": "Cut Order",
				"naming_series": "CO-.YYYY.-.#####",
				"style": self.style.name,
				"lay_plan": lay.name,
				"order_quantity": 100,
				"sample_approval_pp": sapr.name
			}).insert(ignore_permissions=True)

			if not frappe.db.exists("Colorway", "CW-NAVY"):
				frappe.get_doc({
					"doctype": "Colorway",
					"colorway_code": "CW-NAVY",
					"colorway_name": "Navy Blue",
					"style": self.style.name
				}).insert(ignore_permissions=True)

			frappe.get_doc({
				"doctype": "Cut Bundle",
				"bundle_barcode": bundle_code,
				"cut_order": co.name,
				"style": self.style.name,
				"size": "M",
				"colorway": "CW-NAVY",
				"bundle_sequence": 1,
				"ply_start": 1,
				"ply_end": 24,
				"quantity": 24
			}).insert(ignore_permissions=True)
		return frappe.get_doc("Cut Bundle", bundle_code)
