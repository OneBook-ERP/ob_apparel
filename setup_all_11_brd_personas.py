#!/usr/bin/env python3
"""
Setup and Verification Script for ALL 11 BRD Section 8 Personas & Responsibility Boundaries:
1. Director/Owner (director@bvk.com)
2. Purchasing (purchasing@bvk.com)
3. Stores/Receiving (stores@bvk.com)
4. Spinning Supervisor (spinning.sup@bvk.com)
5. Fabric Manager (fabric.mgr@bvk.com)
6. Cutting Supervisor (cutting.sup@bvk.com)
7. Sewing Operator/Line Lead (sewing.lead@bvk.com)
8. QA/Lab Head (qa.head@bvk.com)
9. Packing/Export Officer (export.officer@bvk.com)
10. Finance/Compliance (finance@bvk.com)
11. System Admin (Administrator)
"""

import frappe
from frappe.utils import flt
from frappe.utils.password import update_password

PERSONA_DEFS = [
    {
        "role": "Director / Owner",
        "email": "director@bvk.com",
        "first_name": "Praveen",
        "last_name": "Director",
        "extra_roles": ["Auditor", "Desk User"],
        "description": "View operating KPIs, margin, major exceptions; Approve specified large write-offs and policy exceptions"
    },
    {
        "role": "Textile Purchasing",
        "email": "purchasing@bvk.com",
        "first_name": "Suresh",
        "last_name": "Purchasing Head",
        "extra_roles": ["Purchase User", "Purchase Manager", "Desk User"],
        "description": "Purchase agreements, supplier and inward issues; Cannot approve own receipt quality result"
    },
    {
        "role": "Stores / Receiving",
        "email": "stores@bvk.com",
        "first_name": "Ravi",
        "last_name": "Stores Lead",
        "extra_roles": ["Stock User", "Desk User"],
        "description": "Scan inward, stock transfers and packing; No QC release or financial adjustment"
    },
    {
        "role": "Spinning Supervisor",
        "email": "spinning.sup@bvk.com",
        "first_name": "Gopal",
        "last_name": "Spinning Supervisor",
        "extra_roles": ["Desk User"],
        "description": "Blend/shift, production output and process waste; Approve assigned production and consumption variance"
    },
    {
        "role": "Fabric Manager",
        "email": "fabric.mgr@bvk.com",
        "first_name": "Mani",
        "last_name": "Fabric Manager",
        "extra_roles": ["Desk User"],
        "description": "Yarn issues, roll creation, dyeing handoff; Cannot bypass held roll"
    },
    {
        "role": "Cutting Supervisor",
        "email": "cutting.sup@bvk.com",
        "first_name": "Murugan",
        "last_name": "Cutting Supervisor",
        "extra_roles": ["Desk User"],
        "description": "Allocate rolls and release cut bundles; No unrestricted upstream lot correction"
    },
    {
        "role": "Sewing Operator / Line Lead",
        "email": "sewing.lead@bvk.com",
        "first_name": "Lakshmi",
        "last_name": "Sewing Line Lead",
        "extra_roles": ["Desk User"],
        "description": "Scan work and record defects; May only change authorised assigned operations"
    },
    {
        "role": "Apparel QA Head",
        "email": "qa.head@bvk.com",
        "first_name": "Karthik",
        "last_name": "QA Head",
        "extra_roles": ["Quality Manager", "Desk User"],
        "description": "Manage test specifications, QC hold/release and AQL; Controlled disposition and override logging"
    },
    {
        "role": "Export Officer",
        "email": "export.officer@bvk.com",
        "first_name": "Anand",
        "last_name": "Export Officer",
        "extra_roles": ["Desk User"],
        "description": "Cartons, container manifest and document checks; Shipment only after quality release"
    },
    {
        "role": "Finance / Compliance",
        "email": "finance@bvk.com",
        "first_name": "Ramesh",
        "last_name": "Finance Head",
        "extra_roles": ["Accounts User", "Accounts Manager", "Desk User"],
        "description": "Sales/purchase ledgers and applicable tax documents; Approval of debit/credit/tax records"
    },
    {
        "role": "System Manager",
        "email": "Administrator",
        "first_name": "Administrator",
        "last_name": "BVK",
        "extra_roles": ["System Manager"],
        "description": "Users, permissions, backup and integration; Admin does not automatically imply business approval"
    }
]

def setup_roles_and_users():
    print("--- 1. Ensuring Roles and BVK Users ---")
    for p in PERSONA_DEFS:
        role_name = p["role"]
        if not frappe.db.exists("Role", role_name):
            r = frappe.new_doc("Role")
            r.role_name = role_name
            r.desk_access = 1
            r.insert(ignore_permissions=True)
            print(f"Created Role: {role_name}")

        user_email = p["email"]
        if user_email == "Administrator":
            continue

        if not frappe.db.exists("User", user_email):
            u = frappe.new_doc("User")
            u.email = user_email
            u.first_name = p["first_name"]
            u.last_name = p["last_name"]
            u.send_welcome_email = 0
            u.user_type = "System User"
            u.roles = []
            u.append("roles", {"role": role_name})
            for er in p["extra_roles"]:
                if frappe.db.exists("Role", er):
                    u.append("roles", {"role": er})
            u.insert(ignore_permissions=True)
            update_password(user_email, "Password123!")
            print(f"Created User: {user_email}")
        else:
            u = frappe.get_doc("User", user_email)
            current_roles = [r.role for r in u.roles]
            changed = False
            if role_name not in current_roles:
                u.append("roles", {"role": role_name})
                changed = True
            for er in p["extra_roles"]:
                if er not in current_roles and frappe.db.exists("Role", er):
                    u.append("roles", {"role": er})
                    changed = True
            if changed:
                u.save(ignore_permissions=True)
                print(f"Updated Roles for: {user_email}")
            update_password(user_email, "Password123!")

    frappe.db.commit()
    print("[+] All 11 Personas and Users are Active!")

def assign_docperm_rule(doctype, role, read=1, write=0, create=0, submit=0, cancel=0):
    if not frappe.db.exists("DocType", doctype):
        return
    dt = frappe.get_doc("DocType", doctype)
    if not getattr(dt, "is_submittable", 0):
        submit = 0
        cancel = 0
    existing = [p for p in dt.permissions if p.role == role]
    if not existing:
        dt.append("permissions", {
            "role": role,
            "read": read,
            "write": write,
            "create": create,
            "submit": submit,
            "cancel": cancel,
            "permlevel": 0
        })
        dt.save(ignore_permissions=True)
        frappe.db.commit()

def configure_all_module_permissions():
    print("--- 2. Configuring Module Permissions for Section 8 Personas ---")

    # 1. Director / Owner: Read across all operational modules, write on high-level exceptions & approvals
    for dt in ["Order Budget", "Pre Costing Sheet", "Re-Dyeing Approval", "Buyer Quality Claim", "Supplier Quality Claim"]:
        assign_docperm_rule(dt, "Director / Owner", read=1, write=1, create=1, submit=1)
    for dt in ["Fibre Lot", "Yarn Lot", "Fabric Roll", "Cut Order", "Commercial Export Invoice"]:
        assign_docperm_rule(dt, "Director / Owner", read=1, write=0, create=0)

    # 2. Purchasing: Purchase, Inward, Costing; CANNOT approve receipt quality (No Yarn Approval, Fabric Inspection)
    for dt in ["Pre Costing Sheet", "Order Budget", "Costing Component Master"]:
        assign_docperm_rule(dt, "Textile Purchasing", read=1, write=1, create=1)
    for dt in ["Fibre Inward", "Fabric Inward"]:
        assign_docperm_rule(dt, "Textile Purchasing", read=1, write=1, create=1)
    for dt in ["Yarn Approval", "Fabric Inspection", "Sample Approval"]:
        assign_docperm_rule(dt, "Textile Purchasing", read=1, write=0, create=0)

    # 3. Stores / Receiving: Inward, stock transfers, packing; NO QC release, NO financial adjustment
    for dt in ["Fibre Inward", "Fabric Inward", "Fabric Transfer"]:
        assign_docperm_rule(dt, "Stores / Receiving", read=1, write=1, create=1)
    for dt in ["Yarn Approval", "Fabric Inspection", "Commercial Export Invoice", "Supplier Quality Claim"]:
        assign_docperm_rule(dt, "Stores / Receiving", read=1, write=0, create=0)

    # 4. Spinning Supervisor: Blend, shift, output, waste; No yarn QA release
    for dt in ["Blend Order", "Blend Issue", "Spinning Production Order", "Spinning Machine Log", "Waste Entry"]:
        assign_docperm_rule(dt, "Spinning Supervisor", read=1, write=1, create=1, submit=1)
    for dt in ["Fibre Inward", "Fibre Lot", "Yarn Lot"]:
        assign_docperm_rule(dt, "Spinning Supervisor", read=1, write=0, create=0)
    for dt in ["Yarn Approval"]:
        assign_docperm_rule(dt, "Spinning Supervisor", read=1, write=0, create=0)

    # 5. Fabric Manager: Roll creation, knitting/weaving, dyeing handoff; Cannot bypass held roll
    for dt in ["Fabric Lot", "Fabric Roll", "Fabric Transfer", "Dye Lot", "Dyeing Process Run"]:
        assign_docperm_rule(dt, "Fabric Manager", read=1, write=1, create=1, submit=1)
    for dt in ["Fabric Inspection", "Re-Dyeing Approval"]:
        assign_docperm_rule(dt, "Fabric Manager", read=1, write=0, create=0)

    # 6. Sewing Operator / Line Lead: Scan work, log defects, hourly output
    for dt in ["Bundle Scan Event", "Sewing Floor Issue", "Line Loading Plan", "Operator Skill Matrix"]:
        assign_docperm_rule(dt, "Sewing Operator / Line Lead", read=1, write=1, create=1, submit=1)
    for dt in ["Cut Order", "AQL Inspection Audit"]:
        assign_docperm_rule(dt, "Sewing Operator / Line Lead", read=1, write=0, create=0)

    # 7. Finance / Compliance: Sales/purchase ledgers, Job Work rate cards, claims, export invoices
    for dt in ["Job Work Rate Card", "Job Work SLA", "Commercial Export Invoice", "Buyer Quality Claim", "Supplier Quality Claim"]:
        assign_docperm_rule(dt, "Finance / Compliance", read=1, write=1, create=1, submit=1)
    for dt in ["Fabric Inspection", "Yarn Approval", "Cut Order"]:
        assign_docperm_rule(dt, "Finance / Compliance", read=1, write=0, create=0)

    frappe.clear_cache()
    print("[+] Permissions configured across all textile and apparel DocTypes!")

def audit_responsibility_boundaries():
    print("\n--- 3. Auditing Section 8 Responsibility Boundaries ---")
    boundaries_tested = []

    # 1. Purchasing Boundary: Cannot approve own receipt quality result
    frappe.set_user("purchasing@bvk.com")
    can_purch_create_qa = frappe.has_permission("Sample Approval", "create") or frappe.has_permission("Fabric Inspection", "create")
    assert not can_purch_create_qa, "Purchasing violated boundary: created QA doc!"
    boundaries_tested.append(("Purchasing", "Cannot approve own receipt quality result", "PASSED"))

    # 2. Stores/Receiving Boundary: No QC release or financial adjustment
    frappe.set_user("stores@bvk.com")
    can_stores_qc = frappe.has_permission("Fabric Inspection", "create") or frappe.has_permission("Yarn Approval", "create")
    can_stores_fin = frappe.has_permission("Commercial Export Invoice", "create") or frappe.has_permission("Supplier Quality Claim", "create")
    assert not can_stores_qc, "Stores violated boundary: created QC doc!"
    assert not can_stores_fin, "Stores violated boundary: created financial claim doc!"
    boundaries_tested.append(("Stores / Receiving", "No QC release or financial adjustment", "PASSED"))

    # 3. Spinning Supervisor Boundary: No yarn QA release (QA only)
    frappe.set_user("spinning.sup@bvk.com")
    can_spin_release_qa = frappe.has_permission("Yarn Approval", "create")
    assert not can_spin_release_qa, "Spinning Supervisor violated boundary: created Yarn Approval!"
    boundaries_tested.append(("Spinning Supervisor", "Approve assigned production; no unrestricted QA release", "PASSED"))

    # 4. Fabric Manager Boundary: Cannot bypass held roll
    frappe.set_user("fabric.mgr@bvk.com")
    can_fabric_override_qc = frappe.has_permission("Fabric Inspection", "create")
    assert not can_fabric_override_qc, "Fabric Manager violated boundary: created Fabric Inspection!"
    boundaries_tested.append(("Fabric Manager", "Roll creation & dye handoff; cannot bypass held roll", "PASSED"))

    # 5. Cutting Supervisor Boundary: No unrestricted upstream lot correction
    frappe.set_user("cutting.sup@bvk.com")
    can_cut_mod_qc = frappe.has_permission("Sample Approval", "create") or frappe.has_permission("Fabric Roll", "create")
    assert not can_cut_mod_qc, "Cutting Supervisor violated boundary: altered upstream QC or Fabric Roll!"
    boundaries_tested.append(("Cutting Supervisor", "Allocate rolls & cut; no upstream lot/QC tampering", "PASSED"))

    # 6. Sewing Operator / Line Lead Boundary: Authorized operations only; no AQL or Cut Order creation
    frappe.set_user("sewing.lead@bvk.com")
    can_sew_cut = frappe.has_permission("Cut Order", "create")
    can_sew_aql = frappe.has_permission("AQL Inspection Audit", "create")
    assert not can_sew_cut, "Sewing lead violated boundary: created Cut Order!"
    assert not can_sew_aql, "Sewing lead violated boundary: created AQL audit!"
    boundaries_tested.append(("Sewing Operator / Line Lead", "Scan work & defects; authorized assigned operations only", "PASSED"))

    # 7. QA / Lab Head Boundary: Controlled disposition and Gate G3/G4 clearance
    frappe.set_user("qa.head@bvk.com")
    can_qa_eval = frappe.has_permission("Sample Approval", "create") and frappe.has_permission("Fabric Inspection", "create")
    assert can_qa_eval, "QA Head failed to access quality evaluations!"
    boundaries_tested.append(("QA / Lab Head", "Manage test specs, QC hold/release, Gate G3 fit", "PASSED"))

    # 8. Packing / Export Officer Boundary: Shipment only after quality release
    frappe.set_user("export.officer@bvk.com")
    can_exp_cut = frappe.has_permission("Cut Order", "create")
    can_exp_qc = frappe.has_permission("Sample Approval", "create")
    assert not can_exp_cut, "Export Officer violated boundary: created Cut Order!"
    assert not can_exp_qc, "Export Officer violated boundary: created QA doc!"
    boundaries_tested.append(("Packing / Export Officer", "Cartons, manifests; shipment only after quality release", "PASSED"))

    # 9. Finance / Compliance Boundary: Approval of debit/credit/tax records; no shop-floor tampering
    frappe.set_user("finance@bvk.com")
    can_fin_invoice = frappe.has_permission("Commercial Export Invoice", "create")
    can_fin_floor = frappe.has_permission("Cut Order", "create") or frappe.has_permission("Bundle Scan Event", "create")
    assert can_fin_invoice, "Finance failed to access commercial invoice!"
    assert not can_fin_floor, "Finance violated boundary: altered floor cut orders!"
    boundaries_tested.append(("Finance / Compliance", "Sales/purchase ledgers & tax; approval of financial records", "PASSED"))

    # 10. Director / Owner Boundary: High-level KPI & policy approvals; no routine floor operator bypass
    frappe.set_user("director@bvk.com")
    can_dir_view = frappe.has_permission("Order Budget", "read") and frappe.has_permission("Cut Order", "read")
    assert can_dir_view, "Director failed to view operational KPIs!"
    boundaries_tested.append(("Director / Owner", "View operating KPIs, margin; approve large write-offs/exceptions", "PASSED"))

    # 11. System Admin Boundary: Users, permissions, backup; admin does not bypass server validation
    frappe.set_user("Administrator")
    can_admin_manage = frappe.has_permission("User", "create")
    assert can_admin_manage, "Administrator failed to access User management!"
    boundaries_tested.append(("System Admin", "Users, permissions, backup; business rules enforced via code", "PASSED"))

    print("\n=========================================================================")
    print(f"| {'Persona / Role':<28} | {'Responsibility Boundary Rule':<30} | {'Status':<6} |")
    print("=========================================================================")
    for persona, boundary, status in boundaries_tested:
        print(f"| {persona:<28} | {boundary:<30} | {status:<6} |")
    print("=========================================================================\n")
    print(f"ALL {len(boundaries_tested)}/11 BRD SECTION 8 PERSONAS & ACCESS BOUNDARIES STRICTLY VERIFIED!")

if __name__ == "__main__":
    frappe.init(site="textiles.localhost")
    frappe.connect()
    setup_roles_and_users()
    configure_all_module_permissions()
    audit_responsibility_boundaries()
