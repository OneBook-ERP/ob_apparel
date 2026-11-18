import os
import json
import frappe
from frappe.modules.import_file import import_file_by_path

BASE_PATH = "/home/pavithran/frappe-bench/apps/ob_apparel/ob_apparel"

# User-Friendly Ergonomic Sidebar Configurations
CONFIGS = {
    # TM07: Style & PLM - Option A: Clean Flat Single Tabs in chronological workflow order (Zero Truncation, 1-Click Fast Access)
    "style_and_plm": {
        "name": "Style and PLM",
        "module": "Style and PLM",
        "title": "Style & PLM",
        "header_icon": "shirt-duotone",
        "workspace": "Style and PLM",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Style and PLM",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {"label": "Customer Inquiry", "type": "Link", "link_type": "DocType", "link_to": "Customer Inquiry", "icon": "inbox", "child": 0, "indent": 0},
            {"label": "Style Master", "type": "Link", "link_type": "DocType", "link_to": "Style Master", "icon": "shirt", "child": 0, "indent": 0},
            {"label": "Tech Pack", "type": "Link", "link_type": "DocType", "link_to": "Tech Pack", "icon": "file-text", "child": 0, "indent": 0},
            {"label": "Size Scale", "type": "Link", "link_type": "DocType", "link_to": "Size Scale", "icon": "maximize-2", "child": 0, "indent": 0},
            {"label": "Colorway", "type": "Link", "link_type": "DocType", "link_to": "Colorway", "icon": "palette", "child": 0, "indent": 0},
            {"label": "Sample Request", "type": "Link", "link_type": "DocType", "link_to": "Sample Request", "icon": "send", "child": 0, "indent": 0},
            {"label": "Sample Approval", "type": "Link", "link_type": "DocType", "link_to": "Sample Approval", "icon": "check-circle", "child": 0, "indent": 0},
            {"label": "Production Handover", "type": "Link", "link_type": "DocType", "link_to": "Production Handover", "icon": "check-square", "child": 0, "indent": 0}
        ]
    },

    # TM02: Fibre Spinning & Yarn - Short Non-Truncating Labels (< 12 chars) to eliminate ugly "..." truncation
    "fibre_spinning_and_yarn": {
        "name": "Fibre Spinning and Yarn",
        "module": "Fibre Spinning and Yarn",
        "title": "Fibre, Spinning & Yarn",
        "header_icon": "factory-duotone",
        "workspace": "Fibre Spinning and Yarn",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Fibre Spinning and Yarn",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Bale Intake",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "package",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Fibre Origin", "type": "Link", "link_type": "DocType", "link_to": "Fibre Origin", "child": 1, "indent": 0},
            {"label": "Fibre Inward", "type": "Link", "link_type": "DocType", "link_to": "Fibre Inward", "child": 1, "indent": 0},
            {"label": "Fibre Lot", "type": "Link", "link_type": "DocType", "link_to": "Fibre Lot", "child": 1, "indent": 0},
            {"label": "Fibre Test Report", "type": "Link", "link_type": "DocType", "link_to": "Fibre Test Report", "child": 1, "indent": 0},
            {
                "label": "Blending",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "layers",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Blend Recipe", "type": "Link", "link_type": "DocType", "link_to": "Blend Recipe", "child": 1, "indent": 0},
            {"label": "Blend Order", "type": "Link", "link_type": "DocType", "link_to": "Blend Order", "child": 1, "indent": 0},
            {"label": "Blend Issue", "type": "Link", "link_type": "DocType", "link_to": "Blend Issue", "child": 1, "indent": 0},
            {
                "label": "Spinning",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "play",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Spinning Order", "type": "Link", "link_type": "DocType", "link_to": "Spinning Production Order", "child": 1, "indent": 0},
            {"label": "Spinning Process Route", "type": "Link", "link_type": "DocType", "link_to": "Spinning Process Route", "child": 1, "indent": 0},
            {"label": "Spinning Machine Log", "type": "Link", "link_type": "DocType", "link_to": "Spinning Machine Log", "child": 1, "indent": 0},
            {
                "label": "Yarn QA (G1)",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "check-circle",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Yarn Item", "type": "Link", "link_type": "DocType", "link_to": "Yarn Item", "child": 1, "indent": 0},
            {"label": "Yarn Lot", "type": "Link", "link_type": "DocType", "link_to": "Yarn Lot", "child": 1, "indent": 0},
            {"label": "Yarn Test Report", "type": "Link", "link_type": "DocType", "link_to": "Yarn Test Report", "child": 1, "indent": 0},
            {"label": "Yarn Approval", "type": "Link", "link_type": "DocType", "link_to": "Yarn Approval", "child": 1, "indent": 0},
            {"label": "Yarn Quality Hold", "type": "Link", "link_type": "DocType", "link_to": "Yarn Quality Hold", "child": 1, "indent": 0},
            {"label": "Yarn Issue to Machine", "type": "Link", "link_type": "DocType", "link_to": "Yarn Issue to Machine", "child": 1, "indent": 0},
            {
                "label": "Waste Tracking",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "trash",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Waste Entry", "type": "Link", "link_type": "DocType", "link_to": "Waste Entry", "child": 1, "indent": 0},
            {
                "label": "Reports",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "chart-column",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Blend Yield Report", "type": "Link", "link_type": "Report", "link_to": "Blend Yield and Mass Balance Report", "child": 1, "indent": 0},
            {"label": "Yarn CSP Matrix", "type": "Link", "link_type": "Report", "link_to": "Yarn Quality and CSP Matrix Report", "child": 1, "indent": 0}
        ]
    },

    # TM08: Costing & Budgeting - Only 2 items -> Single direct tabs (Zero unnecessary dropdowns!)
    "costing_and_budgeting": {
        "name": "Costing and Budgeting",
        "module": "Costing and Budgeting",
        "title": "Costing & Budgeting",
        "header_icon": "calculator-duotone",
        "workspace": "Costing and Budgeting",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Costing and Budgeting",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Pre Costing Sheet",
                "type": "Link",
                "link_type": "DocType",
                "link_to": "Pre Costing Sheet",
                "icon": "calculator",
                "child": 0, "indent": 0
            },
            {
                "label": "Order Budget",
                "type": "Link",
                "link_type": "DocType",
                "link_to": "Order Budget",
                "icon": "trending-up",
                "child": 0, "indent": 0
            }
        ]
    },

    # TM09: Cutting Room Execution
    "cutting_room_execution": {
        "name": "Cutting Room Execution",
        "module": "Cutting Room Execution",
        "title": "Cutting Room Execution",
        "header_icon": "scissors-duotone",
        "workspace": "Cutting Room Execution",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Cutting Room Execution",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "CAD & Lay Plan",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "clock",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Fabric Relaxation Log", "type": "Link", "link_type": "DocType", "link_to": "Fabric Relaxation Log", "child": 1, "indent": 0},
            {"label": "Marker Planning", "type": "Link", "link_type": "DocType", "link_to": "Marker Planning", "child": 1, "indent": 0},
            {"label": "Lay Plan", "type": "Link", "link_type": "DocType", "link_to": "Lay Plan", "child": 1, "indent": 0},
            {
                "label": "Cut Execution & G5",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "scissors",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Cut Order", "type": "Link", "link_type": "DocType", "link_to": "Cut Order", "child": 1, "indent": 0},
            {"label": "Cut Bundle", "type": "Link", "link_type": "DocType", "link_to": "Cut Bundle", "child": 1, "indent": 0},
            {"label": "Cutting Room Wastage Entry", "type": "Link", "link_type": "DocType", "link_to": "Cutting Room Wastage Entry", "child": 1, "indent": 0}
        ]
    },

    # TM10: Sewing Floor
    "sewing_floor": {
        "name": "Sewing Floor",
        "module": "Sewing Floor",
        "title": "Sewing Floor",
        "header_icon": "factory-duotone",
        "workspace": "Sewing Floor",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Sewing Floor",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Line Setup & Skills",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "users",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Sewing Line", "type": "Link", "link_type": "DocType", "link_to": "Sewing Line", "child": 1, "indent": 0},
            {"label": "Operator Skill Matrix", "type": "Link", "link_type": "DocType", "link_to": "Operator Skill Matrix", "child": 1, "indent": 0},
            {"label": "Operation Breakdown", "type": "Link", "link_type": "DocType", "link_to": "Operation Breakdown", "child": 1, "indent": 0},
            {
                "label": "Floor Scans & G6",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "qr-code",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Sewing Floor Issue", "type": "Link", "link_type": "DocType", "link_to": "Sewing Floor Issue", "child": 1, "indent": 0},
            {"label": "Hourly Sewing Output", "type": "Link", "link_type": "DocType", "link_to": "Hourly Sewing Output", "child": 1, "indent": 0},
            {"label": "Bundle Operation Scan", "type": "Link", "link_type": "DocType", "link_to": "Bundle Operation Scan", "child": 1, "indent": 0},
            {"label": "Floor Sync Conflict Queue", "type": "Link", "link_type": "DocType", "link_to": "Floor Sync Conflict Queue", "child": 1, "indent": 0}
        ]
    },

    # TM11: Garment Quality and AQL
    "garment_quality_and_aql": {
        "name": "Garment Quality and AQL",
        "module": "Garment Quality and AQL",
        "title": "Garment Quality & AQL",
        "header_icon": "shield-check-duotone",
        "workspace": "Garment Quality and AQL",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Garment Quality and AQL",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Quality Audits & G7",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "shield-check",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Inline Inspection Entry", "type": "Link", "link_type": "DocType", "link_to": "Inline Inspection Entry", "child": 1, "indent": 0},
            {"label": "Endline Inspection Entry", "type": "Link", "link_type": "DocType", "link_to": "Endline Inspection Entry", "child": 1, "indent": 0},
            {"label": "AQL Inspection Audit", "type": "Link", "link_type": "DocType", "link_to": "AQL Inspection Audit", "child": 1, "indent": 0},
            {"label": "CAPA", "type": "Link", "link_type": "DocType", "link_to": "CAPA", "child": 1, "indent": 0},
            {
                "label": "Quality Claims",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "file-minus",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Buyer Quality Claim", "type": "Link", "link_type": "DocType", "link_to": "Buyer Quality Claim", "child": 1, "indent": 0},
            {"label": "Supplier Quality Claim", "type": "Link", "link_type": "DocType", "link_to": "Supplier Quality Claim", "child": 1, "indent": 0},
            {
                "label": "Quality Standards",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "alert-circle",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Garment Defect Master", "type": "Link", "link_type": "DocType", "link_to": "Garment Defect Master", "child": 1, "indent": 0},
            {"label": "AQL Inspection Rule", "type": "Link", "link_type": "DocType", "link_to": "AQL Inspection Rule", "child": 1, "indent": 0}
        ]
    },

    # TM12: Garment Finishing
    "garment_finishing": {
        "name": "Garment Finishing",
        "module": "Garment Finishing",
        "title": "Garment Finishing",
        "header_icon": "droplet-duotone",
        "workspace": "Garment Finishing",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Garment Finishing",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Washing & Laundry",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "droplet",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Garment Wash Recipe", "type": "Link", "link_type": "DocType", "link_to": "Garment Wash Recipe", "child": 1, "indent": 0},
            {"label": "Garment Washing Run", "type": "Link", "link_type": "DocType", "link_to": "Garment Washing Run", "child": 1, "indent": 0},
            {
                "label": "Finishing & Release",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "check-circle",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Dry Finishing Process Card", "type": "Link", "link_type": "DocType", "link_to": "Dry Finishing Process Card", "child": 1, "indent": 0},
            {"label": "Garment Rework Entry", "type": "Link", "link_type": "DocType", "link_to": "Garment Rework Entry", "child": 1, "indent": 0},
            {"label": "Garment Packing Release", "type": "Link", "link_type": "DocType", "link_to": "Garment Packing Release", "child": 1, "indent": 0}
        ]
    },

    # TM13: Packing and Export Logistics
    "packing_and_export_logistics": {
        "name": "Packing and Export Logistics",
        "module": "Packing and Export Logistics",
        "title": "Packing & Export Logistics",
        "header_icon": "truck-duotone",
        "workspace": "Packing and Export Logistics",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Packing and Export Logistics",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Carton Packing",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "box",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Carton Packing Entry", "type": "Link", "link_type": "DocType", "link_to": "Carton Packing Entry", "child": 1, "indent": 0},
            {"label": "Carton Master", "type": "Link", "link_type": "DocType", "link_to": "Carton Master", "child": 1, "indent": 0},
            {"label": "Packing Rule", "type": "Link", "link_type": "DocType", "link_to": "Packing Rule", "child": 1, "indent": 0},
            {
                "label": "Export & Customs G8",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "file-text",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Export Packing List", "type": "Link", "link_type": "DocType", "link_to": "Export Packing List", "child": 1, "indent": 0},
            {"label": "Export Document Checklist", "type": "Link", "link_type": "DocType", "link_to": "Export Document Checklist", "child": 1, "indent": 0},
            {"label": "Commercial Export Invoice", "type": "Link", "link_type": "DocType", "link_to": "Commercial Export Invoice", "child": 1, "indent": 0},
            {
                "label": "Logistics & Shipping",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "truck",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Container Stuffing Entry", "type": "Link", "link_type": "DocType", "link_to": "Container Stuffing Entry", "child": 1, "indent": 0},
            {"label": "Shipping Line Booking", "type": "Link", "link_type": "DocType", "link_to": "Shipping Line Booking", "child": 1, "indent": 0}
        ]
    },

    # TM06: Subcontracting Extension
    "subcontracting_extension": {
        "name": "Subcontracting Extension",
        "module": "Subcontracting Extension",
        "title": "Subcontracting Extension",
        "header_icon": "users-switch-duotone",
        "workspace": "Subcontracting Extension",
        "items": [
            {
                "label": "Home",
                "type": "Link",
                "link_type": "Workspace",
                "link_to": "Subcontracting Extension",
                "icon": "house",
                "child": 0, "indent": 0
            },
            {
                "label": "Job Work Operations",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "layers",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Job Work Challan", "type": "Link", "link_type": "DocType", "link_to": "Job Work Challan", "child": 1, "indent": 0},
            {"label": "Job Work Loss Entry", "type": "Link", "link_type": "DocType", "link_to": "Job Work Loss Entry", "child": 1, "indent": 0},
            {"label": "Job Work Rate Card", "type": "Link", "link_type": "DocType", "link_to": "Job Work Rate Card", "child": 1, "indent": 0},
            {
                "label": "Vendor Governance",
                "type": "Section Break",
                "link_type": "DocType",
                "icon": "shield",
                "collapsible": 1,
                "child": 0, "indent": 1
            },
            {"label": "Job Work Damage Claim", "type": "Link", "link_type": "DocType", "link_to": "Job Work Damage Claim", "child": 1, "indent": 0},
            {"label": "Job Work Compliance", "type": "Link", "link_type": "DocType", "link_to": "Job Work Compliance", "child": 1, "indent": 0},
            {"label": "Job Work SLA", "type": "Link", "link_type": "DocType", "link_to": "Job Work SLA", "child": 1, "indent": 0}
        ]
    }
}

def main():
    frappe.init(site="textiles.localhost", sites_path="/home/pavithran/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")

    for mod_slug, cfg in CONFIGS.items():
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

        doc = {
            "app": "ob_apparel",
            "creation": "2026-11-11 10:00:00.000000",
            "docstatus": 0,
            "doctype": "Sidebar",
            "header_icon": cfg["header_icon"],
            "idx": 0,
            "items": formatted_items,
            "modified": "2026-11-11 10:35:00.000000",
            "modified_by": "Administrator",
            "module": cfg["module"],
            "name": cfg["name"],
            "owner": "Administrator",
            "standard": 1,
            "title": cfg["title"]
        }

        with open(file_path, "w") as f:
            json.dump(doc, f, indent=1)

        import_file_by_path(file_path, force=True)
        print(f"Updated and imported: {cfg['name']}")

    frappe.db.commit()
    frappe.clear_cache()
    print("\nAll sidebars optimized and cache cleared successfully!")

if __name__ == "__main__":
    main()

