# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class SizeScale(Document):
	def validate(self):
		self.validate_and_sync_sizes()

	def validate_and_sync_sizes(self):
		# Sync from text if child table empty
		if (not self.size_scale_items) and self.sizes:
			lines = [s.strip() for s in self.sizes.splitlines() if s.strip()]
			chosen_main = self.main_size.strip() if self.main_size else None
			if not chosen_main:
				if "M" in lines:
					chosen_main = "M"
				elif lines:
					chosen_main = lines[len(lines) // 2]
				self.main_size = chosen_main

			for sz in lines:
				is_main = 1 if (chosen_main and chosen_main == sz) else 0
				self.append("size_scale_items", {
					"size_name": sz,
					"is_main_size": is_main,
					"ratio": 1.0
				})

		if not self.size_scale_items and not self.sizes:
			frappe.throw(_("Size Scale must specify at least one size."))

		seen_sizes = set()
		main_size_found = False

		if self.size_scale_items:
			for row in self.size_scale_items:
				sz = (row.size_name or "").strip()
				if not sz:
					continue
				if sz.upper() in seen_sizes:
					frappe.throw(_("Duplicate size '{0}' detected. System blocks duplicate sizes in Size Scale.").format(sz))
				seen_sizes.add(sz.upper())

				if row.is_main_size:
					main_size_found = True
					if not self.main_size:
						self.main_size = sz

			# If main_size field was set directly and matches a row
			if not main_size_found and self.main_size:
				for row in self.size_scale_items:
					if row.size_name.strip() == self.main_size.strip():
						row.is_main_size = 1
						main_size_found = True
						break

			if not main_size_found:
				frappe.throw(_("Must pick one main size (e.g. Medium) in Size Scale."))

			# Sync back to sizes text
			self.sizes = "\n".join([r.size_name.strip() for r in self.size_scale_items if r.size_name])
		elif self.sizes:
			lines = [s.strip() for s in self.sizes.splitlines() if s.strip()]
			for sz in lines:
				if sz.upper() in seen_sizes:
					frappe.throw(_("Duplicate size '{0}' detected. System blocks duplicate sizes in Size Scale.").format(sz))
				seen_sizes.add(sz.upper())
			if not self.main_size:
				frappe.throw(_("Must pick one main size (e.g. Medium) in Size Scale."))
			elif self.main_size not in lines:
				frappe.throw(_("Main size '{0}' must be present in the size list.").format(self.main_size))
