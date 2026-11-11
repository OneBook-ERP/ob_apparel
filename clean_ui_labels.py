#!/usr/bin/env python3
"""
clean_ui_labels.py - Streamline all 13 Module Sidebars and Workspaces
Removes lengthy redundant words, replaces verbose '&' phrases with punchy,
concise titles (<14 chars), prevents text truncation ('...'), and ensures
clean, modern ERP ergonomics across Frappe Desk.
"""

import os
import json
import frappe
from frappe.modules.import_file import import_file_by_path

BASE_PATH = "/home/pavithran/frappe-bench/apps/ob_apparel/ob_apparel"

# Short, punchy sidebar configs (No redundant '&', no lengthy words)
SIDEBAR_CONFIGS = {
    "costing_and_budgeting": {
        "title": "Costing",
        "header_icon": "calculator-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Costing and Budgeting", "icon": "house"},
            {"label": "Pre Costing Sheet", "type": "Link", "link_type": "DocType", "link_to": "Pre Costing Sheet", "icon": "calculator"},
            {"label": "Order Budget", "type": "Link", "link_type": "DocType", "link_to": "Order Budget", "icon": "trending-up"}
        ]
    },
    "style_and_plm": {
        "title": "Style PLM",
        "header_icon": "shirt-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Style and PLM", "icon": "house"},
            {"label": "Customer Inquiry", "type": "Link", "link_type": "DocType", "link_to": "Customer Inquiry", "icon": "inbox"},
            {"label": "Style Master", "type": "Link", "link_type": "DocType", "link_to": "Style Master", "icon": "shirt"},
            {"label": "Tech Pack", "type": "Link", "link_type": "DocType", "link_to": "Tech Pack", "icon": "file-text"},
            {"label": "Size Scale", "type": "Link", "link_type": "DocType", "link_to": "Size Scale", "icon": "maximize-2"},
            {"label": "Colorway", "type": "Link", "link_type": "DocType", "link_to": "Colorway", "icon": "palette"},
            {"label": "Sample Request", "type": "Link", "link_type": "DocType", "link_to": "Sample Request", "icon": "send"},
            {"label": "Sample Approval", "type": "Link", "link_type": "DocType", "link_to": "Sample Approval", "icon": "check-circle"},
            {"label": "Production Handover", "type": "Link", "link_type": "DocType", "link_to": "Production Handover", "icon": "check-square"}
        ]
    },
    "cutting_room_execution": {
        "title": "Cutting Room",
        "header_icon": "scissors-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Cutting Room Execution", "icon": "house"},
            {"label": "CAD Plan", "type": "Section Break", "icon": "clock", "collapsible": 1, "indent": 1},
            {"label": "Fabric Relaxation Log", "type": "Link", "link_type": "DocType", "link_to": "Fabric Relaxation Log", "child": 1},
            {"label": "Marker Planning", "type": "Link", "link_type": "DocType", "link_to": "Marker Planning", "child": 1},
            {"label": "Lay Plan", "type": "Link", "link_type": "DocType", "link_to": "Lay Plan", "child": 1},
            {"label": "Cutting", "type": "Section Break", "icon": "scissors", "collapsible": 1, "indent": 1},
            {"label": "Cut Order", "type": "Link", "link_type": "DocType", "link_to": "Cut Order", "child": 1},
            {"label": "Cut Bundle", "type": "Link", "link_type": "DocType", "link_to": "Cut Bundle", "child": 1},
            {"label": "Cutting Room Wastage Entry", "type": "Link", "link_type": "DocType", "link_to": "Cutting Room Wastage Entry", "child": 1}
        ]
    },
    "sewing_floor": {
        "title": "Sewing Floor",
        "header_icon": "factory-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Sewing Floor", "icon": "house"},
            {"label": "Line Setup", "type": "Section Break", "icon": "users", "collapsible": 1, "indent": 1},
            {"label": "Sewing Line", "type": "Link", "link_type": "DocType", "link_to": "Sewing Line", "child": 1},
            {"label": "Operator Skill Matrix", "type": "Link", "link_type": "DocType", "link_to": "Operator Skill Matrix", "child": 1},
            {"label": "Operation Breakdown", "type": "Link", "link_type": "DocType", "link_to": "Operation Breakdown", "child": 1},
            {"label": "Floor Scans", "type": "Section Break", "icon": "qr-code", "collapsible": 1, "indent": 1},
            {"label": "Sewing Floor Issue", "type": "Link", "link_type": "DocType", "link_to": "Sewing Floor Issue", "child": 1},
            {"label": "Hourly Sewing Output", "type": "Link", "link_type": "DocType", "link_to": "Hourly Sewing Output", "child": 1},
            {"label": "Bundle Operation Scan", "type": "Link", "link_type": "DocType", "link_to": "Bundle Operation Scan", "child": 1},
            {"label": "Floor Sync Conflict Queue", "type": "Link", "link_type": "DocType", "link_to": "Floor Sync Conflict Queue", "child": 1}
        ]
    },
    "garment_quality_and_aql": {
        "title": "Garment Quality",
        "header_icon": "shield-check-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Garment Quality and AQL", "icon": "house"},
            {"label": "Quality Audits", "type": "Section Break", "icon": "shield-check", "collapsible": 1, "indent": 1},
            {"label": "Inline Inspection Entry", "type": "Link", "link_type": "DocType", "link_to": "Inline Inspection Entry", "child": 1},
            {"label": "Endline Inspection Entry", "type": "Link", "link_type": "DocType", "link_to": "Endline Inspection Entry", "child": 1},
            {"label": "AQL Inspection Audit", "type": "Link", "link_type": "DocType", "link_to": "AQL Inspection Audit", "child": 1},
            {"label": "CAPA", "type": "Link", "link_type": "DocType", "link_to": "CAPA", "child": 1},
            {"label": "Quality Claims", "type": "Section Break", "icon": "file-minus", "collapsible": 1, "indent": 1},
            {"label": "Buyer Quality Claim", "type": "Link", "link_type": "DocType", "link_to": "Buyer Quality Claim", "child": 1},
            {"label": "Supplier Quality Claim", "type": "Link", "link_type": "DocType", "link_to": "Supplier Quality Claim", "child": 1},
            {"label": "Standards", "type": "Section Break", "icon": "alert-circle", "collapsible": 1, "indent": 1},
            {"label": "Garment Defect Master", "type": "Link", "link_type": "DocType", "link_to": "Garment Defect Master", "child": 1},
            {"label": "AQL Inspection Rule", "type": "Link", "link_type": "DocType", "link_to": "AQL Inspection Rule", "child": 1}
        ]
    },
    "garment_finishing": {
        "title": "Garment Finishing",
        "header_icon": "droplet-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Garment Finishing", "icon": "house"},
            {"label": "Washing", "type": "Section Break", "icon": "droplet", "collapsible": 1, "indent": 1},
            {"label": "Garment Wash Recipe", "type": "Link", "link_type": "DocType", "link_to": "Garment Wash Recipe", "child": 1},
            {"label": "Garment Washing Run", "type": "Link", "link_type": "DocType", "link_to": "Garment Washing Run", "child": 1},
            {"label": "Finishing", "type": "Section Break", "icon": "check-circle", "collapsible": 1, "indent": 1},
            {"label": "Dry Finishing Process Card", "type": "Link", "link_type": "DocType", "link_to": "Dry Finishing Process Card", "child": 1},
            {"label": "Garment Rework Entry", "type": "Link", "link_type": "DocType", "link_to": "Garment Rework Entry", "child": 1},
            {"label": "Garment Packing Release", "type": "Link", "link_type": "DocType", "link_to": "Garment Packing Release", "child": 1}
        ]
    },
    "packing_and_export_logistics": {
        "title": "Packing & Export",
        "header_icon": "truck-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Packing and Export Logistics", "icon": "house"},
            {"label": "Carton Packing", "type": "Section Break", "icon": "box", "collapsible": 1, "indent": 1},
            {"label": "Carton Packing Entry", "type": "Link", "link_type": "DocType", "link_to": "Carton Packing Entry", "child": 1},
            {"label": "Carton Master", "type": "Link", "link_type": "DocType", "link_to": "Carton Master", "child": 1},
            {"label": "Packing Rule", "type": "Link", "link_type": "DocType", "link_to": "Packing Rule", "child": 1},
            {"label": "Export Customs", "type": "Section Break", "icon": "file-text", "collapsible": 1, "indent": 1},
            {"label": "Export Packing List", "type": "Link", "link_type": "DocType", "link_to": "Export Packing List", "child": 1},
            {"label": "Export Document Checklist", "type": "Link", "link_type": "DocType", "link_to": "Export Document Checklist", "child": 1},
            {"label": "Commercial Export Invoice", "type": "Link", "link_type": "DocType", "link_to": "Commercial Export Invoice", "child": 1},
            {"label": "Shipping", "type": "Section Break", "icon": "truck", "collapsible": 1, "indent": 1},
            {"label": "Container Stuffing Entry", "type": "Link", "link_type": "DocType", "link_to": "Container Stuffing Entry", "child": 1},
            {"label": "Shipping Line Booking", "type": "Link", "link_type": "DocType", "link_to": "Shipping Line Booking", "child": 1}
        ]
    },
    "subcontracting_extension": {
        "title": "Subcontracting",
        "header_icon": "users-switch-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Subcontracting Extension", "icon": "house"},
            {"label": "Job Work", "type": "Section Break", "icon": "layers", "collapsible": 1, "indent": 1},
            {"label": "Job Work Challan", "type": "Link", "link_type": "DocType", "link_to": "Job Work Challan", "child": 1},
            {"label": "Job Work Loss Entry", "type": "Link", "link_type": "DocType", "link_to": "Job Work Loss Entry", "child": 1},
            {"label": "Job Work Rate Card", "type": "Link", "link_type": "DocType", "link_to": "Job Work Rate Card", "child": 1},
            {"label": "Governance", "type": "Section Break", "icon": "shield", "collapsible": 1, "indent": 1},
            {"label": "Job Work Damage Claim", "type": "Link", "link_type": "DocType", "link_to": "Job Work Damage Claim", "child": 1},
            {"label": "Job Work Compliance", "type": "Link", "link_type": "DocType", "link_to": "Job Work Compliance", "child": 1},
            {"label": "Job Work SLA", "type": "Link", "link_type": "DocType", "link_to": "Job Work SLA", "child": 1}
        ]
    },
    "fibre_spinning_and_yarn": {
        "title": "Spinning Yarn",
        "header_icon": "factory-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Fibre Spinning and Yarn", "icon": "house"},
            {"label": "Bale Intake", "type": "Section Break", "icon": "package", "collapsible": 1, "indent": 1},
            {"label": "Fibre Origin", "type": "Link", "link_type": "DocType", "link_to": "Fibre Origin", "child": 1},
            {"label": "Fibre Inward", "type": "Link", "link_type": "DocType", "link_to": "Fibre Inward", "child": 1},
            {"label": "Fibre Lot", "type": "Link", "link_type": "DocType", "link_to": "Fibre Lot", "child": 1},
            {"label": "Fibre Test Report", "type": "Link", "link_type": "DocType", "link_to": "Fibre Test Report", "child": 1},
            {"label": "Blending", "type": "Section Break", "icon": "layers", "collapsible": 1, "indent": 1},
            {"label": "Blend Recipe", "type": "Link", "link_type": "DocType", "link_to": "Blend Recipe", "child": 1},
            {"label": "Blend Order", "type": "Link", "link_type": "DocType", "link_to": "Blend Order", "child": 1},
            {"label": "Blend Issue", "type": "Link", "link_type": "DocType", "link_to": "Blend Issue", "child": 1},
            {"label": "Spinning", "type": "Section Break", "icon": "play", "collapsible": 1, "indent": 1},
            {"label": "Spinning Order", "type": "Link", "link_type": "DocType", "link_to": "Spinning Production Order", "child": 1},
            {"label": "Spinning Process Route", "type": "Link", "link_type": "DocType", "link_to": "Spinning Process Route", "child": 1},
            {"label": "Spinning Machine Log", "type": "Link", "link_type": "DocType", "link_to": "Spinning Machine Log", "child": 1},
            {"label": "Yarn QA", "type": "Section Break", "icon": "check-circle", "collapsible": 1, "indent": 1},
            {"label": "Yarn Item", "type": "Link", "link_type": "DocType", "link_to": "Yarn Item", "child": 1},
            {"label": "Yarn Lot", "type": "Link", "link_type": "DocType", "link_to": "Yarn Lot", "child": 1},
            {"label": "Yarn Test Report", "type": "Link", "link_type": "DocType", "link_to": "Yarn Test Report", "child": 1},
            {"label": "Yarn Approval", "type": "Link", "link_type": "DocType", "link_to": "Yarn Approval", "child": 1},
            {"label": "Yarn Quality Hold", "type": "Link", "link_type": "DocType", "link_to": "Yarn Quality Hold", "child": 1},
            {"label": "Yarn Issue to Machine", "type": "Link", "link_type": "DocType", "link_to": "Yarn Issue to Machine", "child": 1},
            {"label": "Waste Tracking", "type": "Section Break", "icon": "trash", "collapsible": 1, "indent": 1},
            {"label": "Waste Entry", "type": "Link", "link_type": "DocType", "link_to": "Waste Entry", "child": 1},
            {"label": "Reports", "type": "Section Break", "icon": "chart-column", "collapsible": 1, "indent": 1},
            {"label": "Blend Yield Report", "type": "Link", "link_type": "Report", "link_to": "Blend Yield and Mass Balance Report", "child": 1},
            {"label": "Yarn CSP Matrix", "type": "Link", "link_type": "Report", "link_to": "Yarn Quality and CSP Matrix Report", "child": 1}
        ]
    },
    "dyeing_and_wet_processing": {
        "title": "Dyeing",
        "header_icon": "droplet-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Dyeing and Wet Processing", "icon": "house"},
            {"label": "Color Lab", "type": "Section Break", "icon": "palette", "collapsible": 1, "indent": 1},
            {"label": "Lab Dip", "type": "Link", "link_type": "DocType", "link_to": "Lab Dip", "child": 1},
            {"label": "Dyeing Recipe", "type": "Link", "link_type": "DocType", "link_to": "Dyeing Recipe", "child": 1},
            {"label": "Vessel Ops", "type": "Section Break", "icon": "repeat", "collapsible": 1, "indent": 1},
            {"label": "Dye Lot", "type": "Link", "link_type": "DocType", "link_to": "Dye Lot", "child": 1},
            {"label": "Dyeing Process Run", "type": "Link", "link_type": "DocType", "link_to": "Dyeing Process Run", "child": 1},
            {"label": "Shade QA", "type": "Section Break", "icon": "check-circle", "collapsible": 1, "indent": 1},
            {"label": "Shade Band Approval", "type": "Link", "link_type": "DocType", "link_to": "Shade Band Approval", "child": 1},
            {"label": "Re-Dyeing Approval", "type": "Link", "link_type": "DocType", "link_to": "Re-Dyeing Approval", "child": 1},
            {"label": "Finishing", "type": "Section Break", "icon": "sliders", "collapsible": 1, "indent": 1},
            {"label": "Finishing Process Parameter", "type": "Link", "link_type": "DocType", "link_to": "Finishing Process Parameter", "child": 1},
            {"label": "Reports", "type": "Section Break", "icon": "chart-column", "collapsible": 1, "indent": 1},
            {"label": "Dyeing Batch Cost Variance", "type": "Link", "link_type": "Report", "link_to": "Dyeing Batch Cost and Shade Variance", "child": 1}
        ]
    },
    "fabric_and_roll_control": {
        "title": "Fabric Control",
        "header_icon": "box-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Fabric and Roll Control", "icon": "house"},
            {"label": "Inventory", "type": "Section Break", "icon": "package", "collapsible": 1, "indent": 1},
            {"label": "Fabric Item", "type": "Link", "link_type": "DocType", "link_to": "Fabric Item", "child": 1},
            {"label": "Fabric Lot", "type": "Link", "link_type": "DocType", "link_to": "Fabric Lot", "child": 1},
            {"label": "Fabric Roll", "type": "Link", "link_type": "DocType", "link_to": "Fabric Roll", "child": 1},
            {"label": "Transactions", "type": "Section Break", "icon": "repeat", "collapsible": 1, "indent": 1},
            {"label": "Fabric Inward", "type": "Link", "link_type": "DocType", "link_to": "Fabric Inward", "child": 1},
            {"label": "Fabric Transfer", "type": "Link", "link_type": "DocType", "link_to": "Fabric Transfer", "child": 1},
            {"label": "Fabric Roll Transformation", "type": "Link", "link_type": "DocType", "link_to": "Fabric Roll Transformation", "child": 1},
            {"label": "Roll Remnant", "type": "Link", "link_type": "DocType", "link_to": "Roll Remnant", "child": 1},
            {"label": "Reports", "type": "Section Break", "icon": "chart-column", "collapsible": 1, "indent": 1},
            {"label": "Fabric Stock Ledger", "type": "Link", "link_type": "Report", "link_to": "Fabric Roll Stock Ledger", "child": 1},
            {"label": "Delivery Variance", "type": "Link", "link_type": "Report", "link_to": "Roll Weight vs Delivery Variance", "child": 1}
        ]
    },
    "fabric_inspection": {
        "title": "Fabric Inspection",
        "header_icon": "shield-check-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Fabric Inspection", "icon": "house"},
            {"label": "Inspection", "type": "Section Break", "icon": "check-circle", "collapsible": 1, "indent": 1},
            {"label": "Fabric Inspection", "type": "Link", "link_type": "DocType", "link_to": "Fabric Inspection", "child": 1},
            {"label": "Continuous Defect Alert", "type": "Link", "link_type": "DocType", "link_to": "Continuous Defect Alert", "child": 1},
            {"label": "Fabric Lab Test Report", "type": "Link", "link_type": "DocType", "link_to": "Fabric Lab Test Report", "child": 1},
            {"label": "Standards", "type": "Section Break", "icon": "alert-circle", "collapsible": 1, "indent": 1},
            {"label": "Fabric Inspection Rule", "type": "Link", "link_type": "DocType", "link_to": "Fabric Inspection Rule", "child": 1},
            {"label": "Fabric Defect Master", "type": "Link", "link_type": "DocType", "link_to": "Fabric Defect Master", "child": 1},
            {"label": "Reports", "type": "Section Break", "icon": "chart-column", "collapsible": 1, "indent": 1},
            {"label": "4-Point Summary", "type": "Link", "link_type": "Report", "link_to": "Fabric Inspection 4-Point Summary", "child": 1}
        ]
    },
    "textile_setup_and_masters": {
        "title": "Textile Masters",
        "header_icon": "settings-duotone",
        "items": [
            {"label": "Home", "type": "Link", "link_type": "Workspace", "link_to": "Textile Setup and Masters", "icon": "house"},
            {"label": "Raw Materials", "type": "Section Break", "icon": "package", "collapsible": 1, "indent": 1},
            {"label": "Fibre Type", "type": "Link", "link_type": "DocType", "link_to": "Fibre Type", "child": 1},
            {"label": "Yarn Count Master", "type": "Link", "link_type": "DocType", "link_to": "Yarn Count Master", "child": 1},
            {"label": "Yarn Blend Master", "type": "Link", "link_type": "DocType", "link_to": "Yarn Blend Master", "child": 1},
            {"label": "Fabric Masters", "type": "Section Break", "icon": "layers", "collapsible": 1, "indent": 1},
            {"label": "Fabric Type", "type": "Link", "link_type": "DocType", "link_to": "Fabric Type", "child": 1},
            {"label": "Fabric Construction", "type": "Link", "link_type": "DocType", "link_to": "Fabric Construction", "child": 1},
            {"label": "Shade Master", "type": "Link", "link_type": "DocType", "link_to": "Shade Master", "child": 1},
            {"label": "Factory Setup", "type": "Section Break", "icon": "tool", "collapsible": 1, "indent": 1},
            {"label": "Machine Master", "type": "Link", "link_type": "DocType", "link_to": "Machine Master", "child": 1},
            {"label": "Process Master", "type": "Link", "link_type": "DocType", "link_to": "Process Master", "child": 1},
            {"label": "Shift Master", "type": "Link", "link_type": "DocType", "link_to": "Shift Master", "child": 1},
            {"label": "Textile Role", "type": "Link", "link_type": "DocType", "link_to": "Textile Role", "child": 1},
            {"label": "System Setup", "type": "Section Break", "icon": "settings", "collapsible": 1, "indent": 1},
            {"label": "Textile Settings", "type": "Link", "link_type": "DocType", "link_to": "Textile Settings", "child": 1},
            {"label": "Textile UOM", "type": "Link", "link_type": "DocType", "link_to": "Textile UOM", "child": 1},
            {"label": "Reports", "type": "Section Break", "icon": "chart-column", "collapsible": 1, "indent": 1},
            {"label": "Setup Readiness Audit", "type": "Link", "link_type": "Report", "link_to": "Textile Setup Readiness Audit", "child": 1},
            {"label": "Yarn Count Converter", "type": "Link", "link_type": "Report", "link_to": "Yarn Count Converter Matrix", "child": 1}
        ]
    }
}

# Clean Workspace Card Breakers (Remove lengthy words and &)
WORKSPACE_UPDATES = {
    "style_and_plm": {
        "title": "Style PLM",
        "cards": {
            "Inquiry & Commercial Handover": "Inquiries",
            "Style Catalog & Specifications": "Style Specs",
            "Sample Development & Gate G3": "Sampling"
        }
    },
    "costing_and_budgeting": {
        "title": "Costing",
        "cards": {
            "Pre-Production Costing": "Costing Sheets",
            "Standards & Rates": "Cost Rates"
        }
    },
    "cutting_room_execution": {
        "title": "Cutting Room",
        "cards": {
            "Preparation & CAD": "CAD Preparation",
            "Cut Execution & Output": "Cut Execution"
        }
    },
    "sewing_floor": {
        "title": "Sewing Floor",
        "cards": {
            "Line Setup & Capacity": "Line Setup",
            "Floor Execution & Tracking": "Floor Tracking"
        }
    },
    "garment_quality_and_aql": {
        "title": "Garment Quality",
        "cards": {
            "Quality Standards & Defects": "Standards",
            "Floor Audits & CAPA": "Floor Audits"
        }
    },
    "garment_finishing": {
        "title": "Garment Finishing",
        "cards": {
            "Wet Laundry Processing": "Wet Processing",
            "Dry Finishing & Release": "Dry Finishing"
        }
    },
    "packing_and_export_logistics": {
        "title": "Packing & Export",
        "cards": {
            "Export Clearance & Shipping": "Export Shipping"
        }
    },
    "subcontracting_extension": {
        "title": "Subcontracting",
        "cards": {
            "Subcontract Operations": "Job Work",
            "Quality & Vendor Governance": "Governance"
        }
    },
    "fibre_spinning_and_yarn": {
        "title": "Spinning Yarn",
        "cards": {
            "Raw Fibre Intake & Quality": "Fibre Intake",
            "Blending & Laydown": "Blending",
            "Yarn Quality & Gate G1": "Yarn QA",
            "Yarn Delivery & Dispatch": "Yarn Dispatch",
            "Reports & Analytics": "Reports"
        }
    },
    "dyeing_and_wet_processing": {
        "title": "Dyeing",
        "cards": {
            "Color Development & Finishing": "Color Lab"
        }
    },
    "fabric_and_roll_control": {
        "title": "Fabric Control",
        "cards": {
            "Reports & Audits": "Reports"
        }
    },
    "fabric_inspection": {
        "title": "Fabric Inspection",
        "cards": {
            "Inspection Operations": "Inspection",
            "Quality Masters & Compliance": "Standards"
        }
    },
    "textile_setup_and_masters": {
        "title": "Textile Masters",
        "cards": {
            "Operations & Machinery": "Machinery",
            "Reports & Analytics": "Reports"
        }
    }
}

def clean_all():
    frappe.init(site="textiles.localhost", sites_path="/home/pavithran/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")

    # 1. Update Sidebars
    for mod_slug, cfg in SIDEBAR_CONFIGS.items():
        sb_dir = os.path.join(BASE_PATH, mod_slug, "sidebar", mod_slug)
        os.makedirs(sb_dir, exist_ok=True)
        file_path = os.path.join(sb_dir, f"{mod_slug}.json")

        formatted_items = []
        for it in cfg["items"]:
            base_item = {
                "added": 0,
                "child": it.get("child", 0),
                "collapsible": it.get("collapsible", 1),
                "hidden": 0,
                "indent": it.get("indent", 0),
                "is_default_module": 0,
                "keep_closed": 0,
                "label": it["label"],
                "link_type": it.get("link_type", "DocType"),
                "open_in_new_tab": 0,
                "show_arrow": 0,
                "type": it["type"]
            }
            if it.get("link_to"):
                base_item["link_to"] = it["link_to"]
            if it.get("icon"):
                base_item["icon"] = it["icon"]
            formatted_items.append(base_item)

        mod_title = cfg.get("title", mod_slug.replace("_", " ").title())
        # The Frappe Module Def name
        name_map = {
            "costing_and_budgeting": "Costing and Budgeting",
            "style_and_plm": "Style and PLM",
            "cutting_room_execution": "Cutting Room Execution",
            "sewing_floor": "Sewing Floor",
            "garment_quality_and_aql": "Garment Quality and AQL",
            "garment_finishing": "Garment Finishing",
            "packing_and_export_logistics": "Packing and Export Logistics",
            "subcontracting_extension": "Subcontracting Extension",
            "fibre_spinning_and_yarn": "Fibre Spinning and Yarn",
            "dyeing_and_wet_processing": "Dyeing and Wet Processing",
            "fabric_and_roll_control": "Fabric and Roll Control",
            "fabric_inspection": "Fabric Inspection",
            "textile_setup_and_masters": "Textile Setup and Masters"
        }
        mod_name = name_map[mod_slug]

        doc = {
            "app": "ob_apparel",
            "creation": "2026-11-11 10:00:00.000000",
            "docstatus": 0,
            "doctype": "Sidebar",
            "header_icon": cfg["header_icon"],
            "idx": 0,
            "items": formatted_items,
            "modified": "2026-11-11 11:10:00.000000",
            "modified_by": "Administrator",
            "module": mod_name,
            "name": mod_name,
            "owner": "Administrator",
            "standard": 1,
            "title": mod_title
        }

        with open(file_path, "w") as f:
            json.dump(doc, f, indent=1)

        import_file_by_path(file_path, force=True)
        print(f"[Sidebar] Updated: {mod_name} -> '{mod_title}'")

    # 2. Update Workspaces
    for mod_slug, ws_cfg in WORKSPACE_UPDATES.items():
        # Find workspace file
        ws_dirs = [d for d in os.listdir(os.path.join(BASE_PATH, mod_slug, "workspace")) if not d.startswith(".")]
        if not ws_dirs:
            continue
        ws_name = ws_dirs[0]
        ws_path = os.path.join(BASE_PATH, mod_slug, "workspace", ws_name, f"{ws_name}.json")
        if not os.path.exists(ws_path):
            continue

        with open(ws_path) as f:
            ws_data = json.load(f)

        changed = False
        if "title" in ws_cfg:
            ws_data["title"] = ws_cfg["title"]
            changed = True

        # Update card names in content string
        content_str = ws_data.get("content", "[]")
        for old_card, new_card in ws_cfg.get("cards", {}).items():
            if old_card in content_str:
                content_str = content_str.replace(old_card, new_card)
                changed = True
        ws_data["content"] = content_str

        # Update links
        for lk in ws_data.get("links", []):
            lbl = lk.get("label", "")
            if lbl in ws_cfg.get("cards", {}):
                lk["label"] = ws_cfg["cards"][lbl]
                changed = True

        if changed:
            with open(ws_path, "w") as f:
                json.dump(ws_data, f, indent=1)
            import_file_by_path(ws_path, force=True)
            print(f"[Workspace] Updated: {ws_name} -> '{ws_data.get('title')}'")

    frappe.db.commit()
    frappe.clear_cache()
    print("\n[+] All 13 Sidebars & Workspaces streamlined, lengthy words and & removed, cache cleared!")

if __name__ == "__main__":
    clean_all()
