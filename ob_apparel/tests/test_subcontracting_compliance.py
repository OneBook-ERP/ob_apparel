import unittest
import frappe
from frappe.utils import nowdate

class TestSubcontractingCompliance(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6)

	def test_01_unit_job_work_rate_card_validation(self):
		rate_card = frappe.get_doc({
			"doctype": "Job Work Rate Card",
			"rate_card_code": f"RC-{self.rnd}",
			"vendor": "Apex Embroidery Hub",
			"operation_type": "Computer Embroidery",
			"rate_per_piece": 0, # Invalid
			"process_loss_allowance_pct": 2.0,
			"effective_from": nowdate()
		})
		with self.assertRaises(frappe.ValidationError):
			rate_card.insert()

		# Invalid loss cap > 20%
		rate_card.rate_per_piece = 12.50
		rate_card.process_loss_allowance_pct = 25.0
		with self.assertRaises(frappe.ValidationError):
			rate_card.insert()

		# Valid
		rate_card.process_loss_allowance_pct = 2.0
		rate_card.insert()
		self.assertEqual(rate_card.rate_per_piece, 12.50)

	def test_02_unit_job_work_loss_cap_and_debit_note_calculation(self):
		existing_bundle = frappe.db.get_value("Cut Bundle", {}, "name")
		bundle_code = existing_bundle or f"BNDL-{self.rnd}"

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"vendor": "Apex Embroidery Hub",
			"vendor_gstin": "33AABCT1332L1Z1",
			"operation_type": "Computer Embroidery",
			"dispatch_date": nowdate(),
			"vehicle_no": "TN-38-BZ-4412",
			"items": [
				{
					"bundle_barcode": bundle_code,
					"panel_count": 100,
					"gross_weight_kg": 25.0
				}
			]
		}).insert()
		challan.submit()
		self.assertEqual(challan.total_panels, 100)
		self.assertEqual(challan.status, "Dispatched")

		# Case A: Loss within tolerance (1 panel lost, cap is 2% = 2 panels)
		loss_entry_ok = frappe.get_doc({
			"doctype": "Job Work Loss Entry",
			"job_work_challan": challan.name,
			"received_panels": 99,
			"contracted_loss_cap_pct": 2.0,
			"panel_cost_inr": 85.0
		}).insert()
		self.assertEqual(loss_entry_ok.actual_loss_pct, 1.0)
		self.assertEqual(loss_entry_ok.excess_loss_panels, 0)
		self.assertEqual(loss_entry_ok.debit_note_amount, 0.0)
		self.assertEqual(loss_entry_ok.status, "Within Tolerance")

		# Case B: Excess loss (5 panels lost, cap is 2 panels -> 3 excess panels)
		loss_entry_excess = frappe.get_doc({
			"doctype": "Job Work Loss Entry",
			"job_work_challan": challan.name,
			"received_panels": 95,
			"contracted_loss_cap_pct": 2.0,
			"panel_cost_inr": 85.0
		}).insert()
		self.assertEqual(loss_entry_excess.actual_loss_pct, 5.0)
		self.assertEqual(loss_entry_excess.excess_loss_panels, 3)
		self.assertEqual(loss_entry_excess.debit_note_amount, 255.0) # 3 * 85
		self.assertEqual(loss_entry_excess.status, "Excess Loss Debit Triggered")

	def test_03_unit_job_work_sla_penalty_computation(self):
		challan_name = frappe.db.get_value("Job Work Challan", {}, "name")
		sla_on_time = frappe.get_doc({
			"doctype": "Job Work SLA",
			"job_work_challan": challan_name,
			"target_days": 5,
			"actual_days": 4,
			"penalty_per_day": 500.0
		}).insert()
		self.assertEqual(sla_on_time.delay_days, 0)
		self.assertEqual(sla_on_time.total_penalty_deduction, 0.0)

		sla_delayed = frappe.get_doc({
			"doctype": "Job Work SLA",
			"job_work_challan": challan_name,
			"target_days": 5,
			"actual_days": 8,
			"penalty_per_day": 500.0
		}).insert()
		self.assertEqual(sla_delayed.delay_days, 3)
		self.assertEqual(sla_delayed.total_penalty_deduction, 1500.0)

	def test_04_unit_job_work_damage_claim_validation(self):
		challan_name = frappe.db.get_value("Job Work Challan", {}, "name")
		claim_bad = frappe.get_doc({
			"doctype": "Job Work Damage Claim",
			"job_work_challan": challan_name,
			"vendor": "Apex Embroidery Hub",
			"damaged_panels": 0,
			"damage_type": "Print Misregistration",
			"claim_amount": 0.0
		})
		with self.assertRaises(frappe.ValidationError):
			claim_bad.insert()

		claim_good = frappe.get_doc({
			"doctype": "Job Work Damage Claim",
			"job_work_challan": challan_name,
			"vendor": "Apex Embroidery Hub",
			"damaged_panels": 12,
			"damage_type": "Embroidery Needle Cut",
			"claim_amount": 1020.0
		}).insert()
		claim_good.submit()
		self.assertEqual(claim_good.docstatus, 1)

	def test_05_unit_job_work_compliance_status(self):
		comp_bad = frappe.get_doc({
			"doctype": "Job Work Compliance",
			"vendor": f"Subcontractor-Bad-{self.rnd}",
			"factory_license_valid": 1,
			"esic_epf_compliant": 0, # Non compliant
			"fire_safety_cleared": 1,
			"child_labor_audit_passed": 1
		}).insert()
		self.assertEqual(comp_bad.compliance_status, "Non-Compliant - Blocked")

		comp_good = frappe.get_doc({
			"doctype": "Job Work Compliance",
			"vendor": f"Subcontractor-Good-{self.rnd}",
			"factory_license_valid": 1,
			"esic_epf_compliant": 1,
			"fire_safety_cleared": 1,
			"child_labor_audit_passed": 1
		}).insert()
		self.assertEqual(comp_good.compliance_status, "Compliant - Approved")

	def test_06_unit_floor_sync_conflict_queue(self):
		conflict = frappe.get_doc({
			"doctype": "Floor Sync Conflict Queue",
			"bundle_barcode": frappe.db.get_value("Cut Bundle", {}, "name"),
			"operator_id": frappe.db.get_value("Operator Skill Matrix", {}, "name"),
			"conflict_type": "Duplicate Scan",
			"raw_payload": '{"device": "PWA-SCAN-01", "timestamp": "2026-11-11T09:30:00Z"}'
		}).insert()
		self.assertEqual(conflict.resolution_status, "Pending Review")

	def test_07_unit_quality_claims_and_rework(self):
		style = frappe.db.get_value("Style Master", {}, "name")
		bqc = frappe.get_doc({
			"doctype": "Buyer Quality Claim",
			"buyer": "Global Fashion Brand US",
			"style": style,
			"defective_pieces": 50,
			"claim_value_usd": 425.0
		}).insert()
		self.assertEqual(bqc.status, "Open")

		rework = frappe.get_doc({
			"doctype": "Garment Rework Entry",
			"style": style,
			"rework_type": "Spot Cleaning (Oil/Stain)",
			"pieces_received": 20,
			"pieces_repaired": 18,
			"pieces_scrapped": 2,
			"status": "In Rework"
		}).insert()
		rework.submit()
		self.assertEqual(rework.docstatus, 1)

		# Excessive repair + scrap throws
		bad_rework = frappe.get_doc({
			"doctype": "Garment Rework Entry",
			"style": style,
			"rework_type": "Minor Stitch Repair",
			"pieces_received": 10,
			"pieces_repaired": 9,
			"pieces_scrapped": 5 # 14 > 10
		})
		with self.assertRaises(frappe.ValidationError):
			bad_rework.insert()

	def test_08_unit_certificate_master_and_compliance(self):
		# Valid from > Valid to throws
		cert_bad = frappe.get_doc({
			"doctype": "Certificate Master",
			"certificate_code": f"CERT-BAD-{self.rnd}",
			"certificate_type": "OEKO-TEX Standard 100",
			"issuing_agency": "TESTEX Zurich",
			"valid_from": "2026-12-31",
			"valid_to": "2026-01-01"
		})
		with self.assertRaises(frappe.ValidationError):
			cert_bad.insert()

		cert_ok = frappe.get_doc({
			"doctype": "Certificate Master",
			"certificate_code": f"CERT-OK-{self.rnd}",
			"certificate_type": "OEKO-TEX Standard 100",
			"issuing_agency": "TESTEX Zurich",
			"valid_from": "2026-01-01",
			"valid_to": "2027-01-01"
		}).insert()
		self.assertEqual(cert_ok.status, "Active")

		# Supplier Compliance Profile
		supp_profile = frappe.get_doc({
			"doctype": "Supplier Compliance Profile",
			"profile_code": f"SUPP-{self.rnd}",
			"supplier": "Coimbatore Spinning Mill",
			"supplier_tier": "Tier 3: Yarn Spinning Mill",
			"social_audit_cleared": 0,
			"child_labor_audit_passed": 1
		}).insert()
		self.assertEqual(supp_profile.clearance_status, "Quarantine - On Hold")

	def test_09_unit_export_document_checklist_blocks_gate_out(self):
		packing_list = frappe.db.get_value("Export Packing List", {}, "name")
		checklist_incomplete = frappe.get_doc({
			"doctype": "Export Document Checklist",
			"packing_list": packing_list,
			"commercial_invoice_verified": 1,
			"customs_shipping_bill_ready": 0, # Missing!
			"bill_of_lading_confirmed": 1,
			"certificate_of_origin_ready": 1
		}).insert()
		self.assertEqual(checklist_incomplete.gate_out_clearance, "Blocked - Docs Missing")
		with self.assertRaises(frappe.ValidationError):
			checklist_incomplete.submit()

		checklist_complete = frappe.get_doc({
			"doctype": "Export Document Checklist",
			"packing_list": packing_list,
			"commercial_invoice_verified": 1,
			"customs_shipping_bill_ready": 1,
			"bill_of_lading_confirmed": 1,
			"certificate_of_origin_ready": 1
		}).insert()
		self.assertEqual(checklist_complete.gate_out_clearance, "Cleared for Gate-Out")
		checklist_complete.submit()
		self.assertEqual(checklist_complete.docstatus, 1)

	def test_10_gravitas_zero_core_integrity(self):
		import subprocess
		for app in ["frappe", "erpnext"]:
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=f"/home/pavithran/frappe-bench/apps/{app}",
				capture_output=True,
				text=True
			)
			self.assertEqual(res.stdout.strip(), "", f"Core app {app} was modified! Zero-Core violated.")
