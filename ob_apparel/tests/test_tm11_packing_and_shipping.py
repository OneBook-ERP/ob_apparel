# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate
from ob_apparel.utils.conversions import (
	validate_packing_carton_quality_gate,
	validate_packing_carton_stock_balance,
	calculate_shipment_carton_totals,
	validate_export_compliance_readiness,
)

class TestTM11PackingAndShipping(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		cls.setup_base_records()

	@classmethod
	def setup_base_records(cls):
		# Setup Customer
		if not frappe.db.exists("Customer", "Export Test Buyer"):
			cust = frappe.get_doc({
				"doctype": "Customer",
				"customer_name": "Export Test Buyer",
				"customer_group": "Commercial",
				"territory": "All Territories"
			})
			cust.insert(ignore_permissions=True)

		# Setup Size Scale
		if not frappe.db.exists("Size Scale", "EXPORT-SCALE"):
			scale = frappe.get_doc({
				"doctype": "Size Scale",
				"scale_code": "EXPORT-SCALE",
				"scale_name": "EXPORT-SCALE",
				"scale_type": "Alpha",
				"main_size": "M",
				"sizes": "S\nM\nL\nXL"
			})
			scale.insert(ignore_permissions=True)

		# Setup Style Master
		if not frappe.db.exists("Style Master", "STYLE-EXP-01"):
			style = frappe.get_doc({
				"doctype": "Style Master",
				"style_code": "STYLE-EXP-01",
				"style_name": "Export Polo Tee",
				"customer": "Export Test Buyer",
				"size_scale": "EXPORT-SCALE",
				"garment_category": "T-Shirt / Polo",
				"target_smv": 14.5
			})
			style.insert(ignore_permissions=True)

	def test_01_pure_math_quality_gate(self):
		"""Excel Row 189: System strictly prevents packing of Hold or Reject garments"""
		self.assertTrue(validate_packing_carton_quality_gate("QC Passed"))
		self.assertTrue(validate_packing_carton_quality_gate("Passed"))

		with self.assertRaises(frappe.ValidationError):
			validate_packing_carton_quality_gate("QC Hold")

		with self.assertRaises(frappe.ValidationError):
			validate_packing_carton_quality_gate("QC Reject")

		with self.assertRaises(frappe.ValidationError):
			validate_packing_carton_quality_gate("Quarantine Hold")

	def test_02_pure_math_stock_balance(self):
		"""Excel Row 190: Carton piece quantity cannot exceed available passed stock"""
		# Valid stock balance
		res = validate_packing_carton_stock_balance(pieces_per_carton=50, available_passed_qty=100)
		self.assertEqual(res["remaining_passed_stock"], 50)
		self.assertTrue(res["is_valid"])

		# Exceeding available stock throws error
		with self.assertRaises(frappe.ValidationError):
			validate_packing_carton_stock_balance(pieces_per_carton=120, available_passed_qty=100)

		# Zero pieces throws error
		with self.assertRaises(frappe.ValidationError):
			validate_packing_carton_stock_balance(pieces_per_carton=0, available_passed_qty=100)

	def test_03_pure_math_shipment_totals(self):
		"""Excel Row 194: Calculate total cartons and total shipment pieces"""
		cartons = [
			{"pieces": 50},
			{"pieces": 40},
			{"pieces": 60}
		]
		totals = calculate_shipment_carton_totals(cartons)
		self.assertEqual(totals["total_cartons"], 3)
		self.assertEqual(totals["total_quantity_pieces"], 150)

	def test_04_pure_math_compliance_gate(self):
		"""Excel Row 195, 196: Compliance gate blocking readiness if mandatory documents are missing"""
		# All ready -> compliant
		ready = validate_export_compliance_readiness(
			commercial_invoice_ready=True,
			packing_list_ready=True,
			certificate_of_origin_ready=True,
			bill_of_lading_ready=True
		)
		self.assertTrue(ready["is_compliant"])
		self.assertEqual(ready["readiness_status"], "Ready for Export")

		# Missing Commercial Invoice and Bill of Lading
		missing = validate_export_compliance_readiness(
			commercial_invoice_ready=False,
			packing_list_ready=True,
			certificate_of_origin_ready=True,
			bill_of_lading_ready=False
		)
		self.assertFalse(missing["is_compliant"])
		self.assertIn("Commercial Invoice", missing["missing_documents"])
		self.assertIn("Bill of Lading", missing["missing_documents"])

	def test_05_packing_carton_quality_gate_blocked(self):
		"""Excel Row 189: System blocks packing if selected lot is in Hold or Reject status"""
		# Create a rejected bundle
		bundle_rej = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": f"BNDL-EXP-REJ-{frappe.generate_hash(length=6)}",
			"bundle_sequence": 1,
			"style": "STYLE-EXP-01",
			"size": "M",
			"ply_start": 1,
			"ply_end": 50,
			"quantity": 50,
			"status": "QC Reject"
		})
		bundle_rej.insert(ignore_permissions=True)

		carton = frappe.get_doc({
			"doctype": "Packing Carton",
			"carton_number": "CTN-REJ-01",
			"style": "STYLE-EXP-01",
			"cut_bundle": bundle_rej.name,
			"qc_status": "QC Reject",
			"pieces_per_carton": 50
		})
		with self.assertRaises(frappe.ValidationError):
			carton.insert(ignore_permissions=True)

	def test_06_packing_carton_closure_lifecycle(self):
		"""Excel Row 190, 191: Packing passed garments, verifying stock, and locking on closure"""
		carton = frappe.get_doc({
			"doctype": "Packing Carton",
			"carton_number": f"CTN-OK-{frappe.generate_hash(length=4)}",
			"style": "STYLE-EXP-01",
			"color": "Navy",
			"size": "M",
			"qc_status": "QC Passed",
			"pieces_per_carton": 48,
			"available_passed_qty": 50,
			"gross_weight_kg": 12.5,
			"net_weight_kg": 11.8
		})
		carton.insert(ignore_permissions=True)
		self.assertEqual(carton.status, "Open")
		self.assertTrue(bool(carton.carton_barcode))

		# Submit locks carton
		carton.submit()
		self.assertEqual(carton.docstatus, 1)
		self.assertEqual(carton.status, "Closed")
		self.assertTrue(bool(carton.packed_by))

	def test_07_export_shipment_and_compliance_gate(self):
		"""Excel Row 193-196: Linking cartons, calculating totals, and compliance gate"""
		# Create closed carton
		carton1 = frappe.get_doc({
			"doctype": "Packing Carton",
			"carton_number": f"CTN-EXP-A-{frappe.generate_hash(length=4)}",
			"style": "STYLE-EXP-01",
			"color": "Navy",
			"size": "M",
			"qc_status": "QC Passed",
			"pieces_per_carton": 50,
			"available_passed_qty": 50,
			"gross_weight_kg": 12.0
		}).insert(ignore_permissions=True)
		carton1.submit()

		carton2 = frappe.get_doc({
			"doctype": "Packing Carton",
			"carton_number": f"CTN-EXP-B-{frappe.generate_hash(length=4)}",
			"style": "STYLE-EXP-01",
			"color": "Navy",
			"size": "L",
			"qc_status": "QC Passed",
			"pieces_per_carton": 50,
			"available_passed_qty": 50,
			"gross_weight_kg": 12.5
		}).insert(ignore_permissions=True)
		carton2.submit()

		shipment = frappe.get_doc({
			"doctype": "Export Shipment",
			"container_number": "MSKU-881920-4",
			"seal_number": "SL-99120",
			"customer": "Export Test Buyer",
			"destination_country": "United States",
			"status": "Draft",
			"cartons": [
				{
					"carton": carton1.name,
					"carton_number": carton1.carton_number,
					"style": carton1.style,
					"pieces": carton1.pieces_per_carton,
					"gross_weight_kg": carton1.gross_weight_kg
				},
				{
					"carton": carton2.name,
					"carton_number": carton2.carton_number,
					"style": carton2.style,
					"pieces": carton2.pieces_per_carton,
					"gross_weight_kg": carton2.gross_weight_kg
				}
			]
		})
		shipment.insert(ignore_permissions=True)

		# Check totals calculated automatically
		self.assertEqual(shipment.total_cartons, 2)
		self.assertEqual(shipment.total_shipment_pieces, 100)
		self.assertEqual(shipment.total_gross_weight_kg, 24.5)
		self.assertEqual(shipment.compliance_status, "Pending Documents")

		# Compliance Gate: Trying to set status to 'Ready' without documents throws error
		shipment.status = "Ready"
		with self.assertRaises(frappe.ValidationError):
			shipment.save(ignore_permissions=True)

		# Reload and verify all 4 documents
		shipment.reload()
		shipment.commercial_invoice_ready = 1
		shipment.commercial_invoice_number = "INV-EXP-2026-001"
		shipment.packing_list_ready = 1
		shipment.certificate_of_origin_ready = 1
		shipment.bill_of_lading_ready = 1
		shipment.status = "Ready"
		shipment.save(ignore_permissions=True)
		self.assertEqual(shipment.compliance_status, "Ready for Export")

		# Submit shipment
		shipment.submit()
		self.assertEqual(shipment.docstatus, 1)

		# Verify cartons updated to 'Passed for Export'
		carton1.reload()
		self.assertEqual(carton1.status, "Passed for Export")
		self.assertEqual(carton1.export_shipment, shipment.name)
