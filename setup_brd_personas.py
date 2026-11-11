#!/usr/bin/env python3
"""
setup_brd_personas.py - Configure BRD Personas, Roles, Permissions and Users
Implements Section 8 of BRD:
1. Apparel Merchandiser: Inquiry, Style, Tech Pack, Sample Request, Production Handover.
   (Strictly BLOCKED from approving own Sample - No QC release).
2. Apparel QA Head: QA evaluations, Gate G3 Sample Approval, QC releases.
3. Cutting Supervisor: Production Handover receipt, Cut Order execution, Cut Bundles.
4. Export Officer: Carton packing, container allocation, export documentation.
"""

import frappe
from frappe.utils.password import update_password

def setup_personas():
    frappe.init(site="textiles.localhost", sites_path="/home/pavithran/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")

    # 1. Create Roles
    roles = [
        "Apparel Merchandiser",
        "Apparel QA Head",
        "Cutting Supervisor",
        "Export Officer"
    ]

    for r in roles:
        if not frappe.db.exists("Role", r):
            doc = frappe.get_doc({
                "doctype": "Role",
                "role_name": r,
                "desk_access": 1
            }).insert(ignore_permissions=True)
            print(f"Created Role: {r}")
        else:
            frappe.db.set_value("Role", r, "desk_access", 1)
            print(f"Role already exists: {r}")

    # 2. Create Users
    users_data = [
        {
            "email": "merchandiser@bvk.com",
            "first_name": "Priya",
            "last_name": "Merchandiser",
            "roles": ["Apparel Merchandiser", "Desk User"]
        },
        {
            "email": "qa.head@bvk.com",
            "first_name": "Karthik",
            "last_name": "QA Head",
            "roles": ["Apparel QA Head", "Desk User"]
        },
        {
            "email": "cutting.sup@bvk.com",
            "first_name": "Murugan",
            "last_name": "Cutting Supervisor",
            "roles": ["Cutting Supervisor", "Desk User"]
        },
        {
            "email": "export.officer@bvk.com",
            "first_name": "Anand",
            "last_name": "Export Officer",
            "roles": ["Export Officer", "Desk User"]
        }
    ]

    for u in users_data:
        email = u["email"]
        if not frappe.db.exists("User", email):
            user = frappe.get_doc({
                "doctype": "User",
                "email": email,
                "first_name": u["first_name"],
                "last_name": u["last_name"],
                "enabled": 1,
                "user_type": "System User",
                "send_welcome_email": 0
            }).insert(ignore_permissions=True)
            print(f"Created User: {email}")
        else:
            user = frappe.get_doc("User", email)
            user.enabled = 1
            user.save(ignore_permissions=True)
            print(f"User already exists: {email}")

        # Set password
        update_password(email, "Password123!")

        # Assign Roles
        for role_name in u["roles"]:
            if not any(r.role == role_name for r in user.roles):
                user.append("roles", {"role": role_name})
        user.save(ignore_permissions=True)
        print(f"Assigned roles to {email}: {u['roles']}")

    # 3. Configure DocPerm permissions for clean role separation
    perm_matrix = {
        "Customer Inquiry": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1},
            {"role": "Export Officer", "read": 1}
        ],
        "Style Master": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1},
            {"role": "Export Officer", "read": 1}
        ],
        "Size Scale": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1}
        ],
        "Colorway": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1}
        ],
        "Tech Pack": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1, "submit": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1}
        ],
        "Sample Request": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1, "submit": 1},
            {"role": "Apparel QA Head", "read": 1},
            {"role": "Cutting Supervisor", "read": 1}
        ],
        "Sample Approval": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "delete": 1},
            {"role": "Apparel QA Head", "read": 1, "write": 1, "create": 1, "submit": 1},
            # STRICT SEPARATION OF DUTIES: Merchandiser can only READ, cannot approve own sample!
            {"role": "Apparel Merchandiser", "read": 1, "write": 0, "create": 0, "submit": 0},
            {"role": "Cutting Supervisor", "read": 1}
        ],
        "Production Handover": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "delete": 1},
            {"role": "Apparel Merchandiser", "read": 1, "write": 1, "create": 1, "submit": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1, "submit": 1},
            {"role": "Apparel QA Head", "read": 1}
        ],
        "Cut Order": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "delete": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1, "submit": 1},
            {"role": "Apparel Merchandiser", "read": 1},
            {"role": "Apparel QA Head", "read": 1}
        ],
        "Cut Bundle": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1},
            {"role": "Apparel QA Head", "read": 1}
        ],
        "Marker Planning": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1}
        ],
        "Lay Plan": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1}
        ],
        "Fabric Relaxation Log": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Cutting Supervisor", "read": 1, "write": 1, "create": 1}
        ]
    }

    import json, os
    BASE_PATH = "/home/pavithran/frappe-bench/apps/ob_apparel/ob_apparel"

    doctype_paths = {
        "Customer Inquiry": "style_and_plm/doctype/customer_inquiry/customer_inquiry.json",
        "Style Master": "style_and_plm/doctype/style_master/style_master.json",
        "Size Scale": "style_and_plm/doctype/size_scale/size_scale.json",
        "Colorway": "style_and_plm/doctype/colorway/colorway.json",
        "Tech Pack": "style_and_plm/doctype/tech_pack/tech_pack.json",
        "Sample Request": "style_and_plm/doctype/sample_request/sample_request.json",
        "Sample Approval": "style_and_plm/doctype/sample_approval/sample_approval.json",
        "Production Handover": "style_and_plm/doctype/production_handover/production_handover.json",
        "Cut Order": "cutting_room_execution/doctype/cut_order/cut_order.json",
        "Cut Bundle": "cutting_room_execution/doctype/cut_bundle/cut_bundle.json",
        "Marker Planning": "cutting_room_execution/doctype/marker_planning/marker_planning.json",
        "Lay Plan": "cutting_room_execution/doctype/lay_plan/lay_plan.json",
        "Fabric Relaxation Log": "cutting_room_execution/doctype/fabric_relaxation_log/fabric_relaxation_log.json"
    }

    for dt, perms in perm_matrix.items():
        # Update JSON file
        rel_path = doctype_paths.get(dt)
        if rel_path:
            full_path = os.path.join(BASE_PATH, rel_path)
            with open(full_path) as f:
                data = json.load(f)
            data["permissions"] = perms
            with open(full_path, "w") as f:
                json.dump(data, f, indent=1)
            print(f"Updated JSON permissions: {dt}")

        # Update Database tabDocPerm
        frappe.db.delete("Custom DocPerm", {"parent": dt})
        frappe.db.delete("DocPerm", {"parent": dt})
        for idx, p in enumerate(perms, 1):
            docperm = frappe.get_doc({
                "doctype": "DocPerm",
                "parent": dt,
                "parenttype": "DocType",
                "parentfield": "permissions",
                "idx": idx,
                "role": p["role"],
                "read": p.get("read", 0),
                "write": p.get("write", 0),
                "create": p.get("create", 0),
                "submit": p.get("submit", 0),
                "cancel": p.get("cancel", 0),
                "delete": p.get("delete", 0)
            }).insert(ignore_permissions=True)
        print(f"Updated DB DocPerm for: {dt}")

    # 4. Update Workspace Roles so Persona Users can see the Workspaces
    ws_role_map = {
        "Style and PLM": ["System Manager", "Apparel Merchandiser", "Apparel QA Head", "Cutting Supervisor", "Export Officer"],
        "Cutting Room Execution": ["System Manager", "Cutting Supervisor", "Apparel Merchandiser"],
        "Garment Quality and AQL": ["System Manager", "Apparel QA Head"],
        "Packing and Export Logistics": ["System Manager", "Export Officer"]
    }

    for ws_name, allowed_roles in ws_role_map.items():
        if frappe.db.exists("Workspace", ws_name):
            ws = frappe.get_doc("Workspace", ws_name)
            if not ws.type:
                ws.type = "Workspace"
            ws.roles = []
            for r in allowed_roles:
                ws.append("roles", {"role": r})
            ws.save(ignore_permissions=True)
            print(f"Updated Workspace roles: {ws_name} -> {allowed_roles}")

    frappe.db.commit()
    frappe.clear_cache()
    print("\n[+] BRD Personas, Roles, Permissions, and Users configured successfully!")

if __name__ == "__main__":
    setup_personas()
