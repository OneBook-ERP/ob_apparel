# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

TEXTILE_CUSTOM_FIELDS = {
    "Item": [
        {
            "fieldname": "tx_textile_section",
            "label": "Textile & Apparel Attributes",
            "fieldtype": "Section Break",
            "insert_after": "description",
            "collapsible": 1
        },
        {
            "fieldname": "tx_is_yarn",
            "label": "Is Yarn Item",
            "fieldtype": "Check",
            "insert_after": "tx_textile_section",
            "default": "0"
        },
        {
            "fieldname": "tx_yarn_count",
            "label": "Yarn Count",
            "fieldtype": "Link",
            "options": "Yarn Count Master",
            "insert_after": "tx_is_yarn",
            "depends_on": "eval:doc.tx_is_yarn == 1"
        },
        {
            "fieldname": "tx_yarn_blend",
            "label": "Yarn Blend",
            "fieldtype": "Link",
            "options": "Yarn Blend Master",
            "insert_after": "tx_yarn_count",
            "depends_on": "eval:doc.tx_is_yarn == 1"
        },
        {
            "fieldname": "tx_standard_cone_weight_kg",
            "label": "Standard Cone Weight (Kg)",
            "fieldtype": "Float",
            "insert_after": "tx_yarn_blend",
            "depends_on": "eval:doc.tx_is_yarn == 1"
        },
        {
            "fieldname": "tx_column_break",
            "fieldtype": "Column Break",
            "insert_after": "tx_standard_cone_weight_kg"
        },
        {
            "fieldname": "tx_is_fabric",
            "label": "Is Fabric Item",
            "fieldtype": "Check",
            "insert_after": "tx_column_break",
            "default": "0"
        },
        {
            "fieldname": "tx_fabric_type",
            "label": "Fabric Type",
            "fieldtype": "Link",
            "options": "Fabric Type",
            "insert_after": "tx_is_fabric",
            "depends_on": "eval:doc.tx_is_fabric == 1"
        },
        {
            "fieldname": "tx_fabric_construction",
            "label": "Fabric Construction",
            "fieldtype": "Link",
            "options": "Fabric Construction",
            "insert_after": "tx_fabric_type",
            "depends_on": "eval:doc.tx_is_fabric == 1"
        },
        {
            "fieldname": "tx_nominal_gsm",
            "label": "Nominal GSM",
            "fieldtype": "Float",
            "insert_after": "tx_fabric_construction",
            "depends_on": "eval:doc.tx_is_fabric == 1"
        },
        {
            "fieldname": "tx_cuttable_width_cm",
            "label": "Cuttable Width (cm)",
            "fieldtype": "Float",
            "insert_after": "tx_nominal_gsm",
            "depends_on": "eval:doc.tx_is_fabric == 1"
        },
        {
            "fieldname": "tx_shade",
            "label": "Shade",
            "fieldtype": "Link",
            "options": "Shade Master",
            "insert_after": "tx_cuttable_width_cm"
        }
    ],
    "Batch": [
        {
            "fieldname": "tx_lot_section",
            "label": "Textile Lot & Traceability",
            "fieldtype": "Section Break",
            "insert_after": "expiry_date",
            "collapsible": 1
        },
        {
            "fieldname": "tx_lot_type",
            "label": "Textile Lot Type",
            "fieldtype": "Select",
            "options": "\nFibre Lot\nYarn Lot\nFabric Lot\nChemical Lot\nGarment Lot",
            "insert_after": "tx_lot_section"
        },
        {
            "fieldname": "tx_supplier_lot_no",
            "label": "Supplier Lot / Ginning No",
            "fieldtype": "Data",
            "insert_after": "tx_lot_type"
        },
        {
            "fieldname": "tx_bale_probe_moisture",
            "label": "Moisture Probe %",
            "fieldtype": "Float",
            "insert_after": "tx_supplier_lot_no"
        },
        {
            "fieldname": "tx_commercial_weight_kg",
            "label": "Commercial Dry Weight (Kg)",
            "fieldtype": "Float",
            "insert_after": "tx_bale_probe_moisture"
        },
        {
            "fieldname": "tx_quality_grade",
            "label": "Quality Grade",
            "fieldtype": "Select",
            "options": "\nQuarantine\nPassed\nGrade A\nGrade B\nRejected",
            "insert_after": "tx_commercial_weight_kg",
            "default": "Quarantine"
        }
    ],
    "Work Order": [
        {
            "fieldname": "tx_wo_section",
            "label": "Textile Manufacturing Details",
            "fieldtype": "Section Break",
            "insert_after": "bom_no",
            "collapsible": 1
        },
        {
            "fieldname": "tx_manufacturing_division",
            "label": "Manufacturing Division",
            "fieldtype": "Select",
            "options": "\nPhase 1: Fibre to Yarn\nPhase 2: Yarn to Fabric\nPhase 3: Garments & Export",
            "insert_after": "tx_wo_section"
        },
        {
            "fieldname": "tx_dyeing_stage",
            "label": "Dyeing Stage",
            "fieldtype": "Select",
            "options": "\nNone\nFibre Dyeing\nYarn Dyeing\nFabric Dyeing\nGarment Dyeing",
            "insert_after": "tx_manufacturing_division",
            "default": "None"
        },
        {
            "fieldname": "tx_dye_lot",
            "label": "Linked Dye Lot",
            "fieldtype": "Link",
            "options": "Dye Lot",
            "insert_after": "tx_dyeing_stage"
        },
        {
            "fieldname": "tx_style",
            "label": "Style Master",
            "fieldtype": "Link",
            "options": "Style Master",
            "insert_after": "tx_dye_lot"
        },
        {
            "fieldname": "tx_cut_order",
            "label": "Cut Order",
            "fieldtype": "Link",
            "options": "Cut Order",
            "insert_after": "tx_style"
        }
    ],
    "Stock Entry": [
        {
            "fieldname": "tx_se_section",
            "label": "OneBook Apparel Tracking",
            "fieldtype": "Section Break",
            "insert_after": "remarks",
            "collapsible": 1
        },
        {
            "fieldname": "tx_manufacturing_division",
            "label": "Manufacturing Division",
            "fieldtype": "Select",
            "options": "\nPhase 1: Fibre to Yarn\nPhase 2: Yarn to Fabric\nPhase 3: Garments & Export",
            "insert_after": "tx_se_section"
        },
        {
            "fieldname": "tx_dyeing_stage",
            "label": "Dyeing Stage",
            "fieldtype": "Select",
            "options": "\nNone\nFibre Dyeing\nYarn Dyeing\nFabric Dyeing\nGarment Dyeing",
            "insert_after": "tx_manufacturing_division"
        },
        {
            "fieldname": "tx_dye_lot",
            "label": "Linked Dye Lot",
            "fieldtype": "Link",
            "options": "Dye Lot",
            "insert_after": "tx_dyeing_stage"
        },
        {
            "fieldname": "tx_onebook_ref_doctype",
            "label": "OneBook Ref DocType",
            "fieldtype": "Data",
            "insert_after": "tx_dye_lot",
            "read_only": 1
        },
        {
            "fieldname": "tx_onebook_ref_name",
            "label": "OneBook Ref Name",
            "fieldtype": "Data",
            "insert_after": "tx_onebook_ref_doctype",
            "read_only": 1
        }
    ],
    "Stock Entry Detail": [
        {
            "fieldname": "tx_fabric_roll",
            "label": "Fabric Roll",
            "fieldtype": "Link",
            "options": "Fabric Roll",
            "insert_after": "batch_no"
        },
        {
            "fieldname": "tx_roll_barcode",
            "label": "Roll Barcode",
            "fieldtype": "Data",
            "insert_after": "tx_fabric_roll"
        },
        {
            "fieldname": "tx_net_weight_kg",
            "label": "Roll Net Weight (Kg)",
            "fieldtype": "Float",
            "insert_after": "tx_roll_barcode"
        },
        {
            "fieldname": "tx_length_meters",
            "label": "Roll Length (Meters)",
            "fieldtype": "Float",
            "insert_after": "tx_net_weight_kg"
        }
    ],
    "Delivery Note": [
        {
            "fieldname": "tx_dn_section",
            "label": "Textile Export Shipping Details",
            "fieldtype": "Section Break",
            "insert_after": "instructions",
            "collapsible": 1
        },
        {
            "fieldname": "tx_export_packing_list",
            "label": "Export Packing List",
            "fieldtype": "Link",
            "options": "Export Packing List",
            "insert_after": "tx_dn_section"
        },
        {
            "fieldname": "tx_container_no",
            "label": "Container No",
            "fieldtype": "Data",
            "insert_after": "tx_export_packing_list"
        },
        {
            "fieldname": "tx_seal_no",
            "label": "Container Seal No",
            "fieldtype": "Data",
            "insert_after": "tx_container_no"
        },
        {
            "fieldname": "tx_port_of_loading",
            "label": "Port of Loading",
            "fieldtype": "Data",
            "insert_after": "tx_seal_no"
        },
        {
            "fieldname": "tx_port_of_discharge",
            "label": "Port of Discharge",
            "fieldtype": "Data",
            "insert_after": "tx_port_of_loading"
        }
    ],
    "Sales Invoice": [
        {
            "fieldname": "tx_si_section",
            "label": "Export Compliance & Duty Drawback",
            "fieldtype": "Section Break",
            "insert_after": "remarks",
            "collapsible": 1
        },
        {
            "fieldname": "tx_buyer_po",
            "label": "Buyer PO No",
            "fieldtype": "Data",
            "insert_after": "tx_si_section"
        },
        {
            "fieldname": "tx_shipping_bill_no",
            "label": "Shipping Bill No",
            "fieldtype": "Data",
            "insert_after": "tx_buyer_po"
        },
        {
            "fieldname": "tx_rodtep_rate",
            "label": "RoDTEP Incentive %",
            "fieldtype": "Float",
            "insert_after": "tx_shipping_bill_no"
        },
        {
            "fieldname": "tx_rodtep_amount",
            "label": "RoDTEP Amount (INR)",
            "fieldtype": "Currency",
            "insert_after": "tx_rodtep_rate"
        }
    ]
}

def seed_textile_parties():
    """Seed standard textile buyers and suppliers as ERPNext Customer and Supplier records."""
    known_buyers = [
        'Salem', 'Next UK Retail', 'Global Fashion Brand US', 'Marks & Spencer UK',
        'Global Brands', 'Target Brands', 'Global Apparel Brands Inc', 'Zara Global Retail',
        'Target Global Sourcing', 'Target USA'
    ]

    known_suppliers = [
        'Apex Embroidery Hub', 'Desk Apex Embroidery', 'Coimbatore Spinning Mill',
        'Ethical Subcontractor', 'Risky Subcontractor'
    ]

    for b in known_buyers:
        if not frappe.db.exists('Customer', b):
            try:
                c = frappe.get_doc({
                    'doctype': 'Customer',
                    'customer_name': b,
                    'customer_group': 'Commercial',
                    'territory': 'All Territories'
                })
                c.insert(ignore_permissions=True)
            except Exception:
                pass

    for s in known_suppliers:
        if not frappe.db.exists('Supplier', s):
            try:
                sp = frappe.get_doc({
                    'doctype': 'Supplier',
                    'supplier_name': s,
                    'supplier_group': 'All Supplier Groups'
                })
                sp.insert(ignore_permissions=True)
            except Exception:
                pass

    frappe.db.commit()

def setup_textile_custom_fields():
    """Install or update textile custom fields into ERPNext core DocTypes."""
    create_custom_fields(TEXTILE_CUSTOM_FIELDS, ignore_validate=True)
    seed_textile_parties()
    frappe.db.commit()
    print("[✓] All textile custom fields and parties successfully established in ERPNext core.")

if __name__ == "__main__":
    setup_textile_custom_fields()

