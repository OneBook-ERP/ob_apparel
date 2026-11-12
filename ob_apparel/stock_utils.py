# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt, nowdate

def get_default_company():
    """Retrieve default company safely from Global Defaults or first available company."""
    comp = frappe.db.get_single_value("Global Defaults", "default_company")
    if not comp:
        comp = frappe.db.get_value("Company", {}, "name")
    return comp

def resolve_erpnext_item(doctype, docname):
    """
    Resolve ERPNext standard Item code for a given textile master:
    - Fibre Type -> erpnext_item or matching Item
    - Yarn Item -> erpnext_item or matching Item
    - Fabric Item -> erpnext_item or matching Item
    """
    if not docname:
        return None
    
    if doctype in ["Fibre Type", "Yarn Item", "Fabric Item"]:
        item = frappe.db.get_value(doctype, docname, "erpnext_item")
        if item and frappe.db.exists("Item", item):
            return item
        if frappe.db.exists("Item", docname):
            return docname
            
    return None

def ensure_erpnext_batch(item_code, batch_id):
    """Ensure ERPNext Batch record exists for batch-tracked items or text lots."""
    if not batch_id or not item_code:
        return None
    
    if frappe.db.exists("Batch", batch_id):
        return batch_id

    if frappe.db.exists("Item", item_code):
        try:
            b = frappe.get_doc({
                "doctype": "Batch",
                "batch_id": batch_id,
                "item": item_code
            })
            b.insert(ignore_permissions=True)
            return b.name
        except Exception:
            return None
    return None

def create_stock_entry(stock_entry_type, items, company=None, posting_date=None, remarks=None, do_not_submit=False):
    """
    Zero-Core standard ERPNext Stock Entry creator:
    Creates and optionally submits a standard Stock Entry using core ERPNext controller.
    Core ERPNext handles all Stock Ledger Entries (SLE), FIFO/moving avg valuation, and Bin updates.
    """
    if not items:
        return None

    # Filter out items where item_code is not a valid ERPNext Item
    valid_items = []
    for it in items:
        code = it.get("item_code")
        if code and frappe.db.exists("Item", code):
            # Ensure basic rate is set
            rate = flt(it.get("basic_rate") or it.get("valuation_rate"))
            if not rate:
                rate = flt(frappe.db.get_value("Item", code, "valuation_rate")) or 100.0

            is_fg = 1 if it.get("is_finished_item") or (
                it.get("t_warehouse") and not it.get("s_warehouse") and stock_entry_type in ["Manufacture", "Repack"] and not it.get("is_scrap_item")
            ) else 0

            batch_val = it.get("batch_no")
            if batch_val:
                batch_val = ensure_erpnext_batch(code, batch_val)
                if not frappe.db.exists("Batch", batch_val):
                    batch_val = None

            valid_items.append({
                "item_code": code,
                "qty": flt(it.get("qty")),
                "s_warehouse": it.get("s_warehouse"),
                "t_warehouse": it.get("t_warehouse"),
                "batch_no": batch_val,
                "basic_rate": rate,
                "allow_zero_valuation_rate": 1,
                "is_finished_item": is_fg,
                "is_scrap_item": 1 if it.get("is_scrap_item") else 0,
                "uom": it.get("uom") or frappe.db.get_value("Item", code, "stock_uom") or "Kg",
                "conversion_factor": 1.0,
                "cost_center": it.get("cost_center")
            })

    if not valid_items:
        return None

    if not company:
        # Resolve company directly from warehouse
        for vit in valid_items:
            wh = vit.get("s_warehouse") or vit.get("t_warehouse")
            if wh:
                company = frappe.db.get_value("Warehouse", wh, "company")
                if company:
                    break
        if not company:
            company = get_default_company()

    se = frappe.get_doc({
        "doctype": "Stock Entry",
        "stock_entry_type": stock_entry_type,
        "company": company,
        "posting_date": posting_date or nowdate(),
        "remarks": remarks or _("Auto-generated OneBook stock transaction"),
        "items": valid_items
    })

    se.insert(ignore_permissions=True)
    if not do_not_submit:
        se.submit()

    return se

def cancel_stock_entry(stock_entry_name):
    """Safely cancel standard ERPNext Stock Entry and reverse Stock Ledger Entries."""
    if not stock_entry_name or not frappe.db.exists("Stock Entry", stock_entry_name):
        return

    se = frappe.get_doc("Stock Entry", stock_entry_name)
    if se.docstatus == 1:
        se.cancel()
