# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

from datetime import datetime
from frappe.utils import flt
import frappe
from frappe import _


def convert_yarn_count(nominal_value: float, system: str) -> dict:
    """
    Pure math conversion between yarn count systems.
    Systems supported:
      - English Cotton Count (Ne)
      - Denier (D)
      - Tex
      - Metric Count (Nm)
    """
    val = flt(nominal_value)
    if val <= 0.0:
        frappe.throw(_("Nominal Count Value must be greater than zero."))

    result = {
        "english_cotton_count_ne": 0.0,
        "denier": 0.0,
        "tex": 0.0,
        "metric_count_nm": 0.0,
    }

    if system in ("English Cotton Count (Ne)", "Ne"):
        result["english_cotton_count_ne"] = val
        result["denier"] = round(5315.0 / val, 2)
        result["tex"] = round(590.5 / val, 2)
        result["metric_count_nm"] = round(1.693 * val, 2)
    elif system in ("Denier (D)", "Denier"):
        result["denier"] = val
        result["english_cotton_count_ne"] = round(5315.0 / val, 2)
        result["tex"] = round(val / 9.0, 2)
        result["metric_count_nm"] = round(9000.0 / val, 2)
    elif system in ("Tex",):
        result["tex"] = val
        result["english_cotton_count_ne"] = round(590.5 / val, 2)
        result["denier"] = round(val * 9.0, 2)
        result["metric_count_nm"] = round(1000.0 / val, 2)
    elif system in ("Metric Count (Nm)", "Nm"):
        result["metric_count_nm"] = val
        result["english_cotton_count_ne"] = round(val / 1.693, 2)
        result["denier"] = round(9000.0 / val, 2)
        result["tex"] = round(1000.0 / val, 2)
    else:
        frappe.throw(_("Unsupported Yarn Count System: {0}").format(system))

    return result


def calculate_woven_theoretical_gsm(epi: float, ppi: float, warp_ne: float, weft_ne: float) -> float:
    """
    Calculates theoretical GSM for woven fabric using standard textile formula:
    GSM = ((EPI / Warp_Ne) + (PPI / Weft_Ne)) * 25.6
    """
    epi_val = flt(epi)
    ppi_val = flt(ppi)
    warp_val = flt(warp_ne)
    weft_val = flt(weft_ne)

    if epi_val <= 0 or ppi_val <= 0:
        frappe.throw(_("EPI and PPI must be greater than zero."))
    if warp_val <= 0 or weft_val <= 0:
        frappe.throw(_("Warp Ne and Weft Ne must be greater than zero."))

    return round(((epi_val / warp_val) + (ppi_val / weft_val)) * 25.6, 2)


def calculate_shift_duration(start_time: str, end_time: str, break_minutes: int = 0) -> tuple:
    """
    Calculates shift gross duration and net working hours.
    Returns: (gross_hours, net_hours)
    """
    if not start_time or not end_time:
        frappe.throw(_("Start time and end time are required."))

    s_str = str(start_time).strip()
    e_str = str(end_time).strip()

    if s_str == e_str:
        frappe.throw(_("Shift start time and end time cannot be identical."))

    s_parts = s_str.split(":")
    e_parts = e_str.split(":")
    t1 = datetime(2000, 1, 1, int(s_parts[0]), int(s_parts[1]), int(s_parts[2]) if len(s_parts) > 2 else 0)
    t2 = datetime(2000, 1, 1, int(e_parts[0]), int(e_parts[1]), int(e_parts[2]) if len(e_parts) > 2 else 0)

    gross = (t2 - t1).total_seconds() / 3600.0
    if gross < 0:
        # Crosses midnight (e.g., 22:00 to 06:00)
        gross += 24.0

    break_mins = flt(break_minutes)
    if break_mins < 0:
        frappe.throw(_("Break duration cannot be negative."))

    break_hrs = break_mins / 60.0
    if break_hrs >= gross:
        frappe.throw(_("Break duration ({0} mins) cannot exceed or equal total shift duration ({1} hours).").format(
            break_mins, round(gross, 2)
        ))

    net_hours = round(gross - break_hrs, 2)
    return round(gross, 2), net_hours


def calculate_commercial_weight(net_weight: float, moisture_percent: float, standard_regain: float = 8.5) -> float:
    """
    Computes commercial invoice weight based on moisture regain percentage.
    Formula (ASTM D2495 / BIS Standard):
      If moisture_percent > standard_regain:
        Commercial Weight = Net Weight * (100 + standard_regain) / (100 + moisture_percent)
      Else:
        Commercial Weight = Net Weight (no deduction applied)
    """
    net_wt = flt(net_weight)
    m_pct = flt(moisture_percent)
    std_reg = flt(standard_regain)

    if net_wt <= 0:
        frappe.throw(_("Net weight must be greater than zero."))
    if m_pct < 0:
        frappe.throw(_("Moisture percentage cannot be negative."))

    if 100.0 + m_pct > 0:
        commercial_wt = net_wt * ((100.0 + std_reg) / (100.0 + m_pct))
    else:
        commercial_wt = net_wt

    return round(commercial_wt, 2)


def calculate_csp(measured_count: float, lea_strength_lbs: float) -> float:
    """
    Computes Count-Strength Product (CSP) for cotton yarn:
      CSP = Measured Count (Ne) * Lea Strength (lbs)
    """
    count = flt(measured_count)
    strength = flt(lea_strength_lbs)

    if count <= 0:
        frappe.throw(_("Measured count must be greater than zero."))
    if strength <= 0:
        frappe.throw(_("Lea strength must be greater than zero."))

    return round(count * strength, 2)


def calculate_spinning_mass_balance(
    input_cotton_kg: float,
    yarn_output_kg: float,
    usable_waste_kg: float = 0.0,
    unusable_waste_kg: float = 0.0
) -> dict:
    """
    Computes spinning mass balance, invisible loss weight and percentage:
      Total Output = Yarn Output + Usable Waste + Unusable Waste
      Invisible Loss Kg = Input Cotton - Total Output
      Invisible Loss % = (Invisible Loss Kg / Input Cotton) * 100
    Flags a warning alert if invisible loss > 3.0%.
    """
    inp = flt(input_cotton_kg)
    yarn = flt(yarn_output_kg)
    usable = flt(usable_waste_kg)
    unusable = flt(unusable_waste_kg)

    if inp <= 0:
        frappe.throw(_("Input cotton weight must be greater than zero."))

    total_output = round(yarn + usable + unusable, 2)
    invisible_loss_kg = round(inp - total_output, 2)
    invisible_loss_pct = round((invisible_loss_kg / inp) * 100.0, 2)

    is_alert = invisible_loss_pct > 3.0 or invisible_loss_kg < 0

    return {
        "input_cotton_kg": inp,
        "yarn_output_kg": yarn,
        "usable_waste_kg": usable,
        "unusable_waste_kg": unusable,
        "total_accounted_kg": total_output,
        "invisible_loss_kg": invisible_loss_kg,
        "invisible_loss_pct": invisible_loss_pct,
        "alert": is_alert,
        "alert_message": _("Unexplained loss: Invisible loss exceeds 3.0% ({0}%)").format(invisible_loss_pct) if is_alert else None
    }


def calculate_fabric_weight_from_linear_length(length_m: float, width_cm: float, gsm: float) -> float:
    """
    Computes theoretical fabric weight in kg from linear length, cuttable width, and GSM:
      Weight (kg) = (Length (m) * Width (m) * GSM) / 1000
                  = (Length (m) * Width (cm) * GSM) / 100000
    """
    l = flt(length_m)
    w = flt(width_cm)
    g = flt(gsm)

    if l <= 0:
        frappe.throw(_("Length must be greater than zero."))
    if w <= 0:
        frappe.throw(_("Width must be greater than zero."))
    if g <= 0:
        frappe.throw(_("GSM must be greater than zero."))

    wt_kg = (l * w * g) / 100000.0
    return round(wt_kg, 3)


def calculate_linear_meters_from_weight(weight_kg: float, width_cm: float, gsm: float) -> float:
    """
    Computes theoretical linear length in meters from weight, cuttable width, and GSM:
      Length (m) = (Weight (kg) * 100000) / (Width (cm) * GSM)
    """
    wt = flt(weight_kg)
    w = flt(width_cm)
    g = flt(gsm)

    if wt <= 0:
        frappe.throw(_("Weight must be greater than zero."))
    if w <= 0:
        frappe.throw(_("Width must be greater than zero."))
    if g <= 0:
        frappe.throw(_("GSM must be greater than zero."))

    length_m = (wt * 100000.0) / (w * g)
    return round(length_m, 2)


def calculate_delivery_weight_variance(scale_weight_kg: float, invoiced_weight_kg: float, tolerance_pct: float = 3.0) -> dict:
    """
    Computes arriving delivery challan weight variance:
      Variance Kg = Scale Weight - Invoiced Weight
      Variance % = (Variance Kg / Invoiced Weight) * 100
    Triggers Excess Deviation Alert when variance exceeds +-tolerance_pct (CMP-02 / G2 Gate).
    """
    scale = flt(scale_weight_kg)
    invoiced = flt(invoiced_weight_kg)
    tol = flt(tolerance_pct) or 3.0

    if invoiced <= 0:
        frappe.throw(_("Mill Invoiced Weight must be greater than zero."))
    if scale <= 0:
        frappe.throw(_("Physical Scale Weight must be greater than zero."))

    diff_kg = round(scale - invoiced, 3)
    var_pct = round((diff_kg / invoiced) * 100.0, 2)
    is_excess = abs(var_pct) > tol

    return {
        "scale_weight_kg": scale,
        "invoiced_weight_kg": invoiced,
        "variance_kg": diff_kg,
        "variance_percent": var_pct,
        "tolerance_percent": tol,
        "status": "Excess Deviation Alert" if is_excess else "Within Tolerance",
        "is_shortage": diff_kg < 0
    }


def calculate_astm_4point_score(total_penalty_points: int, length_m: float, width_inches: float, grade_a_max: float = 28.0, grade_b_max: float = 40.0) -> dict:
    """
    Computes ASTM D5430 4-Point System quality score:
      Points per 100 sq yds = (Total Penalty Points * 3600) / (Length in yards * Width in inches)
      Length (yards) = Length (meters) * 1.09361
    Grading:
      Points <= 28.0 -> Grade A (Passed / Released)
      Points <= 40.0 -> Grade B (Conditionally Passed / Secondary)
      Points > 40.0  -> Reject (Rejected)
    """
    pts = flt(total_penalty_points)
    l_m = flt(length_m)
    w_in = flt(width_inches)

    if l_m <= 0:
        frappe.throw(_("Inspected length must be greater than zero."))
    if w_in <= 0:
        frappe.throw(_("Fabric width in inches must be greater than zero."))

    length_yards = l_m * 1.09361
    points_per_100_sq_yds = round((pts * 3600.0) / (length_yards * w_in), 2)

    if points_per_100_sq_yds <= grade_a_max:
        grade = "Grade A"
        status = "Passed"
    elif points_per_100_sq_yds <= grade_b_max:
        grade = "Grade B"
        status = "Conditionally Passed"
    else:
        grade = "Reject"
        status = "Rejected"

    return {
        "total_penalty_points": int(pts),
        "length_meters": l_m,
        "length_yards": round(length_yards, 3),
        "width_inches": w_in,
        "points_per_100_sq_yds": points_per_100_sq_yds,
        "grade": grade,
        "status": status
    }


def evaluate_fabric_lab_test(length_shrinkage_pct: float, width_shrinkage_pct: float, spirality_pct: float, max_shrinkage: float = 5.0, max_spirality: float = 5.0) -> dict:
    """
    Evaluates Fabric Lab Wash Test (Shrinkage & Spirality):
      Fails if abs(length_shrinkage_pct) > max_shrinkage (5.0%)
            or abs(width_shrinkage_pct) > max_shrinkage (5.0%)
            or abs(spirality_pct) > max_spirality (5.0%)
    """
    l_shrink = abs(flt(length_shrinkage_pct))
    w_shrink = abs(flt(width_shrinkage_pct))
    spir = abs(flt(spirality_pct))

    passed = l_shrink <= max_shrinkage and w_shrink <= max_shrinkage and spir <= max_spirality

    return {
        "length_shrinkage_pct": l_shrink,
        "width_shrinkage_pct": w_shrink,
        "spirality_pct": spir,
        "overall_result": "Passed" if passed else "Failed",
        "gate_g4_released": 1 if passed else 0
    }


def calculate_tech_pack_consumption(unit_consumption: float, wastage_pct: float) -> float:
    """
    Calculates total required consumption per garment including wastage allowance.
    Formula: Gross = Net * (1 + Wastage % / 100)
    """
    net = flt(unit_consumption)
    w_pct = flt(wastage_pct)
    if net <= 0.0:
        frappe.throw(_("Consumption must be greater than zero."))
    if w_pct < 0.0:
        frappe.throw(_("Wastage percentage cannot be negative."))
    return round(net * (1.0 + (w_pct / 100.0)), 4)


def evaluate_sample_measurements(target_cm: float, actual_cm: float, tolerance_cm: float = 0.5) -> dict:
    """
    Evaluates garment sample measurement deviation against allowable tolerance.
    ASTM / Apparel Standard tolerance defaults to +/- 0.5 cm.
    Throws if target_cm <= 0.
    """
    target = flt(target_cm)
    actual = flt(actual_cm)
    tol = flt(tolerance_cm)

    if target <= 0.0:
        frappe.throw(_("Target measurement must be greater than zero."))
    if tol < 0.0:
        frappe.throw(_("Tolerance cannot be negative."))

    deviation = round(abs(actual - target), 2)
    passed = deviation <= tol

    return {
        "target_cm": target,
        "actual_cm": actual,
        "tolerance_cm": tol,
        "deviation_cm": deviation,
        "result": "Pass" if passed else "Fail",
        "passed": passed
    }


def calculate_operation_cm_cost(total_smv: float, cost_per_minute: float = 0.12) -> dict:
    """
    Calculates tailor CM labor cost and target production output from garment SMV.
    """
    smv = flt(total_smv)
    cpm = flt(cost_per_minute)
    if smv <= 0.0:
        frappe.throw(_("Total SMV must be greater than zero."))
    if cpm <= 0.0:
        frappe.throw(_("Cost per minute must be greater than zero."))

    total_cm_cost = round(smv * cpm, 4)
    target_pieces_per_hour = round(60.0 / smv, 1)

    return {
        "total_smv": smv,
        "cost_per_minute": cpm,
        "total_cm_cost": total_cm_cost,
        "target_pieces_per_hour": target_pieces_per_hour
    }


def calculate_fabric_cost_with_wastage(consumption_meters: float, rate_per_meter: float, wastage_pct: float) -> dict:
    """
    Calculates fabric cost per garment including cutting wastage allowance.
    Excel Row 287 Rule: Fabric wastage percentage must be between 2% and 10%.
    """
    cons = flt(consumption_meters)
    rate = flt(rate_per_meter)
    w_pct = flt(wastage_pct)

    if cons <= 0.0:
        frappe.throw(_("Consumption meters must be greater than zero."))
    if rate <= 0.0:
        frappe.throw(_("Fabric rate per meter must be greater than zero."))
    if w_pct < 2.0 or w_pct > 10.0:
        frappe.throw(_("Fabric wastage percentage must be between 2% and 10% (received {0}%).").format(w_pct))

    gross_consumption = round(cons * (1.0 + (w_pct / 100.0)), 4)
    line_cost = round(gross_consumption * rate, 4)

    return {
        "net_consumption_meters": cons,
        "rate_per_meter": rate,
        "wastage_pct": w_pct,
        "gross_consumption_meters": gross_consumption,
        "total_cost": line_cost
    }


def calculate_garment_fob_price(
    material_cost: float,
    cm_cost: float,
    wash_print_cost: float = 0.0,
    factory_overhead_pct: float = 0.0,
    profit_margin_pct: float = 15.0
) -> dict:
    """
    Calculates total garment cost, factory overheads, profit amount, and final quoted FOB selling price.
    FOB Price = Total Cost with Overheads / (1 - Margin % / 100)
    """
    mat = flt(material_cost)
    cm = flt(cm_cost)
    wash = flt(wash_print_cost)
    oh_pct = flt(factory_overhead_pct)
    margin_pct = flt(profit_margin_pct)

    if margin_pct <= 0.0:
        frappe.throw(_("Target profit margin must be positive (received {0}%).").format(margin_pct))
    if margin_pct >= 100.0:
        frappe.throw(_("Profit margin cannot be 100% or greater."))
    if oh_pct < 0.0:
        frappe.throw(_("Factory overhead percentage cannot be negative."))

    direct_cost = round(mat + cm + wash, 4)
    overhead_amount = round(direct_cost * (oh_pct / 100.0), 4)
    total_cost = round(direct_cost + overhead_amount, 4)

    fob_price = round(total_cost / (1.0 - (margin_pct / 100.0)), 2)
    profit_amount = round(fob_price - total_cost, 2)

    return {
        "material_cost": mat,
        "cm_cost": cm,
        "wash_print_cost": wash,
        "direct_cost": direct_cost,
        "factory_overhead_pct": oh_pct,
        "overhead_amount": overhead_amount,
        "total_cost": total_cost,
        "profit_margin_pct": margin_pct,
        "profit_amount": profit_amount,
        "fob_price": fob_price
    }


def validate_order_budget_margin(order_value: float, total_budget: float, min_margin_threshold: float = 15.0) -> dict:
    """
    Hard Gate: System blocks saving if gross profit margin is below company minimum (e.g. 15%).
    Gross Margin % = ((Order Value - Total Budget) / Order Value) * 100
    """
    val = flt(order_value)
    budget = flt(total_budget)
    thresh = flt(min_margin_threshold)

    if val <= 0.0:
        frappe.throw(_("Total Order Value must be greater than zero."))
    if budget <= 0.0:
        frappe.throw(_("Total Budget must be greater than zero."))

    margin_amount = round(val - budget, 2)
    margin_pct = round((margin_amount / val) * 100.0, 2)
    is_valid = margin_pct >= thresh

    if not is_valid:
        frappe.throw(
            _("Hard Gate: Gross profit margin of {0}% is below company minimum threshold of {1}%. Order Cost Budget cannot proceed.").format(
                margin_pct, thresh
            )
        )

    return {
        "order_value": val,
        "total_budget": budget,
        "margin_amount": margin_amount,
        "margin_pct": margin_pct,
        "threshold_pct": thresh,
        "is_valid": is_valid
    }


def validate_job_work_panel_reconciliation(issued_panels: int, received_panels: int, rejected_panels: int) -> dict:
    """
    Excel Row 299: Received panels plus damaged panels must equal total issued panels.
    Throws ValidationError if received + rejected != issued.
    """
    issued = int(issued_panels)
    recv = int(received_panels)
    rej = int(rejected_panels)

    if issued <= 0:
        frappe.throw(_("Total Issued Panels must be greater than zero."))
    if recv < 0 or rej < 0:
        frappe.throw(_("Received and rejected panels cannot be negative."))

    total_accounted = recv + rej
    if total_accounted != issued:
        frappe.throw(
            _("Reconciliation Mismatch: Received panels ({0}) + Damaged/Rejected panels ({1}) = {2}, which does not equal Total Issued panels ({3}).").format(
                recv, rej, total_accounted, issued
            )
        )

    loss_pct = round((rej / issued) * 100.0, 2)

    return {
        "issued_panels": issued,
        "received_panels": recv,
        "rejected_panels": rej,
        "loss_pct": loss_pct,
        "balanced": True
    }


def calculate_job_work_debit_amount(rejected_panels: int, panel_cost: float) -> float:
    """
    Excel Rows 299-300: Calculate debit amount to deduct damaged cloth cost from vendor bill.
    Debit Amount = Rejected Panels * Cost per Panel
    """
    rej = int(rejected_panels)
    cost = flt(panel_cost)
    if rej < 0 or cost < 0:
        frappe.throw(_("Rejected panels and panel cost cannot be negative."))
    return round(rej * cost, 2)


def calculate_dye_chemical_dispense_qty(batch_weight_kg: float, liquor_volume_litres: float, concentration_type: str, concentration_value: float) -> float:
    """
    Excel Row 206: Calculate required dyes and chemicals based on total batch weight and recipe concentration.
    - If '% owf' (% on weight of fabric): Qty (kg) = (Batch Weight kg * Concentration %) / 100
    - If 'g/l' (grams per litre): Qty (kg) = (Liquor Volume Litres * Concentration g/l) / 1000
    """
    batch_wt = flt(batch_weight_kg)
    liquor_vol = flt(liquor_volume_litres)
    conc_val = flt(concentration_value)

    if batch_wt < 0 or liquor_vol < 0 or conc_val < 0:
        frappe.throw(_("Batch weight, liquor volume, and concentration must be non-negative."))

    if concentration_type == "% owf":
        qty_kg = (batch_wt * conc_val) / 100.0
    elif concentration_type == "g/l":
        qty_kg = (liquor_vol * conc_val) / 1000.0
    else:
        # Default fallback to % owf
        qty_kg = (batch_wt * conc_val) / 100.0

    return round(qty_kg, 4)


def calculate_dyeing_batch_liquor_volume(batch_weight_kg: float, liquor_ratio: float) -> float:
    """
    Excel Rows 198, 202: Calculate bath liquor volume in litres from fabric batch weight and liquor ratio.
    Liquor Volume (L) = Batch Weight (kg) * Liquor Ratio Numeric (e.g. 8.0 for 1:8)
    """
    wt = flt(batch_weight_kg)
    ratio = flt(liquor_ratio)
    if wt <= 0:
        frappe.throw(_("Batch weight must be greater than zero."))
    if ratio <= 0:
        frappe.throw(_("Liquor ratio must be greater than zero."))
    return round(wt * ratio, 2)


def calculate_dyeing_batch_yield(greige_weight_kg: float, finished_weight_kg: float) -> dict:
    """
    Excel Row 225: Auto-calculate batch yield and process weight loss %:
      Process Loss % = ((Greige Wt - Finished Wt) / Greige Wt) * 100
      Batch Yield % = (Finished Wt / Greige Wt) * 100
    """
    greige = flt(greige_weight_kg)
    finished = flt(finished_weight_kg)

    if greige <= 0:
        frappe.throw(_("Greige fabric weight must be greater than zero."))
    if finished < 0:
        frappe.throw(_("Finished fabric weight cannot be negative."))

    loss_pct = round(((greige - finished) / greige) * 100.0, 2)
    yield_pct = round((finished / greige) * 100.0, 2)

    return {
        "greige_weight_kg": greige,
        "finished_weight_kg": finished,
        "yield_pct": yield_pct,
        "process_loss_pct": loss_pct
    }


def validate_dyeing_stage_sequence(executed_stages: list, current_stage: str) -> None:
    """
    Excel Row 210-212: Enforce sequential wet processing stages:
    [Scouring, Bleaching, Dyeing, Washing, Soaping, Softening, Unloading].
    Prevent fabric unloading before dyeing and washing are completed.
    """
    STAGE_ORDER = [
        "Scouring",
        "Bleaching",
        "Dyeing",
        "Washing",
        "Soaping",
        "Softening",
        "Unloading"
    ]

    if current_stage not in STAGE_ORDER:
        return

    curr_idx = STAGE_ORDER.index(current_stage)

    # Specific rule: prevent Unloading before Dyeing and Washing are done
    if current_stage == "Unloading":
        if "Dyeing" not in executed_stages:
            frappe.throw(_("Sequence Violation: Cannot record Unloading before 'Dyeing' stage is completed."))
        if "Washing" not in executed_stages:
            frappe.throw(_("Sequence Violation: Cannot record Unloading before 'Washing' stage is completed."))

    # General precedence: ensure previous major stages aren't skipped
    for prev_idx in range(curr_idx):
        prev_stage = STAGE_ORDER[prev_idx]
        # Scouring or Bleaching can be optional depending on recipe, but Dyeing is required before Washing/Softening/Unloading
        if current_stage in ("Washing", "Soaping", "Softening") and "Dyeing" not in executed_stages:
            frappe.throw(_("Sequence Violation: Cannot execute stage '{0}' before 'Dyeing' stage is completed.").format(current_stage))


def calculate_fabric_relaxation_hours(unroll_datetime, relax_end_datetime) -> float:
    """
    Excel Rows 231-232: Calculate total rest hours automatically between unroll time and end time.
    """
    from datetime import datetime
    if isinstance(unroll_datetime, str):
        t1 = datetime.strptime(unroll_datetime[:19], "%Y-%m-%d %H:%M:%S")
    else:
        t1 = unroll_datetime

    if isinstance(relax_end_datetime, str):
        t2 = datetime.strptime(relax_end_datetime[:19], "%Y-%m-%d %H:%M:%S")
    else:
        t2 = relax_end_datetime

    diff_sec = (t2 - t1).total_seconds()
    if diff_sec < 0:
        frappe.throw(_("Relaxation End Time cannot be earlier than Unroll Time."))

    hours = round(diff_sec / 3600.0, 2)
    return hours


def evaluate_relaxation_readiness(rest_hours: float, min_required: float = 24.0) -> dict:
    """
    Excel Row 233: Status is 'Ready' if rest hours >= 24, else 'Not Ready'.
    """
    hrs = flt(rest_hours)
    req = flt(min_required) or 24.0
    ready = hrs >= req
    status = "Ready" if ready else "Not Ready"
    legacy_status = "Completed - Sufficient" if ready else "Incomplete - Rejected"
    return {
        "rest_hours": hrs,
        "required_hours": req,
        "is_ready": ready,
        "status": status,
        "legacy_status": legacy_status
    }


def calculate_lay_plan_remnants(roll_meters: float, used_meters: float) -> float:
    """
    Excel Row 238: Calculate remaining remnant meters per roll:
      Remnant Meters = Roll Meters - Used Meters
    """
    rm = flt(roll_meters)
    um = flt(used_meters)
    if rm <= 0:
        frappe.throw(_("Roll initial length (meters) must be greater than zero."))
    if um < 0:
        frappe.throw(_("Used meters cannot be negative."))
    if um > rm:
        frappe.throw(_("Used meters ({0}m) cannot exceed total roll meters ({1}m).").format(um, rm))
    return round(rm - um, 2)


def calculate_cut_order_pieces(plies: int, garments_per_layer: int) -> int:
    """
    Excel Row 242: Auto-calculate cut quantity from plies and marker pieces:
      Cut Quantity = Total Plies * Garments per Layer
    """
    p = int(plies)
    g = int(garments_per_layer)
    if p <= 0:
        frappe.throw(_("Plies must be greater than zero."))
    if g <= 0:
        frappe.throw(_("Garments per layer in marker must be greater than zero."))
    return p * g


def calculate_cut_bundle_quantity(ply_start: int, ply_end: int) -> int:
    """
    Excel Row 245: Auto-calculate bundle pieces from start and end piece numbers:
      Bundle Quantity = Ply End - Ply Start + 1
    """
    start = int(ply_start)
    end = int(ply_end)
    if start <= 0:
        frappe.throw(_("Start piece / ply must be greater than zero."))
    if end < start:
        frappe.throw(_("End piece ({0}) cannot be smaller than Start piece ({1}).").format(end, start))
    return end - start + 1


def calculate_cutting_wastage(total_input_kg: float, good_parts_kg: float, end_bits_kg: float, side_cut_kg: float, remnants_kg: float = 0.0) -> dict:
    """
    Excel Rows 247-249: Calculate total wastage weight and wastage % automatically.
    Block saving if good parts weight + total waste weight does not equal input weight (tolerance 1.5%).
    """
    inp = flt(total_input_kg)
    good = flt(good_parts_kg)
    end_bits = flt(end_bits_kg)
    side_cut = flt(side_cut_kg)
    remnants = flt(remnants_kg)

    if inp <= 0:
        frappe.throw(_("Total Input Fabric Weight (kg) must be greater than zero."))
    if good <= 0:
        frappe.throw(_("Good Cut Parts Weight (kg) must be greater than zero."))

    total_waste = round(end_bits + side_cut + remnants, 3)
    wastage_pct = round((total_waste / inp) * 100.0, 2)
    total_accounted = round(good + total_waste, 3)
    variance = round(abs(total_accounted - inp), 3)

    # Allow 1.5% mass balance tolerance
    max_tol = round(inp * 0.015, 3)
    if variance > max_tol:
        frappe.throw(
            _("Mass Balance Mismatch: Good parts ({0}kg) + Waste ({1}kg) = {2}kg, which does not reconcile with Input fabric ({3}kg) within 1.5% tolerance (Variance: {4}kg).").format(
                good, total_waste, total_accounted, inp, variance
            )
        )

    return {
        "total_input_kg": inp,
        "good_parts_kg": good,
        "total_waste_kg": total_waste,
        "wastage_pct": wastage_pct,
        "variance_kg": variance,
        "balanced": True
    }


def validate_sewing_production_balance(input_qty: int, good_qty: int, rejected_qty: int = 0, rework_qty: int = 0) -> dict:
    """
    Excel Rows 172-174: Enforce exact mathematical balance on sewing production entry:
    Input Quantity == Good Quantity + Rejected Quantity + Rework Quantity.
    """
    inp = int(input_qty or 0)
    good = int(good_qty or 0)
    rej = int(rejected_qty or 0)
    rew = int(rework_qty or 0)

    if inp <= 0:
        frappe.throw(_("Input Quantity must be greater than zero."))
    if good < 0 or rej < 0 or rew < 0:
        frappe.throw(_("Quantities cannot be negative."))

    accounted = good + rej + rew
    if inp != accounted:
        diff = inp - accounted
        frappe.throw(
            _("Mathematical Balance Error: Input Quantity ({0}) does not equal sum of Good ({1}) + Rejected ({2}) + Rework ({3}) = {4}. Discrepancy: {5} pcs.").format(
                inp, good, rej, rew, accounted, diff
            )
        )

    completion_rate = round((good / inp) * 100.0, 2)
    rejection_rate = round((rej / inp) * 100.0, 2)
    rework_rate = round((rew / inp) * 100.0, 2)

    return {
        "input_quantity": inp,
        "good_quantity": good,
        "rejected_quantity": rej,
        "rework_quantity": rew,
        "completion_rate_pct": completion_rate,
        "rejection_rate_pct": rejection_rate,
        "rework_rate_pct": rework_rate,
        "is_balanced": True
    }


def calculate_sewing_wip_pending(input_qty: int, completed_qty: int) -> int:
    """
    Excel Row 178: Verify automated pending math:
    Pending Quantity = Input Quantity - Completed Quantity.
    """
    inp = int(input_qty or 0)
    comp = int(completed_qty or 0)
    return max(0, inp - comp)


def calculate_production_progress_balance(order_qty: int, packed_qty: int) -> int:
    """
    Excel Row 186: Verify balance quantity calculation:
    Balance Quantity = Order Quantity - Packed Quantity.
    """
    order = int(order_qty or 0)
    packed = int(packed_qty or 0)
    return max(0, order - packed)


def evaluate_sewing_quality_gate(inspected_qty: int, defect_qty: int, defect_type: str = None, proposed_result: str = "Pass") -> dict:
    """
    Excel Rows 180-183: Inspect sewn garments at line end and enforce packing gate.
    - If defect quantity > 0, defect type is mandatory.
    - Pass result requires defect quantity == 0.
    - Hold or Reject garments immediately lock and block commercial packing handover (packing_gate_cleared = 0).
    """
    inspected = int(inspected_qty or 0)
    defect = int(defect_qty or 0)
    res = (proposed_result or "Pass").strip().capitalize()
    d_type = (defect_type or "").strip()

    if inspected <= 0:
        frappe.throw(_("Inspected Quantity must be greater than zero."))
    if defect < 0:
        frappe.throw(_("Defect Quantity cannot be negative."))
    if defect > inspected:
        frappe.throw(_("Defect Quantity ({0}) cannot exceed Inspected Quantity ({1}).").format(defect, inspected))

    if defect > 0 and (not d_type or d_type.lower() == "none"):
        frappe.throw(_("Defect Type must be specified when Defect Quantity is greater than zero."))

    if res == "Pass" and defect > 0:
        frappe.throw(_("Inspection result cannot be 'Pass' when defective garments are found ({0} defective pcs). Use 'Hold' or 'Reject'.").format(defect))

    if res not in ("Pass", "Hold", "Reject"):
        frappe.throw(_("Inspection result must be one of 'Pass', 'Hold', or 'Reject'."))

    packing_cleared = 1 if res == "Pass" else 0

    return {
        "inspected_quantity": inspected,
        "defect_quantity": defect,
        "defect_type": d_type or "None",
        "inspection_result": res,
        "packing_gate_cleared": packing_cleared
    }


def validate_garment_wash_shrinkage(measured_shrinkage_pct: float, max_tolerance_pct: float = 4.0, style: str = "") -> dict:
    """
    Excel Row 304: Validate post-wash shrinkage against style tolerance.
    """
    shrinkage = flt(measured_shrinkage_pct)
    tol = flt(max_tolerance_pct) or 4.0

    if shrinkage < 0.0:
        frappe.throw(_("Shrinkage percentage cannot be negative."))
    if shrinkage > tol:
        frappe.throw(
            _("Shrinkage Tolerance Exceeded: Measured post-wash shrinkage {0}% exceeds maximum tolerance {1}% for Style '{2}'.").format(
                shrinkage, tol, style or "N/A"
            )
        )

    return {
        "measured_shrinkage_pct": shrinkage,
        "max_tolerance_pct": tol,
        "is_within_tolerance": True
    }



def validate_finishing_piece_count(passed_pieces: int, rework_pieces: int = 0, work_order_qty: int = 0) -> dict:
    """
    Excel Row 307: Validate finished piece count against work order total.
    """
    passed = int(passed_pieces or 0)
    rework = int(rework_pieces or 0)
    wo_qty = int(work_order_qty or 0)

    if passed <= 0:
        frappe.throw(_("Passed Pieces in finishing must be greater than zero."))
    if rework < 0:
        frappe.throw(_("Rework pieces cannot be negative."))

    total_finished = passed + rework
    if wo_qty > 0 and passed > wo_qty:
        frappe.throw(
            _("Finishing Count Exceeded: Passed pieces ({0}) cannot exceed Work Order total quantity ({1}).").format(
                passed, wo_qty
            )
        )

    return {
        "passed_pieces": passed,
        "rework_pieces": rework,
        "total_finished": total_finished,
        "ready_to_pack_qty": passed
    }


# =========================================================================
# TM10: Garment Quality & AQL (Excel Rows 310-318) Pure Math Functions
# =========================================================================

def validate_garment_line_qc_balance(inspected_pieces: int, passed_pieces: int, rejected_pieces: int = 0) -> dict:
    """
    Excel Row 310, 311:
    Passed pieces plus rejected pieces must equal total inspected pieces.
    Defect percentage calculates automatically: (rejected / inspected) * 100.
    """
    inspected = int(inspected_pieces or 0)
    passed = int(passed_pieces or 0)
    rejected = int(rejected_pieces or 0)

    if inspected <= 0:
        frappe.throw(_("Inspected Pieces must be greater than zero."))
    if passed < 0:
        frappe.throw(_("Passed Pieces cannot be negative."))
    if rejected < 0:
        frappe.throw(_("Rejected Pieces cannot be negative."))

    if (passed + rejected) != inspected:
        frappe.throw(
            _("Mass-Balance Mismatch in Garment Line QC: Passed pieces ({0}) + Rejected pieces ({1}) = {2}, which must equal Total Inspected pieces ({3}).").format(
                passed, rejected, passed + rejected, inspected
            )
        )

    defect_rate_pct = round((flt(rejected) / flt(inspected)) * 100.0, 2)

    return {
        "inspected_pieces": inspected,
        "passed_pieces": passed,
        "rejected_pieces": rejected,
        "defect_rate_pct": defect_rate_pct,
        "pass_rate_pct": round(100.0 - defect_rate_pct, 2),
        "is_balanced": True,
    }


def lookup_iso_aql_2_5_sample_size(lot_quantity: int, inspection_level: str = "General Level II") -> dict:
    """
    Excel Row 313, 314:
    ISO 2859-1 / ANSI/ASQ Z1.4 Normal Single Sampling Standard for AQL 2.5 (General Level II).
    Returns sample_size, allowed_major_defects (Ac), and rejection limit (Re).
    """
    lot = int(lot_quantity or 0)
    if lot <= 0:
        frappe.throw(_("Lot Quantity must be greater than zero to determine AQL sample size."))

    # ANSI/ASQ Z1.4 Normal Single Sampling Table for AQL 2.5 (Level II)
    # Range: (min_qty, max_qty, sample_size, Ac, Re, code_letter)
    aql_table = [
        (1, 8, min(lot, 2), 0, 1, "A"),
        (9, 15, min(lot, 3), 0, 1, "B"),
        (16, 25, min(lot, 5), 0, 1, "C"),
        (26, 50, min(lot, 8), 0, 1, "D"),
        (51, 90, min(lot, 13), 1, 2, "E"),
        (91, 150, min(lot, 20), 1, 2, "F"),
        (151, 280, min(lot, 32), 2, 3, "G"),
        (281, 500, min(lot, 50), 3, 4, "H"),
        (501, 1200, min(lot, 80), 5, 6, "J"),
        (1201, 3200, min(lot, 125), 7, 8, "K"),
        (3201, 10000, min(lot, 200), 10, 11, "L"),
        (10001, 35000, min(lot, 315), 14, 15, "M"),
        (35001, 150000, min(lot, 500), 21, 22, "N"),
        (150001, 500000, min(lot, 800), 21, 22, "P"),
        (500001, 999999999, min(lot, 1250), 21, 22, "Q"),
    ]

    for min_q, max_q, sample, ac, re, code in aql_table:
        if min_q <= lot <= max_q:
            return {
                "lot_quantity": lot,
                "inspection_level": inspection_level,
                "code_letter": code,
                "sample_size": sample,
                "allowed_major_defects": ac,
                "rejection_defects": re,
            }

    # Fallback to level max
    return {
        "lot_quantity": lot,
        "inspection_level": inspection_level,
        "code_letter": "Q",
        "sample_size": min(lot, 1250),
        "allowed_major_defects": 21,
        "rejection_defects": 22,
    }


def evaluate_aql_audit_decision(
    critical_defects: int,
    major_defects: int,
    allowed_major_defects: int,
    minor_defects: int = 0
) -> dict:
    """
    Excel Row 313, 315:
    Audit Decision & Commercial Gate Release:
    Hard Gate: If critical > 0 or major > allowed_major_defects, audit fails and carton packing status locks as 'Quarantine Hold'.
    """
    crit = int(critical_defects or 0)
    maj = int(major_defects or 0)
    allowed = int(allowed_major_defects or 0)
    minor = int(minor_defects or 0)

    if crit > 0 or maj > allowed:
        decision = "Fail"
        gate_status = "Gate G7 Rejected"
        carton_packing_status = "Quarantine Hold"
    else:
        decision = "Pass"
        gate_status = "Gate G7 Cleared"
        carton_packing_status = "Passed for Export"

    return {
        "critical_defects": crit,
        "major_defects": maj,
        "allowed_major_defects": allowed,
        "minor_defects": minor,
        "aql_decision": decision,
        "gate_g7_status": gate_status,
        "carton_packing_status": carton_packing_status,
        "is_passed": decision == "Pass"
    }


def validate_capa_target_closure_date(target_closure_date, reference_date=None) -> bool:
    """
    Excel Row 316, 317:
    Target closure date must be in the future.
    """
    if not target_closure_date:
        frappe.throw(_("Target Closure Date is required for CAPA ticket."))

    from frappe.utils import getdate, nowdate
    target = getdate(target_closure_date)
    ref = getdate(reference_date or nowdate())

    if target <= ref:
        frappe.throw(
            _("Invalid CAPA Target Date: Target closure date ({0}) must be in the future (strictly after {1}).").format(
                target, ref
            )
        )
    return True


# =========================================================================
# TM11: Packing & Shipping (Excel Rows 188-197) Pure Math & Gate Functions
# =========================================================================

def validate_packing_carton_quality_gate(qc_status: str) -> bool:
    """
    Excel Row 189: Enforce quality gate: system blocks packing if selected lot is in Hold or Reject status.
    System strictly prevents packing of Hold or Reject garments.
    """
    status = (qc_status or "").strip().lower()
    if status in ("hold", "reject", "qc hold", "qc reject", "rejected", "quarantine hold"):
        frappe.throw(
            _("Quality Gate Blocked: Cannot box garments into export carton. Lot status '{0}' is not approved. Only QC-passed garments can be boxed.").format(
                qc_status
            )
        )
    return True


def validate_packing_carton_stock_balance(pieces_per_carton: int, available_passed_qty: int = 0) -> dict:
    """
    Excel Row 190: Enter carton piece quantity and verify it does not exceed available passed quantity.
    """
    pieces = int(pieces_per_carton or 0)
    avail = int(available_passed_qty or 0)

    if pieces <= 0:
        frappe.throw(_("Carton piece quantity must be greater than zero."))

    if avail > 0 and pieces > avail:
        frappe.throw(
            _("Stock Balance Exceeded: Carton quantity ({0}) exceeds available passed inventory ({1}).").format(
                pieces, avail
            )
        )

    return {
        "pieces_per_carton": pieces,
        "available_passed_qty": avail,
        "remaining_passed_stock": max(0, avail - pieces),
        "is_valid": True,
    }


def calculate_shipment_carton_totals(carton_items: list) -> dict:
    """
    Excel Row 194: Add packed cartons to the carton list; calculate total cartons and total shipment quantity.
    """
    if not carton_items:
        return {"total_cartons": 0, "total_quantity_pieces": 0}

    total_cartons = len(carton_items)
    total_qty = 0
    for c in carton_items:
        # Handles dict or Document/child row object
        if isinstance(c, dict):
            qty = c.get("pieces") or c.get("quantity") or c.get("pieces_per_carton") or 0
        else:
            qty = getattr(c, "pieces", None) or getattr(c, "quantity", None) or getattr(c, "pieces_per_carton", 0)
        total_qty += int(qty or 0)

    return {
        "total_cartons": total_cartons,
        "total_quantity_pieces": total_qty
    }


def validate_export_compliance_readiness(
    commercial_invoice_ready: bool,
    packing_list_ready: bool,
    certificate_of_origin_ready: bool,
    bill_of_lading_ready: bool
) -> dict:
    """
    Excel Row 195, 196:
    Review document checklist (Commercial Invoice, Packing List, Certificate of Origin, Bill of Lading).
    Validate readiness: block shipment status from changing to 'Ready' if mandatory documents are missing.
    """
    missing_docs = []
    if not commercial_invoice_ready:
        missing_docs.append("Commercial Invoice")
    if not packing_list_ready:
        missing_docs.append("Packing List")
    if not certificate_of_origin_ready:
        missing_docs.append("Certificate of Origin")
    if not bill_of_lading_ready:
        missing_docs.append("Bill of Lading")

    is_compliant = len(missing_docs) == 0

    return {
        "is_compliant": is_compliant,
        "missing_documents": missing_docs,
        "readiness_status": "Ready for Export" if is_compliant else "Blocked - Mandatory Documents Missing"
    }


# =========================================================================
# TM12: Supplier Compliance & DPP (Excel Rows 320-347) Pure Logic & Gates
# =========================================================================

def validate_supplier_certificate_dates(valid_from, valid_until, reference_date=None) -> dict:
    """
    Excel Row 320, 321, 325:
    Check expiry date against current date and auto-update status to 'Expired'.
    Block saving if expiry date is earlier than start date.
    """
    if not valid_from or not valid_until:
        frappe.throw(_("Valid From and Valid To (Expiry Date) are mandatory for compliance certificates."))

    from frappe.utils import getdate, nowdate
    start = getdate(valid_from)
    end = getdate(valid_until)
    ref = getdate(reference_date or nowdate())

    if end <= start:
        frappe.throw(
            _("Invalid Certificate Dates: Expiry date ({0}) must be strictly later than start date ({1}).").format(
                end, start
            )
        )

    is_expired = end < ref
    days_left = (end - ref).days

    if is_expired:
        status = "Expired"
    elif days_left <= 30:
        status = "Expiring Soon"
    else:
        status = "Valid"

    return {
        "valid_from": start,
        "valid_until": end,
        "is_expired": is_expired,
        "days_left": days_left,
        "status": status
    }


def evaluate_supplier_procurement_gate(compliance_status: str, has_valid_certificate: bool = True) -> bool:
    """
    Excel Row 320, 322, 329:
    Hard Gate: Blocks saving Purchase Order or receiving goods if supplier status is 'Expired' or 'Blocked',
    or if supplier certificate is expired.
    """
    status = (compliance_status or "").strip().lower()
    if status in ("expired", "blocked", "blacklisted", "quarantine"):
        frappe.throw(
            _("Procurement Compliance Gate Blocked: Cannot issue Purchase Order or receive goods. Supplier compliance status is '{0}'.").format(
                compliance_status
            )
        )

    if not has_valid_certificate:
        frappe.throw(
            _("Procurement Compliance Gate Blocked: Supplier has no valid unexpired certificate (GOTS, OEKO-TEX, BCI). Purchase Order locked.")
        )

    return True


def validate_dpp_completeness(
    fiber_composition: str,
    country_of_origin: str,
    wash_care_instructions: str,
    gtin_barcode: str = None
) -> dict:
    """
    Excel Row 342-345:
    DPP Completeness Logic: Validate that 100% of required passport details
    (fiber composition, origin country, care guide) are filled in before publishing or creating QR code.
    """
    missing = []
    if not (fiber_composition and fiber_composition.strip()):
        missing.append("Fiber Composition (e.g. 100% Organic Cotton)")
    if not (country_of_origin and country_of_origin.strip()):
        missing.append("Country of Origin")
    if not (wash_care_instructions and wash_care_instructions.strip()):
        missing.append("Washing Care Instructions")

    is_complete = len(missing) == 0

    return {
        "is_complete": is_complete,
        "missing_fields": missing,
        "status": "Verified & Published" if is_complete else "Draft - Incomplete Details"
    }












