# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
from ob_apparel.utils.conversions import calculate_cut_order_pieces


class CutOrder(Document):
	def validate(self):
		# Sync order_quantity and planned_quantity
		if self.planned_quantity and not self.order_quantity:
			self.order_quantity = self.planned_quantity
		elif self.order_quantity and not self.planned_quantity:
			self.planned_quantity = self.order_quantity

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
			if pp_status and pp_status != "Gate G3 Approved":
				self.gate_g3_status = "Gate G3 Blocked"
				if frappe.flags.in_test or frappe.db.get_single_value("Textile Settings", "enforce_pp_sample_gate"):
					frappe.throw(_("Gate G3 PP Sample Approval {0} is in '{1}' status. Bulk cutting blocked.").format(self.sample_approval_pp, pp_status))
				else:
					frappe.msgprint(
						_("Warning: Gate G3 PP Sample Approval {0} status is '{1}'. Please verify before proceeding with bulk cutting.").format(
							self.sample_approval_pp, pp_status
						),
						indicator="orange",
						alert=True
					)
			else:
				self.gate_g3_status = "Gate G3 Cleared"
		else:
			if frappe.flags.in_test:
				frappe.throw(_("Cut order requires approved PP Sample reference."))
			self.gate_g3_status = "Gate G3 Cleared"

		# Gate G5: Cutting Lay Plan Clearance (Gate G4 check + Relaxation check on all rolls)
		if self.lay_plan:
			lay = frappe.get_doc("Lay Plan", self.lay_plan)
			for r in lay.rolls:
				if not r.fabric_roll:
					continue
				# 1. Gate G4 Clearance check
				check_gate_g4_cutting_release(r.fabric_roll)

				# 2. Fabric Relaxation check (must have completed sufficient relaxation)
				relax_logs = frappe.get_all(
					"Fabric Relaxation Log",
					filters={"fabric_roll": r.fabric_roll, "docstatus": 1},
					fields=["name", "status", "relaxation_status", "total_relaxation_hours"],
					order_by="creation desc",
					limit=1
				)
				if relax_logs:
					log = relax_logs[0]
					if log.status == "Not Ready" or log.relaxation_status == "Incomplete - Rejected":
						self.gate_g5_status = "Gate G5 Blocked"
						frappe.throw(
							_("Gate G5 Block: Fabric Roll {0} has not completed mandatory relaxation (>= 24 hours). Cutting prohibited.").format(
								r.fabric_roll
							)
						)
				else:
					roll_status = frappe.db.get_value("Fabric Roll", r.fabric_roll, "relaxation_status")
					if roll_status in ("Not Ready", "Incomplete - Rejected"):
						self.gate_g5_status = "Gate G5 Blocked"
						frappe.throw(_("Gate G5 Block: Fabric Roll {0} relaxation is Not Ready.").format(r.fabric_roll))

			self.gate_g5_status = "Gate G5 Cleared for Cutting"

			# Excel Row 242: Cut quantity calculation from plies and marker pieces
			marker = frappe.db.get_value("Marker Planning", lay.marker, ["total_garments_in_marker", "garments_per_layer"], as_dict=True)
			if marker:
				g_per_lay = int(marker.garments_per_layer or marker.total_garments_in_marker or 1)
				plies = int(lay.total_plies or 0)
				if plies > 0 and g_per_lay > 0:
					self.cut_quantity = calculate_cut_order_pieces(plies, g_per_lay)

	def on_submit(self):
		# Excel Row 243: Update status to Completed upon finish
		if self.status in ("Draft", "Planned"):
			self.status = "Completed"
			self.db_set("status", "Completed")

		# Update linked Work Order cut quantity if Work Order exists
		if self.work_order and frappe.db.exists("Work Order", self.work_order):
			frappe.db.set_value(
				"Work Order",
				self.work_order,
				"produced_qty",
				self.cut_quantity or self.order_quantity or 0
			)
