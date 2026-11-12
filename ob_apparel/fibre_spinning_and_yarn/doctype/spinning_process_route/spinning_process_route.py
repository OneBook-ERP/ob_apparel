# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

class SpinningProcessRoute(Document):
	def validate(self):
		if self.route_nature == "Primary Fibre Extrusion & Staple Production":
			ext_stages = [
				self.polymer_melting, self.dope_color_dosing, self.spinneret_extrusion,
				self.quench_coagulation, self.draw_stretching, self.crimping_thermofix,
				self.staple_cutting, self.fibre_baling
			]
			if not any(ext_stages):
				frappe.throw(_("At least one primary extrusion process stage must be enabled for fibre production."))
		else:
			stages = [
				self.blowroom, self.carding, self.drawing_1, self.combing,
				self.drawing_2, self.simplex_roving, self.ring_spinning,
				self.winding_auto_coner, self.tfo_doubling, self.conditioning_ycp, self.packing
			]
			if not any(stages):
				frappe.throw(_("At least one spinning process stage must be enabled."))
