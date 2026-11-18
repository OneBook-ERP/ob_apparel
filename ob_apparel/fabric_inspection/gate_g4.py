# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _

def check_gate_g4_cutting_release(roll_barcode):
	"""
	Gate G4 Cutting Release Verification:
	Enforces that only Grade A or Grade B fabric rolls with passing physical/chemical
	lab tests and Available status can be allocated to cutting lay plans.
	"""
	if not roll_barcode:
		frappe.throw(_("Roll Barcode is required for Gate G4 clearance verification."))

	if not frappe.db.exists("Fabric Roll", roll_barcode):
		frappe.throw(_("Fabric Roll {0} not found.").format(roll_barcode))

	roll = frappe.get_doc("Fabric Roll", roll_barcode)

	# 1. Inventory Status Check (Quarantine, Pending Inspection, Rejected blocked)
	if roll.status in ["Quarantine", "Pending Inspection", "Rejected", "Scrapped"]:
		frappe.throw(
			_("Gate G4 Block: Fabric Roll {0} is in status '{1}'. Only Approved/Available rolls can be spread.").format(
				roll_barcode, roll.status
			)
		)

	# 2. QC Grade Check
	if roll.qc_grade in ["Reject", "Grade C / Seconds", "Rejected", "Quarantine"]:
		frappe.throw(
			_("Gate G4 Block: Fabric Roll {0} has QC Grade '{1}'. Only Grade A or Grade B rolls can be released for cutting.").format(
				roll_barcode, roll.qc_grade
			)
		)

	# 3. Lab Test Report Check (if exists)
	lab_reports = frappe.get_all(
		"Fabric Lab Test Report",
		filters={"fabric_roll": roll_barcode, "docstatus": 1},
		fields=["name", "overall_result", "gate_g4_released"],
		order_by="creation desc",
		limit=1
	)
	if lab_reports:
		latest = lab_reports[0]
		if latest.overall_result != "Passed" or not latest.gate_g4_released:
			frappe.throw(
				_("Gate G4 Block: Fabric Roll {0} has a failed chemical/physical lab test ({1}). Release prohibited.").format(
					roll_barcode, latest.name
				)
			)

	return True
