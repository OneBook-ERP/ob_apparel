# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_tech_pack_consumption


class TechPack(Document):
	def validate(self):
		self.validate_bom()
		self.validate_measurements()

	def validate_bom(self):
		if not self.bom_lines:
			frappe.throw(_("Tech Pack must contain at least one Bill of Materials (BOM) line."))

		has_cloth = False
		total_fabric = 0.0

		for line in self.bom_lines:
			cons = flt(line.consumption)
			if cons <= 0.0:
				frappe.throw(_("Consumption must be greater than zero for {0}.").format(line.item_code or line.item_type))

			wastage = flt(line.wastage_pct)
			gross = calculate_tech_pack_consumption(cons, wastage)
			line.gross_consumption = gross

			if (line.item_type or "").strip().lower() in ("fabric", "cloth", "shell fabric", "main fabric"):
				has_cloth = True
				total_fabric += gross

		if not has_cloth:
			frappe.throw(_("Must add at least one cloth item before saving Tech Pack."))

		self.total_fabric_required = round(total_fabric, 4)

	def validate_measurements(self):
		for row in (self.measurement_specs or []):
			if flt(row.target_dimension_cm) <= 0.0:
				frappe.throw(_("Measurement numbers must be greater than zero for {0} ({1}).").format(
					row.point_of_measure or "Point of Measure", row.size or ""
				))
			if not row.tolerance_plus_minus_cm or flt(row.tolerance_plus_minus_cm) <= 0.0:
				row.tolerance_plus_minus_cm = 0.5

	@frappe.whitelist()
	def load_sizes_from_style(self):
		"""Loads size scale sizes automatically into the measurement table."""
		if not self.style:
			frappe.throw(_("Please select a Style first."))

		size_scale = frappe.db.get_value("Style Master", self.style, "size_scale")
		if not size_scale:
			frappe.throw(_("No Size Scale associated with Style {0}.").format(self.style))

		# Get sizes from Size Scale
		scale_doc = frappe.get_doc("Size Scale", size_scale)
		size_names = []
		if scale_doc.size_scale_items:
			size_names = [r.size_name for r in scale_doc.size_scale_items if r.size_name]
		elif scale_doc.sizes:
			size_names = [s.strip() for s in scale_doc.sizes.splitlines() if s.strip()]

		if not size_names:
			frappe.throw(_("Size Scale {0} contains no sizes.").format(size_scale))

		standard_poms = [
			("POM-CHEST", "Chest Width", 52.0),
			("POM-LEN", "Body Length", 72.0),
			("POM-SLV", "Sleeve Length", 22.0)
		]

		existing_keys = {(r.point_of_measure, r.size) for r in self.measurement_specs or []}

		for pom_code, pom_name, base_target in standard_poms:
			for idx, sz in enumerate(size_names):
				if (pom_name, sz) not in existing_keys:
					# Grade target by +2 cm per size step
					target = base_target + (idx * 2.0)
					self.append("measurement_specs", {
						"pom_code": pom_code,
						"point_of_measure": pom_name,
						"size": sz,
						"target_dimension_cm": target,
						"tolerance_plus_minus_cm": 0.5
					})

		return len(self.measurement_specs)

	def on_submit(self):
		self.status = "Approved"
