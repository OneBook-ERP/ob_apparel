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
    
    if doctype in ["Fibre Type", "Yarn Item", "Fabric Item"] and frappe.db.table_exists(doctype):
        item = frappe.db.get_value(doctype, docname, "erpnext_item")
        if item and frappe.db.exists("Item", item):
            return item
        if frappe.db.exists("Item", docname):
            return docname

    # Check direct Item existence by name or code
    if frappe.db.exists("Item", docname):
        return docname

    # Domain smart fallback
    if doctype == "Fibre Type":
        # Search for raw material fibre item
        match = frappe.db.get_value("Item", {"item_code": ["like", "%COTTON%"], "is_stock_item": 1}, "name")
        if not match:
            match = frappe.db.get_value("Item", {"item_code": ["like", "%FIB%"], "is_stock_item": 1}, "name")
        if not match:
            match = frappe.db.get_value("Item", {"item_group": "Raw Material", "is_stock_item": 1}, "name")
        if match:
            return match

    elif doctype == "Fabric Item":
        match = frappe.db.get_value("Item", {"item_code": ["like", "%FAB%"], "is_stock_item": 1}, "name")
        if match:
            return match

    elif doctype == "Yarn Item":
        match = frappe.db.get_value("Item", {"item_code": ["like", "%YRN%"], "is_stock_item": 1}, "name")
        if match:
            return match
            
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

    # Ponytail batch pre-fetch: eliminate N+1 queries for items and warehouses
    raw_codes = list({it.get("item_code") for it in items if it.get("item_code")})
    item_map = {d.name: d for d in frappe.get_all("Item", filters={"name": ["in", raw_codes]}, fields=["name", "valuation_rate", "has_batch_no", "stock_uom"])} if raw_codes else {}

    wh_list = list({it.get("s_warehouse") or it.get("t_warehouse") for it in items if (it.get("s_warehouse") or it.get("t_warehouse"))})
    wh_map = {d.name: d.company for d in frappe.get_all("Warehouse", filters={"name": ["in", wh_list]}, fields=["name", "company"])} if wh_list else {}

    # Filter out items where item_code is not a valid ERPNext Item
    valid_items = []
    for it in items:
        code = it.get("item_code")
        item_info = item_map.get(code)
        if code and item_info:
            # Ensure basic rate is set
            rate = flt(it.get("basic_rate") or it.get("valuation_rate")) or flt(item_info.valuation_rate) or 100.0

            is_fg = 1 if it.get("is_finished_item") or (
                it.get("t_warehouse") and not it.get("s_warehouse") and stock_entry_type in ["Manufacture", "Repack"] and not it.get("is_scrap_item")
            ) else 0

            batch_val = it.get("batch_no")
            if batch_val:
                # Ensure the item is configured for batch tracking before assigning batch
                if item_info.has_batch_no:
                    batch_val = ensure_erpnext_batch(code, batch_val)
                    if not frappe.db.exists("Batch", batch_val):
                        batch_val = None
                else:
                    batch_val = None

            valid_items.append({
                "item_code": code,
                "qty": flt(it.get("qty")),
                "s_warehouse": it.get("s_warehouse"),
                "t_warehouse": it.get("t_warehouse"),
                "batch_no": batch_val,
                "basic_rate": rate,
                "allow_zero_valuation_rate": 0,
                "is_finished_item": is_fg,
                "is_scrap_item": 1 if it.get("is_scrap_item") else 0,
                "uom": it.get("uom") or item_info.stock_uom or "Kg",
                "conversion_factor": 1.0,
                "cost_center": it.get("cost_center")
            })

    if not valid_items:
        return None

    if not company:
        # Resolve company directly from warehouse
        for vit in valid_items:
            wh = vit.get("s_warehouse") or vit.get("t_warehouse")
            if wh and wh in wh_map:
                company = wh_map[wh]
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

def record_primary_fibre_extrusion_entry(feedstock_items, output_fibre_item, output_qty, output_lot, target_warehouse, company=None, remarks=None):
    """
    Records Primary Man-Made Fibre Manufacturing (Route 3):
    Consumes polymer chips, delustrants (TiO2), spin finishes, and optional dope-dyeing masterbatch.
    Produces staple fibre bales with output lot into target warehouse.
    """
    stock_items = []
    for row in feedstock_items:
        stock_items.append({
            "item_code": row.get("item_code"),
            "qty": flt(row.get("qty")),
            "s_warehouse": row.get("s_warehouse"),
            "batch_no": row.get("batch_no"),
            "basic_rate": row.get("basic_rate")
        })

    stock_items.append({
        "item_code": output_fibre_item,
        "qty": flt(output_qty),
        "t_warehouse": target_warehouse,
        "batch_no": output_lot,
        "is_finished_item": 1
    })

    return create_stock_entry(
        stock_entry_type="Manufacture",
        items=stock_items,
        company=company,
        remarks=remarks or f"Primary Man-Made Fibre Extrusion -> Lot {output_lot}"
    )

def cancel_stock_entry(stock_entry_name):
    """Safely cancel standard ERPNext Stock Entry and reverse Stock Ledger Entries."""
    if not stock_entry_name or not frappe.db.exists("Stock Entry", stock_entry_name):
        return

    se = frappe.get_doc("Stock Entry", stock_entry_name)
    if se.docstatus == 1:
        se.cancel()
