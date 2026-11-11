# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release

class CutOrder(Document):
	def validate(self):
		# Auto-populate from Production Handover if linked
		if self.production_handover and frappe.db.exists("Production Handover", self.production_handover):
			handover = frappe.get_doc("Production Handover", self.production_handover)
			if not self.sample_approval_pp:
				self.sample_approval_pp = handover.approved_sample
			if not self.style:
				self.style = handover.style

		# Gate G3: Pre-Production (PP) Sample Approval Check
		if self.sample_approval_pp:
			pp_status = frappe.db.get_value("Sample Approval", self.sample_approval_pp, "gate_g3_status")
			if pp_status != "Gate G3 Approved":
				self.gate_g3_status = "Gate G3 Blocked"
				frappe.throw(
					_("Gate G3 Block: Cut Order cannot proceed because PP Sample Approval {0} status is '{1}'. Only 'Gate G3 Approved' is permitted.").format(
						self.sample_approval_pp, pp_status
					)
				)
			self.gate_g3_status = "Gate G3 Cleared"
		else:
			self.gate_g3_status = "Gate G3 Blocked"
			frappe.throw(_("Gate G3 Block: Cut Order requires an approved Pre-Production (PP) Sample reference."))

		# Gate G5: Cutting Lay Plan Clearance (Gate G4 check + Relaxation check on all rolls)
		if self.lay_plan:
			lay = frappe.get_doc("Lay Plan", self.lay_plan)
			for r in lay.rolls:
				# 1. Gate G4 Clearance check
				check_gate_g4_cutting_release(r.fabric_roll)

				# 2. Fabric Relaxation check (must have completed sufficient relaxation)
				relax_logs = frappe.get_all(
					"Fabric Relaxation Log",
					filters={"fabric_roll": r.fabric_roll, "docstatus": 1},
					fields=["name", "relaxation_status", "total_relaxation_hours"],
					order_by="creation desc",
					limit=1
				)
				if not relax_logs or relax_logs[0].relaxation_status != "Completed - Sufficient":
					self.gate_g5_status = "Gate G5 Blocked"
					frappe.throw(
						_("Gate G5 Block: Fabric Roll {0} has not completed mandatory relaxation (>= 24 hours). Cutting prohibited.").format(
							r.fabric_roll
						)
					)
			self.gate_g5_status = "Gate G5 Cleared for Cutting"

			# Cut quantity calculation
			marker = frappe.db.get_value("Marker Planning", lay.marker, ["total_garments_in_marker"], as_dict=True)
			if marker:
				self.cut_quantity = int(lay.total_plies or 0) * int(marker.total_garments_in_marker or 1)

	def on_submit(self):
		self.status = "Planned"
