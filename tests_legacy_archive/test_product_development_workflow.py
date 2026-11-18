import unittest
import frappe
from frappe.utils import today, add_days

class TestProductDevelopmentWorkflow(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6)

	def _get_or_create_style(self):
		scale_code = f"SCALE-PD-{self.rnd}"
		if not frappe.db.exists("Size Scale", scale_code):
			frappe.get_doc({
				"doctype": "Size Scale",
				"scale_code": scale_code,
				"scale_name": "Standard Scale",
				"scale_type": "Alpha",
				"sizes": "S\nM\nL\nXL"
			}).insert()

		style_code = f"STY-PD-{self.rnd}"
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": style_code,
			"style_name": f"Polo Tee {self.rnd}",
			"buyer": "Marks & Spencer UK",
			"size_scale": scale_code,
			"target_smv": 15.0
		}).insert()
		return style

	def test_01_unit_customer_inquiry_validation(self):
		# Non-positive quantity throws
		bad_inq = frappe.get_doc({
			"doctype": "Customer Inquiry",
			"buyer": "Next UK Retail",
			"inquiry_date": today(),
			"target_delivery_date": add_days(today(), 45),
			"garment_type": "Polo Shirt",
			"expected_quantity": 0,
			"required_fabric": "100% Cotton Pique 220 GSM"
		})
		with self.assertRaises(frappe.ValidationError):
			bad_inq.insert()

		# Target delivery date before inquiry date throws
		bad_date_inq = frappe.get_doc({
			"doctype": "Customer Inquiry",
			"buyer": "Next UK Retail",
			"inquiry_date": today(),
			"target_delivery_date": add_days(today(), -5),
			"garment_type": "Polo Shirt",
			"expected_quantity": 5000,
			"required_fabric": "100% Cotton Pique 220 GSM"
		})
		with self.assertRaises(frappe.ValidationError):
			bad_date_inq.insert()

		# Valid inquiry
		good_inq = frappe.get_doc({
			"doctype": "Customer Inquiry",
			"buyer": "Next UK Retail",
			"inquiry_date": today(),
			"target_delivery_date": add_days(today(), 60),
			"garment_type": "Polo Shirt",
			"expected_quantity": 5000,
			"target_price_usd": 7.50,
			"required_fabric": "100% Cotton Pique 220 GSM",
			"requested_sizes": "S, M, L, XL",
			"requested_colors": "Navy, Olive, Off-White"
		}).insert()
		self.assertEqual(good_inq.status, "Open")
		self.assertEqual(good_inq.expected_quantity, 5000)

	def test_02_unit_sample_request_revision_tracking(self):
		style = self._get_or_create_style()

		# Revision 1 (Initial Sample Request)
		sreq_v1 = frappe.get_doc({
			"doctype": "Sample Request",
			"style": style.name,
			"sample_type": "Fit Sample",
			"sample_version": 1,
			"size": "M",
			"target_date": add_days(today(), 10),
			"status": "In Development"
		}).insert()
		sreq_v1.submit()
		self.assertEqual(sreq_v1.sample_version, 1)

		# Buyer rejects or requests changes -> Create Revision 2 linked to v1
		sreq_v2 = frappe.get_doc({
			"doctype": "Sample Request",
			"style": style.name,
			"sample_type": "Fit Sample",
			"sample_version": 2,
			"previous_sample_request": sreq_v1.name,
			"revision_notes": "Chest width reduced by 1.5 cm as per buyer fit comment",
			"size": "M",
			"target_date": add_days(today(), 7),
			"status": "Requested"
		}).insert()
		sreq_v2.submit()

		# Both revision records must coexist without deletion
		self.assertTrue(frappe.db.exists("Sample Request", sreq_v1.name))
		self.assertTrue(frappe.db.exists("Sample Request", sreq_v2.name))
		self.assertEqual(sreq_v2.previous_sample_request, sreq_v1.name)
		self.assertEqual(sreq_v2.sample_version, 2)

	def test_03_unit_sample_approval_rejection_flags_revision(self):
		style = self._get_or_create_style()

		sreq = frappe.get_doc({
			"doctype": "Sample Request",
			"style": style.name,
			"sample_type": "Proto Sample",
			"sample_version": 1,
			"size": "M",
			"target_date": add_days(today(), 10)
		}).insert()
		sreq.submit()

		# Sample rejected by buyer
		sapr_rejected = frappe.get_doc({
			"doctype": "Sample Approval",
			"sample_request": sreq.name,
			"style": style.name,
			"sample_type": "Proto Sample",
			"sample_version": 1,
			"evaluation_date": today(),
			"evaluator": "Buyer QA Team",
			"fit_decision": "Rejected - Resubmit",
			"comments": "Collar width disproportionate. Need resubmission."
		}).insert()
		self.assertEqual(sapr_rejected.revised_sample_required, 1)
		sapr_rejected.submit()

		# Linked Sample Request status updated to Revision Required
		sreq_status = frappe.db.get_value("Sample Request", sreq.name, "status")
		self.assertEqual(sreq_status, "Revision Required")

	def test_04_unit_production_handover_blocks_without_buyer_approval(self):
		style = self._get_or_create_style()

		# Create Tech Pack
		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"style": style.name,
			"revision_no": 1,
			"stitch_spi": 12,
			"seam_type": "Overlock + Single Needle Lockstitch",
			"bom_lines": [
				{"item_type": "Fabric", "item_code": "FAB-SJ-160-30S", "consumption": 1.25, "uom": "Meter"}
			]
		}).insert()
		tp.submit()

		# Create unapproved PP sample
		sreq = frappe.get_doc({
			"doctype": "Sample Request",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"size": "M",
			"target_date": add_days(today(), 5)
		}).insert()
		sreq.submit()

		sapr_unapproved = frappe.get_doc({
			"doctype": "Sample Approval",
			"sample_request": sreq.name,
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": today(),
			"evaluator": "Buyer QA",
			"fit_decision": "Rejected - Resubmit"
		}).insert()
		sapr_unapproved.submit()

		# Handover must be blocked
		handover_bad = frappe.get_doc({
			"doctype": "Production Handover",
			"style": style.name,
			"approved_tech_pack": tp.name,
			"approved_sample": sapr_unapproved.name,
			"order_quantity": 3000,
			"delivery_date": add_days(today(), 40)
		})
		with self.assertRaises(frappe.ValidationError):
			handover_bad.insert()

		# Now create an approved PP sample (Gate G3 Approved)
		sreq_pp = frappe.get_doc({
			"doctype": "Sample Request",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"size": "M",
			"target_date": add_days(today(), 5)
		}).insert()
		sreq_pp.submit()

		sapr_approved = frappe.get_doc({
			"doctype": "Sample Approval",
			"sample_request": sreq_pp.name,
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": today(),
			"evaluator": "Buyer Lead Merchandiser",
			"fit_decision": "Approved",
			"comments": "Fit approved. Cleared for bulk."
		}).insert()
		sapr_approved.submit()
		self.assertEqual(sapr_approved.gate_g3_status, "Gate G3 Approved")

		# Handover succeeds
		handover_good = frappe.get_doc({
			"doctype": "Production Handover",
			"style": style.name,
			"approved_tech_pack": tp.name,
			"approved_sample": sapr_approved.name,
			"buyer_po": f"PO-BUYER-{self.rnd}",
			"order_quantity": 3000,
			"delivery_date": add_days(today(), 40)
		}).insert()
		handover_good.submit()
		self.assertEqual(handover_good.status, "Handed Over to Factory")
		self.assertEqual(handover_good.stitch_spi, 12)
		self.assertEqual(handover_good.seam_type, "4-Thread Overlock / Flatlock")

	def test_05_gravitas_zero_core_integrity(self):
		import subprocess
		for app in ["frappe", "erpnext"]:
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=f"/home/pavithran/frappe-bench/apps/{app}",
				capture_output=True,
				text=True
			)
			self.assertEqual(res.stdout.strip(), "", f"Core app {app} was modified! Zero-Core violated.")
