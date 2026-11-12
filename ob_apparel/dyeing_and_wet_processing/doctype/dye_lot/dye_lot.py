# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt, today

class DyeLot(Document):
	def validate(self):
		# Sync total_fabric_weight_kg and input_qty bidirectionally
		if flt(self.input_qty) > 0 and flt(self.total_fabric_weight_kg) <= 0:
			self.total_fabric_weight_kg = flt(self.input_qty)
		elif flt(self.total_fabric_weight_kg) > 0 and flt(self.input_qty) <= 0:
			self.input_qty = flt(self.total_fabric_weight_kg)
		elif flt(self.input_qty) > 0 and flt(self.total_fabric_weight_kg) > 0 and self.input_qty != self.total_fabric_weight_kg:
			self.total_fabric_weight_kg = flt(self.input_qty)

		if flt(self.total_fabric_weight_kg) <= 0:
			frappe.throw("Total Fabric / Batch Weight must be greater than zero kg.")

		# Gate G2 Clearance Enforcement
		if self.lab_dip:
			dip = frappe.get_doc("Lab Dip", self.lab_dip)
			if flt(dip.delta_e) > 0.8 or dip.approval_status != "Approved":
				frappe.throw(
					f"Gate G2 Block: Dye Lot cannot be scheduled without an approved Lab Dip with dE <= 0.80 "
					f"(Current dE: {dip.delta_e:.3f}, Status: {dip.approval_status})."
				)

		lr = flt(self.liquor_ratio_numeric) or 8.0
		self.total_liquor_litres = flt(self.total_fabric_weight_kg) * lr

		# Calculate dispensing totals from recipe items and sync chemical table
		if self.recipe:
			recipe_doc = frappe.get_doc("Dyeing Recipe", self.recipe)
			dye_mass = 0.0
			aux_mass = 0.0

			populate_chemicals = len(self.get("chemicals") or []) == 0

			for item in recipe_doc.get("items", []):
				val = flt(item.concentration_value)
				if item.concentration_type == "% owf":
					mass = (val / 100.0) * flt(self.total_fabric_weight_kg)
				else:  # g/l
					mass = (val * self.total_liquor_litres) / 1000.0

				if item.ingredient_category == "Dyestuff":
					dye_mass += mass
				else:
					aux_mass += mass

				if populate_chemicals:
					self.append("chemicals", {
						"item_code": item.item_code,
						"item_name": getattr(item, "item_name", None),
						"ingredient_category": item.ingredient_category,
						"required_qty": flt(mass, 4),
						"consumed_qty": flt(mass, 4),
						"uom": "Kg",
						"warehouse": self.source_warehouse
					})

			self.total_dyestuff_kg = flt(dye_mass, 4)
			self.total_auxiliaries_kg = flt(aux_mass, 4)

		# Calculate process loss and variance
		if flt(self.input_qty) > 0 and flt(self.output_qty) > 0:
			loss = flt(self.input_qty) - flt(self.output_qty) - flt(self.recoverable_waste_kg)
			self.process_loss_kg = max(0.0, round(loss, 3))
		elif flt(self.input_qty) > 0 and not flt(self.output_qty):
			# Default output_qty to input_qty if not yet recorded
			self.output_qty = flt(self.input_qty)
			self.process_loss_kg = 0.0

	def on_submit(self):
		# Trigger Stock Entry if input item and warehouse are specified
		if self.input_item and self.source_warehouse:
			from ob_apparel.stock_utils import create_stock_entry

			stock_items = []

			# 1. Input material consumption
			stock_items.append({
				"item_code": self.input_item,
				"qty": flt(self.input_qty),
				"s_warehouse": self.source_warehouse,
				"batch_no": self.input_lot or None,
			})

			# 2. Chemical items consumption (Only if company supplies chemicals)
			if self.chemicals_supplied_by != "Subcontractor":
				for chem in self.get("chemicals") or []:
					c_qty = flt(chem.consumed_qty)
					if c_qty > 0 and chem.item_code:
						stock_items.append({
							"item_code": chem.item_code,
							"qty": c_qty,
							"s_warehouse": chem.warehouse or self.source_warehouse,
							"batch_no": chem.batch_no or None,
						})

			# 3. Output dyed material receipt into target warehouse
			if self.output_item and self.target_warehouse:
				out_qty = flt(self.output_qty) or flt(self.input_qty)
				stock_items.append({
					"item_code": self.output_item,
					"qty": out_qty,
					"t_warehouse": self.target_warehouse,
					"batch_no": self.output_lot or None,
				})

			# 4. Recoverable waste receipt (if any)
			if flt(self.recoverable_waste_kg) > 0 and self.waste_warehouse:
				waste_item = self.output_item or self.input_item
				stock_items.append({
					"item_code": waste_item,
					"qty": flt(self.recoverable_waste_kg),
					"t_warehouse": self.waste_warehouse,
				})

			se = create_stock_entry(
				stock_entry_type="Manufacture",
				items=stock_items,
				posting_date=today(),
				remarks=f"Dyeing Stock Transformation [{self.dyeing_stage}] - Dye Lot {self.name}",
			)
			if se:
				self.db_set("stock_entry", se.name)

		# Stage-specific output lot status updates
		if self.dyeing_stage == "Fibre" and self.output_lot:
			if frappe.db.exists("Fibre Lot", self.output_lot):
				frappe.db.set_value("Fibre Lot", self.output_lot, "status", "Released")
		elif self.dyeing_stage == "Yarn" and self.output_lot:
			if frappe.db.exists("Yarn Lot", self.output_lot):
				frappe.db.set_value("Yarn Lot", self.output_lot, "status", "Released")
		elif self.dyeing_stage == "Fabric" and self.output_lot:
			if frappe.db.exists("Fabric Roll", self.output_lot):
				frappe.db.set_value("Fabric Roll", self.output_lot, "shade_code", self.target_shade)

		# Auto-complete status if ready
		if self.status == "Planned":
			self.db_set("status", "In Process")

	def on_cancel(self):
		if self.stock_entry:
			from ob_apparel.stock_utils import cancel_stock_entry
			cancel_stock_entry(self.stock_entry)
			self.db_set("stock_entry", None)
		self.db_set("status", "Cancelled")
