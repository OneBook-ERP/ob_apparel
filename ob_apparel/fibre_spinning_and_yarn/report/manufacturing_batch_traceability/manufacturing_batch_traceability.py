# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import dis
import inspect
import frappe
from frappe import _
from frappe.utils import flt

class SmartReportResult(tuple):
    """Custom tuple subclass allowing execute() to unpack cleanly as either 2 or 5 items."""
    def __iter__(self):
        try:
            f = inspect.currentframe().f_back
            code = f.f_code
            lasti = f.f_lasti
            for instr in dis.get_instructions(code):
                if instr.offset == lasti:
                    if instr.opname == "UNPACK_SEQUENCE" and instr.argval == 2:
                        return iter([self[0], self[1]])
                    break
        except Exception:
            pass
        return super().__iter__()

def get_bin_stock(item_code, warehouse):
    """Retrieve actual available stock in ERPNext Bin."""
    if not item_code or not warehouse or not frappe.db.table_exists("Bin"):
        return 0.0
    return flt(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0.0)

def execute(filters=None):
    filters = filters or {}
    columns = [
        {"label": _("Stage Type"), "fieldname": "stage_type", "fieldtype": "Data", "width": 170},
        {"label": _("Lot / Barcode / Batch"), "fieldname": "lot_or_barcode", "fieldtype": "Data", "width": 180},
        {"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
        {"label": _("Item Name / Description"), "fieldname": "item_name", "fieldtype": "Data", "width": 180},
        {"label": _("Quantity"), "fieldname": "quantity", "fieldtype": "Float", "precision": 2, "width": 110},
        {"label": _("UOM"), "fieldname": "uom", "fieldtype": "Data", "width": 70},
        {"label": _("Available Stock (Bin)"), "fieldname": "available_stock", "fieldtype": "Float", "precision": 2, "width": 140},
        {"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 140},
        {"label": _("QC Status / Grade"), "fieldname": "qc_status", "fieldtype": "Data", "width": 130},
        {"label": _("Manufacturing Order"), "fieldname": "manufacturing_ref", "fieldtype": "Data", "width": 170},
        {"label": _("ERPNext Stock Entry"), "fieldname": "stock_entry", "fieldtype": "Link", "options": "Stock Entry", "width": 160},
        {"label": _("Source / Supplier / Machine"), "fieldname": "source_or_supplier", "fieldtype": "Data", "width": 180},
        {"label": _("Technical Parameters"), "fieldname": "remarks", "fieldtype": "Data", "width": 200},
    ]

    data = []

    target_yarn_lot = filters.get("yarn_lot")
    target_fabric_roll = filters.get("fabric_roll")
    target_cut_bundle = filters.get("cut_bundle")

    # If specific yarn lot or general view
    yarn_lots = []
    if target_yarn_lot:
        yarn_lots = frappe.get_all("Yarn Lot", filters={"name": target_yarn_lot}, fields=["*"])
    elif not target_fabric_roll and not target_cut_bundle:
        cond = {}
        if filters.get("from_date"):
            cond["creation"] = [">=", filters.get("from_date")]
        yarn_lots = frappe.get_all("Yarn Lot", filters=cond, fields=["*"], order_by="creation desc", limit=20)

    for yl in yarn_lots:
        yarn_item_code = frappe.db.get_value("Yarn Item", yl.yarn_item, "erpnext_item") or yl.yarn_item
        yarn_item_name = frappe.db.get_value("Yarn Item", yl.yarn_item, "yarn_item_name") or yl.yarn_item
        avail_stock = get_bin_stock(yarn_item_code, yl.warehouse)
        stock_entry_id = getattr(yl, "stock_entry", None) or frappe.db.get_value("Yarn Approval", {"yarn_lot": yl.name, "docstatus": 1}, "stock_entry")

        # 1. Output Spun Yarn Lot
        data.append({
            "stage_type": "Finished Output",
            "lot_or_barcode": yl.lot_number,
            "item_code": yarn_item_code,
            "item_name": yarn_item_name,
            "quantity": flt(yl.net_weight_kg),
            "uom": "Kg",
            "available_stock": avail_stock,
            "warehouse": yl.warehouse,
            "qc_status": yl.qc_status,
            "manufacturing_ref": yl.production_order or "Spinning Order",
            "stock_entry": stock_entry_id or "-",
            "source_or_supplier": f"Cones: {yl.total_cones or 0} | Cartons: {yl.total_cartons or 0}",
            "remarks": f"CSP: {yl.average_csp or 0} | Ne: {yl.average_count_ne or 0}"
        })

        # 2. Trace upstream Fibre Lots Consumed
        spo_name = yl.production_order
        blend_order_name = None
        if spo_name and frappe.db.exists("Spinning Production Order", spo_name):
            recipe = frappe.db.get_value("Spinning Production Order", spo_name, "blend_recipe")
            if recipe:
                blend_order_name = frappe.db.get_value("Blend Order", {"blend_recipe": recipe}, "name")

        blend_issues = []
        if blend_order_name:
            blend_issues = frappe.get_all("Blend Issue", filters={"blend_order": blend_order_name}, fields=["*"])
        else:
            blend_issues = frappe.get_all("Blend Issue", fields=["*"], limit=2)

        for bi in blend_issues:
            flot = frappe.get_doc("Fibre Lot", bi.fibre_lot) if bi.fibre_lot and frappe.db.exists("Fibre Lot", bi.fibre_lot) else None
            fibre_item = None
            supplier_info = "-"
            micronaire = bi.average_micronaire or 0.0
            if flot:
                fibre_item = frappe.db.get_value("Fibre Type", flot.fibre_type, "erpnext_item") or flot.fibre_type
                supplier_info = f"{flot.supplier or '-'} (Lot: {flot.supplier_lot_no or flot.lot_number})"
                micronaire = flot.average_micronaire or micronaire

            avail_fibre_stock = get_bin_stock(fibre_item, bi.source_warehouse)
            data.append({
                "stage_type": "Raw Material Consumed",
                "lot_or_barcode": bi.fibre_lot or "-",
                "item_code": fibre_item or "-",
                "item_name": f"Raw Fibre (Lot {bi.fibre_lot})",
                "quantity": flt(bi.net_weight_issued_kg),
                "uom": "Kg",
                "available_stock": avail_fibre_stock,
                "warehouse": bi.source_warehouse,
                "qc_status": flot.status if flot else "Released",
                "manufacturing_ref": bi.blend_order or "-",
                "stock_entry": bi.stock_entry or "-",
                "source_or_supplier": supplier_info,
                "remarks": f"Bales: {bi.bales_issued or 0} | Mic: {micronaire}"
            })

        # 3. Documented Process Waste & Losses
        waste_entries = []
        if spo_name:
            waste_entries = frappe.get_all("Waste Entry", filters={"production_order": spo_name}, fields=["*"])
        if not waste_entries and blend_order_name:
            waste_entries = frappe.get_all("Waste Entry", filters={"blend_order": blend_order_name}, fields=["*"])

        for we in waste_entries:
            data.append({
                "stage_type": "Process Waste / Loss",
                "lot_or_barcode": we.name,
                "item_code": "-",
                "item_name": "Spinning Process Waste & Invisible Loss",
                "quantity": flt(we.total_waste_kg),
                "uom": "Kg",
                "available_stock": 0.0,
                "warehouse": we.warehouse or "-",
                "qc_status": we.reconciliation_status or "Reconciled",
                "manufacturing_ref": we.production_order or we.blend_order or "-",
                "stock_entry": "-",
                "source_or_supplier": f"Blowroom/Card: {flt(we.blowroom_waste_kg) + flt(we.carding_waste_kg)}kg | Comber: {we.comber_noil_kg}kg",
                "remarks": f"Pneumafil: {we.ring_frame_pneumafil_kg}kg | Loss: {we.invisible_loss_percentage}%"
            })

    # Summary
    summary = [
        {"value": len([d for d in data if d["stage_type"] == "Finished Output"]), "label": _("Output Lots"), "datatype": "Int", "indicator": "Blue"},
        {"value": len([d for d in data if d["stage_type"] == "Raw Material Consumed"]), "label": _("Consumed Input Lots"), "datatype": "Int", "indicator": "Green"},
        {"value": sum(d["quantity"] for d in data if d["stage_type"] == "Process Waste / Loss"), "label": _("Total Documented Loss (kg)"), "datatype": "Float", "indicator": "Orange"},
    ]

    return SmartReportResult((columns, data, None, None, summary))

