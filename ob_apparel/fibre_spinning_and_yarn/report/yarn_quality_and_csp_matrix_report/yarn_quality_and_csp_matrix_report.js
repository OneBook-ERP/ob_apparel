frappe.query_reports["Yarn Quality and CSP Matrix Report"] = {
    filters: [
        {
            fieldname: "yarn_lot",
            label: __("Yarn Lot"),
            fieldtype: "Link",
            options: "Yarn Lot"
        },
        {
            fieldname: "yarn_item",
            label: __("Yarn Item"),
            fieldtype: "Link",
            options: "Yarn Item"
        },
        {
            fieldname: "gate_g1_compliance",
            label: __("Gate G1 Compliance"),
            fieldtype: "Select",
            options: "\nCompliant\nNon-Compliant"
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date"
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date"
        }
    ],
    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (column.fieldname === "gate_g1_compliance") {
            if (data && (data.gate_g1_compliance === "Non-Compliant" || data.gate_g1_compliance === "Failed")) {
                value = `<span style="color:red; font-weight:bold;">${value}</span>`;
            } else if (data && (data.gate_g1_compliance === "Compliant" || data.gate_g1_compliance === "Passed")) {
                value = `<span style="color:green; font-weight:bold;">${value}</span>`;
            }
        } else if (column.fieldname === "calculated_csp") {
            if (data && data.calculated_csp >= 2400) {
                value = `<span style="color:green; font-weight:bold;">${value}</span>`;
            } else if (data && data.calculated_csp > 0 && data.calculated_csp < 2400) {
                value = `<span style="color:orange; font-weight:bold;">${value}</span>`;
            }
        }
        return value;
    }
};
