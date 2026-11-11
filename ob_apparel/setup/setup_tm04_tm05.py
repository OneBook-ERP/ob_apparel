# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe

def setup_phase_2_masters():
	"""Seeds default Fabric Defects and ASTM 4-Point Inspection Rule."""
	seed_defects()
	seed_default_inspection_rule()

def seed_defects():
	defects = [
		{"defect_code": "HOLE", "defect_name": "Hole / Tear", "defect_category": "Weaving / Knitting Defect", "default_penalty_points": 4, "description": "Physical puncture or broken loops in the fabric body."},
		{"defect_code": "BARRE", "defect_name": "Barre / Banding", "defect_category": "Yarn Defect", "default_penalty_points": 2, "description": "Unintended visual stripes caused by yarn tension or count variation."},
		{"defect_code": "SLUB", "defect_name": "Slub / Thick Yarn", "defect_category": "Yarn Defect", "default_penalty_points": 2, "description": "Abrupt thick section in yarn."},
		{"defect_code": "OIL_STAIN", "defect_name": "Machine Oil Stain", "defect_category": "Contamination / Stain", "default_penalty_points": 2, "description": "Lubrication contamination from knitting or loom parts."},
		{"defect_code": "BOWING", "defect_name": "Bowing / Skewing", "defect_category": "Structural Defect", "default_penalty_points": 3, "description": "Angular distortion of course or filling lines across fabric width."},
		{"defect_code": "NEEDLE_LINE", "defect_name": "Needle Line", "defect_category": "Weaving / Knitting Defect", "default_penalty_points": 2, "description": "Vertical line caused by damaged needle latch or sinker."},
		{"defect_code": "FLY_CONTAM", "defect_name": "Foreign Fibre Contamination", "defect_category": "Contamination / Stain", "default_penalty_points": 2, "description": "Colored foreign fibers trapped in the yarn or knit matrix."},
		{"defect_code": "DROP_STITCH", "defect_name": "Drop Stitch", "defect_category": "Weaving / Knitting Defect", "default_penalty_points": 3, "description": "Missing knit loop resulting in a small run or hole."}
	]

	for d in defects:
		if not frappe.db.exists("Fabric Defect Master", d["defect_code"]):
			doc = frappe.get_doc({
				"doctype": "Fabric Defect Master",
				**d
			})
			doc.flags.ignore_permissions = True
			doc.insert()

def seed_default_inspection_rule():
	rule_name = "ASTM-4POINT-STANDARD"
	if not frappe.db.exists("Fabric Inspection Rule", rule_name):
		rule = frappe.get_doc({
			"doctype": "Fabric Inspection Rule",
			"rule_name": rule_name,
			"grade_a_max_points": 28.0,
			"grade_b_max_points": 40.0,
			"is_default": 1,
			"description": "Standard ASTM D5430 4-point penalty threshold for apparel fabrics."
		})
		rule.flags.ignore_permissions = True
		rule.insert()

def fix_fiscal_year():
	fy = frappe.get_doc('Fiscal Year', '2026-2027')
	if not fy.companies:
		fy.append('companies', {'company': 'BVK Exports private limited'})
		fy.flags.ignore_permissions = True
		fy.save()
